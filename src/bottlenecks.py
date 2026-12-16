"""Phase 4: Waiting time bottlenecks (p50/p90) and rework analysis."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

MIN_GROUP_CASES = 30
VALID_START_UTC = "2018-01-01 00:00:00+00"
VALID_END_EXCL_UTC = "2019-02-01 00:00:00+00"

STEP_PAIRS: list[tuple[str, str, str]] = [
    ("Req -> PO", "Create Purchase Requisition Item", "Create Purchase Order Item"),
    ("PO -> GR", "Create Purchase Order Item", "Record Goods Receipt"),
    ("Vendor Invoice -> IR", "Vendor creates invoice", "Record Invoice Receipt"),
    ("GR -> IR", "Record Goods Receipt", "Record Invoice Receipt"),
    ("IR -> Remove Block", "Record Invoice Receipt", "Remove Payment Block"),
    ("Remove Block -> Clear", "Remove Payment Block", "Clear Invoice"),
    ("IR -> Clear", "Record Invoice Receipt", "Clear Invoice"),
]

REWORK_ACTIVITIES: list[tuple[str, str]] = [
    ("Change", "Change Price"),
    ("Change", "Change Quantity"),
    ("Change", "Change Delivery Indicator"),
    ("Change", "Change Approval for Purchase Order"),
    ("Change", "Change Storage Location"),
    ("Change", "Change Currency"),
    ("Change", "Change Final Invoice Indicator"),
    ("Change", "Change payment term"),
    ("Change", "Change Rejection Indicator"),
    ("Change", "SRM: Change was Transmitted"),
    ("Change", "Update Order Confirmation"),
    ("Reversal", "Cancel Goods Receipt"),
    ("Reversal", "Cancel Invoice Receipt"),
    ("Reversal", "Cancel Subsequent Invoice"),
    ("Reversal", "Delete Purchase Order Item"),
    ("Reversal", "SRM: Deleted"),
    ("Block", "Remove Payment Block"),
    ("Block", "Set Payment Block"),
    ("Block", "Block Purchase Order Item"),
]


def compute_step_durations(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Compute per-case waiting times (in days) for every configured milestone step pair."""
    frames: list[pd.DataFrame] = []
    for step_label, act_a, act_b in STEP_PAIRS:
        df = con.execute(
            f"""
            WITH per_case AS (
                SELECT
                    e.case_id,
                    MIN(CASE WHEN e.activity = ? THEN e.timestamp END) AS ts_a,
                    MIN(CASE WHEN e.activity = ? THEN e.timestamp END) AS ts_b,
                    MIN(CASE WHEN e.activity = ? THEN e.event_index END) AS idx_a,
                    MIN(CASE WHEN e.activity = ? THEN e.event_index END) AS idx_b
                FROM events e
                WHERE e.activity IN (?, ?)
                GROUP BY e.case_id
            )
            SELECT
                p.case_id,
                c.item_category,
                CASE WHEN TRIM(c.spend_area) = '' THEN '(Blank)' ELSE c.spend_area END AS spend_area,
                c.vendor_id,
                c.vendor_name,
                ? AS step_name,
                EXTRACT(EPOCH FROM (p.ts_b - p.ts_a)) / 86400.0 AS wait_days
            FROM per_case p
            JOIN cases c ON p.case_id = c.case_id
            WHERE p.ts_a IS NOT NULL
              AND p.ts_b IS NOT NULL
              AND p.idx_a < p.idx_b
              AND p.ts_b >= p.ts_a
              AND p.ts_a >= TIMESTAMPTZ '{VALID_START_UTC}'
              AND p.ts_b < TIMESTAMPTZ '{VALID_END_EXCL_UTC}'
            """,
            [act_a, act_b, act_a, act_b, act_a, act_b, step_label],
        ).df()
        frames.append(df)
    if not frames:
        return pd.DataFrame(
            columns=[
                "case_id",
                "item_category",
                "spend_area",
                "vendor_id",
                "vendor_name",
                "step_name",
                "wait_days",
            ]
        )
    return pd.concat(frames, ignore_index=True)


