"""Phase 1: Stream BPI Challenge 2019 XES into cases and events Parquet/DuckDB tables."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from lxml import etree

TRACE_KEY_MAP = {
    "concept:name": "case_id",
    "Purchasing Document": "purchasing_document",
    "Item": "item",
    "Item Type": "item_type",
    "Item Category": "item_category",
    "Document Type": "document_type",
    "Purch. Doc. Category name": "purch_doc_category_name",
    "Company": "company",
    "Vendor": "vendor_id",
    "Name": "vendor_name",
    "Source": "source_system",
    "Spend classification text": "spend_classification",
    "Spend area text": "spend_area",
    "Sub spend area text": "sub_spend_area",
    "GR-Based Inv. Verif.": "gr_based_inv_verif",
    "Goods Receipt": "goods_receipt_flag",
}

EVENT_KEY_MAP = {
    "concept:name": "activity",
    "time:timestamp": "timestamp",
    "User": "user_id",
    "org:resource": "org_resource",
    "Cumulative net worth (EUR)": "cumulative_net_worth_eur",
}

CASES_SCHEMA = pa.schema(
    [
        ("case_id", pa.string()),
        ("purchasing_document", pa.string()),
        ("item", pa.string()),
        ("item_type", pa.string()),
        ("item_category", pa.string()),
        ("document_type", pa.string()),
        ("purch_doc_category_name", pa.string()),
        ("company", pa.string()),
        ("vendor_id", pa.string()),
        ("vendor_name", pa.string()),
        ("source_system", pa.string()),
        ("spend_classification", pa.string()),
        ("spend_area", pa.string()),
        ("sub_spend_area", pa.string()),
        ("gr_based_inv_verif", pa.bool_()),
        ("goods_receipt_flag", pa.bool_()),
        ("event_count", pa.int64()),
        ("first_event_ts", pa.timestamp("ms", tz="UTC")),
        ("last_event_ts", pa.timestamp("ms", tz="UTC")),
        ("final_net_worth_eur", pa.float64()),
    ]
)

EVENTS_SCHEMA = pa.schema(
    [
        ("case_id", pa.string()),
        ("event_index", pa.int64()),
        ("activity", pa.string()),
        ("timestamp", pa.timestamp("ms", tz="UTC")),
        ("user_id", pa.string()),
        ("org_resource", pa.string()),
        ("cumulative_net_worth_eur", pa.float64()),
    ]
)


@dataclass
class IngestStats:
    """Source counts collected directly while streaming the XML."""

    case_count: int
    event_count: int
    activity_counts: Counter[str]
    sum_event_net_worth_eur: float
    sum_final_case_net_worth_eur: float
    unexpected_trace_keys: Counter[str]
    unexpected_event_keys: Counter[str]
    user_resource_mismatch_count: int


def _parse_bool(raw: str | None) -> bool | None:
    if raw is None:
        return None
    val = raw.strip().lower()
    if val == "true":
        return True
    if val == "false":
        return False
    return None


def _parse_float(raw: str | None) -> float | None:
    if raw is None or raw == "":
        return None
    return float(raw)


def _parse_timestamp(raw: str | None) -> datetime | None:
    if raw is None or raw == "":
        return None
    # Handles both trailing 'Z' and explicit '+00:00' offsets cleanly in Python 3.11+
    dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _parse_trace_element(
    trace_elem: etree._Element,
    unexpected_trace_keys: Counter[str],
    unexpected_event_keys: Counter[str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Extract one trace dict and its ordered event dicts."""
    case_row: dict[str, Any] = {col: None for col in CASES_SCHEMA.names}
    events: list[dict[str, Any]] = []

    for child in trace_elem:
        tag = _local_tag(child.tag)
        if tag == "event":
            ev: dict[str, Any] = {
                "case_id": None,
                "event_index": len(events),
                "activity": None,
                "timestamp": None,
                "user_id": None,
                "org_resource": None,
                "cumulative_net_worth_eur": None,
            }
            for attr in child:
                key = attr.get("key")
                val = attr.get("value")
                if key is None:
                    continue
                mapped = EVENT_KEY_MAP.get(key)
                if mapped is None:
                    unexpected_event_keys[key] += 1
                    continue
                if mapped == "timestamp":
                    ev[mapped] = _parse_timestamp(val)
                elif mapped == "cumulative_net_worth_eur":
                    ev[mapped] = _parse_float(val)
                else:
                    ev[mapped] = val
            events.append(ev)
        else:
            key = child.get("key")
            val = child.get("value")
            if key is None:
                continue
            mapped = TRACE_KEY_MAP.get(key)
            if mapped is None:
                unexpected_trace_keys[key] += 1
                continue
            if mapped in ("gr_based_inv_verif", "goods_receipt_flag"):
                case_row[mapped] = _parse_bool(val)
            else:
                case_row[mapped] = val

    case_id = case_row["case_id"]
    for ev in events:
        ev["case_id"] = case_id

    timestamps = [ev["timestamp"] for ev in events if ev["timestamp"] is not None]
    worths = [
        ev["cumulative_net_worth_eur"]
        for ev in events
        if ev["cumulative_net_worth_eur"] is not None
    ]
    case_row["event_count"] = len(events)
    case_row["first_event_ts"] = min(timestamps) if timestamps else None
    case_row["last_event_ts"] = max(timestamps) if timestamps else None
    case_row["final_net_worth_eur"] = worths[-1] if worths else None

    return case_row, events