def summarize_waits(
    durations_df: pd.DataFrame,
    group_cols: list[str],
    min_cases: int = MIN_GROUP_CASES,
) -> pd.DataFrame:
    """Aggregate case_count, median (p50), and 90th percentile (p90) waits for groups >= min_cases."""
    if durations_df.empty:
        return pd.DataFrame(
            columns=[*group_cols, "case_count", "p50_days", "p90_days", "mean_days"]
        )
    grouped = (
        durations_df.groupby(group_cols, as_index=False)["wait_days"]
        .agg(
            case_count="count",
            p50_days="median",
            p90_days=lambda s: float(s.quantile(0.90)),
            mean_days="mean",
        )
    )
    filtered = grouped[grouped["case_count"] >= min_cases].copy()
    for col in ("p50_days", "p90_days", "mean_days"):
        filtered[col] = filtered[col].round(2)
    return filtered.sort_values(
        ["p50_days", "p90_days", "case_count"], ascending=[False, False, False]
    ).reset_index(drop=True)


def compute_rework_summary(con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, dict[str, int]]:
    """Count rework events (changes, reversals, blocks) and repeated-action cases."""
    type_map = {act: rtype for rtype, act in REWORK_ACTIVITIES}
    placeholders = ",".join("?" for _ in REWORK_ACTIVITIES)
    acts = [act for _, act in REWORK_ACTIVITIES]

    rows = con.execute(
        f"""
        WITH per_case_act AS (
            SELECT case_id, activity, COUNT(*) AS cnt
            FROM events
            WHERE activity IN ({placeholders})
            GROUP BY case_id, activity
        )
        SELECT
            activity,
            SUM(cnt) AS event_count,
            COUNT(*) AS case_count,
            COUNT(*) FILTER (WHERE cnt > 1) AS repeated_case_count
        FROM per_case_act
        GROUP BY activity
        ORDER BY event_count DESC, activity
        """,
        acts,
    ).fetchall()

    rework_df = pd.DataFrame(
        [
            {
                "rework_type": type_map[act],
                "activity": act,
                "event_count": int(ev_cnt),
                "case_count": int(c_cnt),
                "repeated_case_count": int(rep_cnt),
            }
            for act, ev_cnt, c_cnt, rep_cnt in rows
        ]
    )

    totals = con.execute(
        f"""
        WITH per_case AS (
            SELECT
                case_id,
                MAX(CASE WHEN activity IN ({placeholders}) THEN 1 ELSE 0 END) AS any_rework
            FROM events
            GROUP BY case_id
        ),
        rep_cases AS (
            SELECT COUNT(DISTINCT case_id) AS n_rep
            FROM (
                SELECT case_id, activity
                FROM events
                WHERE activity IN ({placeholders})
                GROUP BY case_id, activity
                HAVING COUNT(*) > 1
            )
        )
        SELECT
            (SELECT COUNT(*) FROM per_case WHERE any_rework = 1) AS cases_with_any_rework,
            (SELECT n_rep FROM rep_cases) AS cases_with_repeated_rework
        """,
        [*acts, *acts],
    ).fetchone()

    meta = {
        "cases_with_any_rework": int(totals[0]),
        "cases_with_repeated_rework": int(totals[1]),
    }
    return rework_df, meta


def write_bottlenecks_doc(
    by_step: pd.DataFrame,
    by_cat: pd.DataFrame,
    by_spend: pd.DataFrame,
    by_vendor: pd.DataFrame,
    rework_df: pd.DataFrame,
    rework_meta: dict[str, int],
    doc_path: Path,
) -> None:
    """Write docs/BOTTLENECKS.md answering Q2 with top 5 lists and rework counts."""
    top5_steps = by_step.head(5)
    top5_spend_ir_clr = by_spend[by_spend["step_name"] == "IR -> Clear"].head(5)
    top5_vendor_ir_clr = by_vendor[by_vendor["step_name"] == "IR -> Clear"].head(5)
    top5_vendor_po_gr = by_vendor[by_vendor["step_name"] == "PO -> GR"].head(5)

    lines = [
        "# Phase 4: Waiting Time Bottlenecks & Rework (Q2)",
        "",
        "All durations are measured in **days** within the valid log period (`2018-01-01` to `2019-01-31` UTC) where step A precedes step B (`event_index_A < event_index_B` and `ts_B >= ts_A`). Groups with `< 30` cases are excluded.",
        "",
        "## Q2 Top 5 Longest Waits (Overall Process Steps)",
        "",
        "| Rank | Step Transition | Cases (`n >= 30`) | Median (`p50`, days) | 90th Percentile (`p90`, days) | Mean (days) |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for i, r in enumerate(top5_steps.itertuples(index=False), start=1):
        lines.append(
            f"| {i} | {r.step_name} | {r.case_count:,} | {r.p50_days:.2f} | {r.p90_days:.2f} | {r.mean_days:.2f} |"
        )

    lines.extend(
        [
            "",
            "## All Milestone Step Transitions (Overall)",
            "",
            "| Step Transition | Cases | Median (`p50`, days) | `p90` (days) | Mean (days) |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for r in by_step.itertuples(index=False):
        lines.append(
            f"| {r.step_name} | {r.case_count:,} | {r.p50_days:.2f} | {r.p90_days:.2f} | {r.mean_days:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Split by Item Category (`n >= 30`)",
            "",
            "| Item Category | Step | Cases | `p50` (days) | `p90` (days) |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for r in by_cat.itertuples(index=False):
        lines.append(
            f"| {r.item_category} | {r.step_name} | {r.case_count:,} | {r.p50_days:.2f} | {r.p90_days:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Top 5 Slowest Spend Areas on `IR -> Clear` (`n >= 30`)",
            "",
            "| Spend Area | Cases | `p50` (days) | `p90` (days) |",
            "|---|---:|---:|---:|",
        ]
    )
    for r in top5_spend_ir_clr.itertuples(index=False):
        lines.append(
            f"| {r.spend_area} | {r.case_count:,} | {r.p50_days:.2f} | {r.p90_days:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Top 5 Slowest Vendors on `IR -> Clear` (`n >= 30`)",
            "",
            "| Vendor ID | Vendor Name | Cases | `p50` (days) | `p90` (days) |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for r in top5_vendor_ir_clr.itertuples(index=False):
        lines.append(
            f"| {r.vendor_id} | {r.vendor_name} | {r.case_count:,} | {r.p50_days:.2f} | {r.p90_days:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Top 5 Slowest Vendors on `PO -> GR` (`n >= 30`)",
            "",
            "| Vendor ID | Vendor Name | Cases | `p50` (days) | `p90` (days) |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for r in top5_vendor_po_gr.itertuples(index=False):
        lines.append(
            f"| {r.vendor_id} | {r.vendor_name} | {r.case_count:,} | {r.p50_days:.2f} | {r.p90_days:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Rework Counts (Changes, Reversals & Blocks)",
            "",
            f"- **Cases with at least one rework/block activity:** `{rework_meta['cases_with_any_rework']:,}`",
            f"- **Cases with repeated occurrences (`>1`) of the same rework/block activity:** `{rework_meta['cases_with_repeated_rework']:,}`",
            "",
            "| Type | Activity | Events | Cases Affected | Cases with Repeated (`>1`) |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for r in rework_df.itertuples(index=False):
        lines.append(
            f"| {r.rework_type} | {r.activity} | {r.event_count:,} | {r.case_count:,} | {r.repeated_case_count:,} |"
        )

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 4 bottleneck & rework analysis.")
    parser.add_argument("--db", type=Path, default=Path("data/processed/xray.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--doc", type=Path, default=Path("docs/BOTTLENECKS.md"))
    args = parser.parse_args()

    con = duckdb.connect(str(args.db), read_only=True)
    try:
        durations_df = compute_step_durations(con)
        rework_df, rework_meta = compute_rework_summary(con)
    finally:
        con.close()

    by_step = summarize_waits(durations_df, ["step_name"])
    by_cat = summarize_waits(durations_df, ["item_category", "step_name"])
    by_spend = summarize_waits(durations_df, ["spend_area", "step_name"])
    by_vendor = summarize_waits(durations_df, ["vendor_id", "vendor_name", "step_name"])

    args.out_dir.mkdir(parents=True, exist_ok=True)
    by_step.to_parquet(args.out_dir / "bottlenecks_by_step.parquet", index=False)
    by_cat.to_parquet(args.out_dir / "bottlenecks_by_category.parquet", index=False)
    by_spend.to_parquet(args.out_dir / "bottlenecks_by_spend_area.parquet", index=False)
    by_vendor.to_parquet(args.out_dir / "bottlenecks_by_vendor.parquet", index=False)
    rework_df.to_parquet(args.out_dir / "rework_summary.parquet", index=False)

    write_bottlenecks_doc(
        by_step, by_cat, by_spend, by_vendor, rework_df, rework_meta, args.doc
    )

    print("=== TOP 5 BOTTLENECK STEPS (OVERALL) ===")
    print(by_step.head(5).to_string(index=False))
    print("\n=== TOP 5 SPEND AREAS ON IR -> CLEAR (n>=30) ===")
    print(by_spend[by_spend["step_name"] == "IR -> Clear"].head(5).to_string(index=False))
    print("\n=== TOP 5 VENDORS ON IR -> CLEAR (n>=30) ===")
    print(by_vendor[by_vendor["step_name"] == "IR -> Clear"].head(5).to_string(index=False))
    print("\n=== REWORK META ===", rework_meta)


if __name__ == "__main__":
    main()