def _flush_batches(
    case_batch: list[dict[str, Any]],
    event_batch: list[dict[str, Any]],
    case_writer: pq.ParquetWriter,
    event_writer: pq.ParquetWriter,
) -> None:
    if case_batch:
        case_table = pa.Table.from_pylist(case_batch, schema=CASES_SCHEMA)
        case_writer.write_table(case_table)
        case_batch.clear()
    if event_batch:
        event_table = pa.Table.from_pylist(event_batch, schema=EVENTS_SCHEMA)
        event_writer.write_table(event_table)
        event_batch.clear()


def stream_xes_to_parquet(
    xes_path: Path,
    out_dir: Path,
    batch_cases: int = 10_000,
    max_cases: int | None = None,
) -> IngestStats:
    """Stream an XES file one trace at a time into cases.parquet and events.parquet."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cases_parquet = out_dir / "cases.parquet"
    events_parquet = out_dir / "events.parquet"

    case_batch: list[dict[str, Any]] = []
    event_batch: list[dict[str, Any]] = []

    case_count = 0
    event_count = 0
    activity_counts: Counter[str] = Counter()
    sum_event_net_worth = 0.0
    sum_final_case_net_worth = 0.0
    unexpected_trace_keys: Counter[str] = Counter()
    unexpected_event_keys: Counter[str] = Counter()
    user_resource_mismatch_count = 0

    with (
        pq.ParquetWriter(cases_parquet, CASES_SCHEMA, compression="snappy") as case_writer,
        pq.ParquetWriter(events_parquet, EVENTS_SCHEMA, compression="snappy") as event_writer,
    ):
        context = etree.iterparse(str(xes_path), events=("end",), tag="trace", huge_tree=True)
        for _, elem in context:
            case_row, events = _parse_trace_element(
                elem, unexpected_trace_keys, unexpected_event_keys
            )
            case_batch.append(case_row)
            event_batch.extend(events)

            case_count += 1
            event_count += len(events)
            if case_row["final_net_worth_eur"] is not None:
                sum_final_case_net_worth += case_row["final_net_worth_eur"]
            for ev in events:
                act = ev["activity"] or "MISSING"
                activity_counts[act] += 1
                if ev["cumulative_net_worth_eur"] is not None:
                    sum_event_net_worth += ev["cumulative_net_worth_eur"]
                if ev["user_id"] != ev["org_resource"]:
                    user_resource_mismatch_count += 1

            # Free parsed XML nodes immediately to keep memory flat
            elem.clear()
            while elem.getprevious() is not None:
                del elem.getparent()[0]

            if len(case_batch) >= batch_cases:
                _flush_batches(case_batch, event_batch, case_writer, event_writer)

            if max_cases is not None and case_count >= max_cases:
                break

        _flush_batches(case_batch, event_batch, case_writer, event_writer)

    return IngestStats(
        case_count=case_count,
        event_count=event_count,
        activity_counts=activity_counts,
        sum_event_net_worth_eur=sum_event_net_worth,
        sum_final_case_net_worth_eur=sum_final_case_net_worth,
        unexpected_trace_keys=unexpected_trace_keys,
        unexpected_event_keys=unexpected_event_keys,
        user_resource_mismatch_count=user_resource_mismatch_count,
    )


def build_duckdb(out_dir: Path, db_path: Path) -> None:
    """Materialize cases and events tables in DuckDB from Parquet files."""
    cases_pq = (out_dir / "cases.parquet").resolve().as_posix()
    events_pq = (out_dir / "events.parquet").resolve().as_posix()
    if db_path.exists():
        db_path.unlink()

    con = duckdb.connect(str(db_path))
    try:
        con.execute(
            f"CREATE TABLE cases AS SELECT * FROM read_parquet('{cases_pq}');"
        )
        con.execute(
            f"CREATE TABLE events AS SELECT * FROM read_parquet('{events_pq}');"
        )
    finally:
        con.close()


def reconcile(db_path: Path, stats: IngestStats) -> dict[str, Any]:
    """Compare streaming source stats against DuckDB target tables."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        db_cases = con.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
        db_events = con.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        db_docs = con.execute(
            "SELECT COUNT(DISTINCT purchasing_document) FROM cases"
        ).fetchone()[0]
        db_users = con.execute(
            "SELECT COUNT(DISTINCT user_id) FROM events"
        ).fetchone()[0]
        db_final_worth = con.execute(
            "SELECT COALESCE(SUM(final_net_worth_eur), 0.0) FROM cases"
        ).fetchone()[0]
        db_event_worth = con.execute(
            "SELECT COALESCE(SUM(cumulative_net_worth_eur), 0.0) FROM events"
        ).fetchone()[0]
        db_activities = con.execute(
            """
            SELECT activity, COUNT(*) AS cnt
            FROM events
            GROUP BY activity
            ORDER BY cnt DESC, activity ASC
            """
        ).fetchall()
        cases_cols = con.execute("DESCRIBE cases").fetchall()
        events_cols = con.execute("DESCRIBE events").fetchall()
        user_breakdown = con.execute(
            """
            SELECT
                COUNT(DISTINCT CASE WHEN user_id LIKE 'user_%' THEN user_id END) AS human_users,
                COUNT(DISTINCT CASE WHEN user_id LIKE 'batch_%' THEN user_id END) AS batch_users,
                COUNT(DISTINCT CASE WHEN user_id NOT LIKE 'user_%' AND user_id NOT LIKE 'batch_%' THEN user_id END) AS other_users
            FROM events
            """
        ).fetchone()
        other_user_values = con.execute(
            """
            SELECT user_id, COUNT(*) AS cnt
            FROM events
            WHERE user_id NOT LIKE 'user_%' AND user_id NOT LIKE 'batch_%'
            GROUP BY user_id
            ORDER BY cnt DESC
            """
        ).fetchall()
        categories = con.execute(
            """
            SELECT item_category, COUNT(*) AS cnt
            FROM cases
            GROUP BY item_category
            ORDER BY cnt DESC
            """
        ).fetchall()
    finally:
        con.close()

    return {
        "source_cases": stats.case_count,
        "target_cases": db_cases,
        "source_events": stats.event_count,
        "target_events": db_events,
        "target_purchasing_documents": db_docs,
        "target_distinct_users": db_users,
        "user_breakdown": user_breakdown,
        "other_user_values": other_user_values,
        "source_final_worth": stats.sum_final_case_net_worth_eur,
        "target_final_worth": db_final_worth,
        "source_event_worth": stats.sum_event_net_worth_eur,
        "target_event_worth": db_event_worth,
        "source_activity_counts": dict(stats.activity_counts),
        "target_activity_counts": db_activities,
        "cases_schema": [(r[0], r[1]) for r in cases_cols],
        "events_schema": [(r[0], r[1]) for r in events_cols],
        "categories": categories,
        "unexpected_trace_keys": dict(stats.unexpected_trace_keys),
        "unexpected_event_keys": dict(stats.unexpected_event_keys),
        "user_resource_mismatch_count": stats.user_resource_mismatch_count,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Stream XES into Parquet and DuckDB.")
    parser.add_argument(
        "--xes",
        type=Path,
        default=Path("data/raw/BPI_Challenge_2019.xes"),
        help="Path to raw XES file.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/processed"),
        help="Output directory for Parquet and DuckDB files.",
    )
    parser.add_argument(
        "--max-cases",
        type=int,
        default=None,
        help="Optional cap on number of traces for quick test runs.",
    )
    args = parser.parse_args()

    stats = stream_xes_to_parquet(args.xes, args.out_dir, max_cases=args.max_cases)
    db_path = args.out_dir / "xray.duckdb"
    build_duckdb(args.out_dir, db_path)
    report = reconcile(db_path, stats)

    print("=== CASES SCHEMA ===")
    for col, dtype in report["cases_schema"]:
        print(f"  {col}: {dtype}")

    print("\n=== EVENTS SCHEMA ===")
    for col, dtype in report["events_schema"]:
        print(f"  {col}: {dtype}")

    print("\n=== RECONCILIATION SUMMARY ===")
    print(f"  Source cases : {report['source_cases']:,} | Target cases : {report['target_cases']:,}")
    print(f"  Source events: {report['source_events']:,} | Target events: {report['target_events']:,}")
    print(f"  Purchasing documents (distinct): {report['target_purchasing_documents']:,}")
    print(f"  Distinct User values: {report['target_distinct_users']:,}")
    print(f"  User breakdown (human, batch, other): {report['user_breakdown']}")
    print(f"  Other user values: {report['other_user_values']}")
    print(
        f"  Final case net worth sum (EUR): source={report['source_final_worth']:,.2f} | "
        f"target={report['target_final_worth']:,.2f}"
    )
    print(
        f"  All-event net worth sum (EUR): source={report['source_event_worth']:,.2f} | "
        f"target={report['target_event_worth']:,.2f}"
    )
    print(f"  Unexpected trace keys: {report['unexpected_trace_keys']}")
    print(f"  Unexpected event keys: {report['unexpected_event_keys']}")
    print(f"  User vs org:resource mismatches: {report['user_resource_mismatch_count']:,}")

    print("\n=== ITEM CATEGORIES ===")
    for cat, cnt in report["categories"]:
        print(f"  {cat}: {cnt:,}")

    print(f"\n=== ACTIVITIES ({len(report['target_activity_counts'])}) ===")
    for act, cnt in report["target_activity_counts"]:
        src_cnt = report["source_activity_counts"].get(act, 0)
        diff = cnt - src_cnt
        print(f"  {act}: target={cnt:,} | source={src_cnt:,} | diff={diff}")


if __name__ == "__main__":
    main()
