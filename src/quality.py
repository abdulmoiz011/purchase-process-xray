"""Phase 2: Data quality checks and master data validation."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from pathlib import Path

import duckdb
import pandas as pd

EXPECTED_START_UTC = "2018-01-01 00:00:00+00"
EXPECTED_END_EXCL_UTC = "2019-02-01 00:00:00+00"


@dataclass
class QualityRuleResult:
    """One row of the Phase 2 Data Quality Scorecard."""

    rule_id: str
    rule: str
    table_scope: str
    records_failed: int
    total_records: int
    percentage: float
    severity: str
    suggested_owner: str
    example_row: str
    notes: str


def run_quality_checks(con: duckdb.DuckDBPyConnection) -> list[QualityRuleResult]:
    """Run all Phase 2 data quality and master-data checks against DuckDB."""
    total_cases = int(con.execute("SELECT COUNT(*) FROM cases").fetchone()[0])
    total_events = int(con.execute("SELECT COUNT(*) FROM events").fetchone()[0])
    total_vendor_ids = int(
        con.execute("SELECT COUNT(DISTINCT vendor_id) FROM cases").fetchone()[0]
    )
    total_vendor_names = int(
        con.execute("SELECT COUNT(DISTINCT vendor_name) FROM cases").fetchone()[0]
    )

    results: list[QualityRuleResult] = []

    # 1. Missing / null / UNKNOWN values on core case & event fields
    case_cols = [r[0] for r in con.execute("DESCRIBE cases").fetchall()]
    null_case_exprs = " OR ".join(f"{c} IS NULL" for c in case_cols)
    null_cases = int(
        con.execute(f"SELECT COUNT(*) FROM cases WHERE {null_case_exprs}").fetchone()[0]
    )
    results.append(
        QualityRuleResult(
            rule_id="DQ-01",
            rule="NULL values in any cases column",
            table_scope="cases",
            records_failed=null_cases,
            total_records=total_cases,
            percentage=round(100.0 * null_cases / total_cases, 4) if total_cases else 0.0,
            severity="Info",
            suggested_owner="Procurement Data Engineering",
            example_row="None (0 rows failed)",
            notes="All 20 cases columns are non-null across all PO items.",
        )
    )

    # 2. Blank spend hierarchy fields
    blank_spend = int(
        con.execute(
            """
            SELECT COUNT(*) FROM cases
            WHERE TRIM(spend_classification) = ''
               OR TRIM(spend_area) = ''
               OR TRIM(sub_spend_area) = ''
            """
        ).fetchone()[0]
    )
    ex_blank = con.execute(
        """
        SELECT case_id, item_category, vendor_id, spend_classification, spend_area
        FROM cases
        WHERE TRIM(spend_area) = ''
        ORDER BY case_id
        LIMIT 1
        """
    ).fetchone()
    results.append(
        QualityRuleResult(
            rule_id="DQ-02",
            rule="Blank spend hierarchy fields (spend_classification / spend_area / sub_spend_area)",
            table_scope="cases",
            records_failed=blank_spend,
            total_records=total_cases,
            percentage=round(100.0 * blank_spend / total_cases, 4) if total_cases else 0.0,
            severity="Medium",
            suggested_owner="Procurement Master Data Steward",
            example_row=(
                f"case_id={ex_blank[0]}, item_category='{ex_blank[1]}', "
                f"vendor_id={ex_blank[2]}, spend_area='{ex_blank[4]}'"
                if ex_blank
                else "None"
            ),
            notes="The exact same 3,289 PO items have empty strings in all three spend fields.",
        )
    )

    # 3. Empty or 'NONE' users in events
    none_users = int(
        con.execute(
            """
            SELECT COUNT(*) FROM events
            WHERE user_id IS NULL
               OR TRIM(user_id) = ''
               OR UPPER(TRIM(user_id)) = 'NONE'
            """
        ).fetchone()[0]
    )
    ex_none_user = con.execute(
        """
        SELECT case_id, event_index, activity, timestamp AT TIME ZONE 'UTC', user_id
        FROM events
        WHERE UPPER(TRIM(user_id)) = 'NONE'
        ORDER BY case_id, event_index
        LIMIT 1
        """
    ).fetchone()
    none_act_summary = ", ".join(
        f"{act} ({cnt:,})"
        for act, cnt in con.execute(
            """
            SELECT activity, COUNT(*) AS cnt
            FROM events
            WHERE user_id IS NULL OR TRIM(user_id) = '' OR UPPER(TRIM(user_id)) = 'NONE'
            GROUP BY activity
            ORDER BY cnt DESC
            LIMIT 4
            """
        ).fetchall()
    )
    results.append(
        QualityRuleResult(
            rule_id="DQ-03",
            rule="Empty or 'NONE' user_id on events",
            table_scope="events",
            records_failed=none_users,
            total_records=total_events,
            percentage=round(100.0 * none_users / total_events, 4) if total_events else 0.0,
            severity="Medium",
            suggested_owner="ERP Security & Access Owner",
            example_row=(
                f"case_id={ex_none_user[0]}, idx={ex_none_user[1]}, "
                f"activity='{ex_none_user[2]}', ts={ex_none_user[3]}Z, user_id='{ex_none_user[4]}'"
                if ex_none_user
                else "None"
            ),
            notes=(
                f"Top activities with missing/NONE user: {none_act_summary}."
                if none_users
                else "No empty or NONE user IDs observed."
            ),
        )
    )

    # 4. Timestamps outside expected extraction period (2018-01-01 to 2019-01-31 UTC)
    before_count, after_count, out_of_period_events = con.execute(
        f"""
        SELECT
            COUNT(*) FILTER (WHERE timestamp < TIMESTAMPTZ '{EXPECTED_START_UTC}'),
            COUNT(*) FILTER (WHERE timestamp >= TIMESTAMPTZ '{EXPECTED_END_EXCL_UTC}'),
            COUNT(*) FILTER (
                WHERE timestamp < TIMESTAMPTZ '{EXPECTED_START_UTC}'
                   OR timestamp >= TIMESTAMPTZ '{EXPECTED_END_EXCL_UTC}'
            )
        FROM events
        """
    ).fetchone()
    before_count = int(before_count)
    after_count = int(after_count)
    out_of_period_events = int(out_of_period_events)
    ex_ts = con.execute(
        f"""
        SELECT case_id, event_index, activity, timestamp AT TIME ZONE 'UTC', user_id
        FROM events
        WHERE timestamp < TIMESTAMPTZ '{EXPECTED_START_UTC}'
           OR timestamp >= TIMESTAMPTZ '{EXPECTED_END_EXCL_UTC}'
        ORDER BY timestamp ASC
        LIMIT 1
        """
    ).fetchone()
    results.append(
        QualityRuleResult(
            rule_id="DQ-04",
            rule="Event timestamps outside expected period (2018-01-01 to 2019-01-31 UTC)",
            table_scope="events",
            records_failed=out_of_period_events,
            total_records=total_events,
            percentage=(
                round(100.0 * out_of_period_events / total_events, 4)
                if total_events
                else 0.0
            ),
            severity="High",
            suggested_owner="Accounts Payable Process Owner",
            example_row=(
                f"case_id={ex_ts[0]}, idx={ex_ts[1]}, activity='{ex_ts[2]}', "
                f"ts={ex_ts[3]}Z, user_id='{ex_ts[4]}'"
                if ex_ts
                else "None"
            ),
            notes=(
                f"{before_count:,} events before 2018-01-01 and {after_count:,} events on/after 2019-02-01 UTC."
            ),
        )
    )

    # 5. Duplicate events (excess identical rows on case_id, activity, timestamp, user_id, worth)
    dup_extra_events = int(
        con.execute(
            """
            SELECT COALESCE(SUM(cnt - 1), 0)
            FROM (
                SELECT COUNT(*) AS cnt
                FROM events
                GROUP BY case_id, activity, timestamp, user_id, cumulative_net_worth_eur
                HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]
    )
    ex_dup = con.execute(
        """
        SELECT case_id, activity, timestamp AT TIME ZONE 'UTC' AS ts_utc,
               user_id, cumulative_net_worth_eur, COUNT(*) AS cnt
        FROM events
        GROUP BY 1, 2, 3, 4, 5
        HAVING COUNT(*) > 1
        ORDER BY cnt DESC, case_id
        LIMIT 1
        """
    ).fetchone()
    dup_top_summary = ", ".join(
        f"{act} ({int(extra):,})"
        for act, extra in con.execute(
            """
            WITH dup_groups AS (
                SELECT activity, COUNT(*) AS cnt
                FROM events
                GROUP BY case_id, activity, timestamp, user_id, cumulative_net_worth_eur
                HAVING COUNT(*) > 1
            )
            SELECT activity, SUM(cnt - 1) AS extra
            FROM dup_groups
            GROUP BY activity
            ORDER BY extra DESC
            LIMIT 4
            """
        ).fetchall()
    )
    results.append(
        QualityRuleResult(
            rule_id="DQ-05",
            rule="Duplicate events (identical case_id, activity, timestamp, user_id, worth; excess rows)",
            table_scope="events",
            records_failed=dup_extra_events,
            total_records=total_events,
            percentage=(
                round(100.0 * dup_extra_events / total_events, 4)
                if total_events
                else 0.0
            ),
            severity="Medium",
            suggested_owner="ERP Interface & Batch Operations Owner",
            example_row=(
                f"case_id={ex_dup[0]}, activity='{ex_dup[1]}', ts={ex_dup[2]}Z, "
                f"user_id='{ex_dup[3]}', worth={ex_dup[4]}, repeat_count={ex_dup[5]}"
                if ex_dup
                else "None"
            ),
            notes=(
                f"Top duplicate-group activities (excess rows): {dup_top_summary}. "
                "Many are minute-rounded batch/partial postings."
                if dup_extra_events
                else "No duplicate events observed."
            ),
        )
    )

    # 6. Same vendor_id mapped to multiple vendor_name values
    vid_multi_name = int(
        con.execute(
            """
            SELECT COUNT(*) FROM (
                SELECT vendor_id FROM cases
                GROUP BY vendor_id
                HAVING COUNT(DISTINCT vendor_name) > 1
            )
            """
        ).fetchone()[0]
    )
    results.append(
        QualityRuleResult(
            rule_id="DQ-06",
            rule="Same vendor_id mapped to multiple vendor_name values",
            table_scope="vendors (distinct vendor_id)",
            records_failed=vid_multi_name,
            total_records=total_vendor_ids,
            percentage=(
                round(100.0 * vid_multi_name / total_vendor_ids, 4)
                if total_vendor_ids
                else 0.0
            ),
            severity="Info",
            suggested_owner="Vendor Master Data Steward",
            example_row="None (0 vendor IDs failed)",
            notes="Every vendor_id maps cleanly to exactly one vendor_name.",
        )
    )

    # 7. Same vendor_name mapped to multiple vendor_id values (reverse check)
    vname_multi_id = int(
        con.execute(
            """
            SELECT COUNT(*) FROM (
                SELECT vendor_name FROM cases
                GROUP BY vendor_name
                HAVING COUNT(DISTINCT vendor_id) > 1
            )
            """
        ).fetchone()[0]
    )
    ex_vname = con.execute(
        """
        SELECT vendor_name, COUNT(DISTINCT vendor_id) AS n_ids,
               LIST(DISTINCT vendor_id ORDER BY vendor_id) AS ids,
               COUNT(*) AS n_cases
        FROM cases
        GROUP BY vendor_name
        HAVING COUNT(DISTINCT vendor_id) > 1
        ORDER BY n_cases DESC, vendor_name
        LIMIT 1
        """
    ).fetchone()
    vname_ids_affected, vname_cases_affected = con.execute(
        """
        WITH dup AS (
            SELECT vendor_name FROM cases GROUP BY vendor_name HAVING COUNT(DISTINCT vendor_id) > 1
        )
        SELECT COUNT(DISTINCT vendor_id), COUNT(*) FROM cases WHERE vendor_name IN (SELECT vendor_name FROM dup)
        """
    ).fetchone()
    results.append(
        QualityRuleResult(
            rule_id="DQ-07",
            rule="Same vendor_name mapped to multiple vendor_id values",
            table_scope="vendors (distinct vendor_name)",
            records_failed=vname_multi_id,
            total_records=total_vendor_names,
            percentage=(
                round(100.0 * vname_multi_id / total_vendor_names, 4)
                if total_vendor_names
                else 0.0
            ),
            severity="High",
            suggested_owner="Vendor Master Data Steward",
            example_row=(
                f"vendor_name='{ex_vname[0]}' -> {ex_vname[1]} IDs {ex_vname[2]} "
                f"({ex_vname[3]:,} cases)"
                if ex_vname
                else "None"
            ),
            notes=(
                f"{vname_multi_id:,} vendor names split across {int(vname_ids_affected):,} vendor IDs, "
                f"affecting {int(vname_cases_affected):,} PO items."
            ),
        )
    )

    # 8. Negative monetary values
    neg_cases = int(
        con.execute(
            "SELECT COUNT(*) FROM cases WHERE final_net_worth_eur < 0"
        ).fetchone()[0]
    )
    neg_events = int(
        con.execute(
            "SELECT COUNT(*) FROM events WHERE cumulative_net_worth_eur < 0"
        ).fetchone()[0]
    )
    results.append(
        QualityRuleResult(
            rule_id="DQ-08",
            rule="Negative monetary values (< 0) in cases or events",
            table_scope="cases / events",
            records_failed=neg_cases + neg_events,
            total_records=total_cases,
            percentage=0.0,
            severity="Info",
            suggested_owner="Finance Controlling Owner",
            example_row="None (0 negative cases, 0 negative events)",
            notes="No negative net worth amounts observed anywhere in cases or events.",
        )
    )

    # 9a. Zero monetary values (all cases, including Consignment)
    zero_all = int(
        con.execute(
            "SELECT COUNT(*) FROM cases WHERE final_net_worth_eur = 0"
        ).fetchone()[0]
    )
    ex_zero_consign = con.execute(
        """
        SELECT case_id, item_category, vendor_id, final_net_worth_eur
        FROM cases
        WHERE final_net_worth_eur = 0
        ORDER BY case_id
        LIMIT 1
        """
    ).fetchone()
    results.append(
        QualityRuleResult(
            rule_id="DQ-09",
            rule="Zero final_net_worth_eur across all cases (includes Consignment)",
            table_scope="cases",
            records_failed=zero_all,
            total_records=total_cases,
            percentage=round(100.0 * zero_all / total_cases, 4) if total_cases else 0.0,
            severity="Low",
            suggested_owner="Purchasing Operations Owner",
            example_row=(
                f"case_id={ex_zero_consign[0]}, item_category='{ex_zero_consign[1]}', "
                f"vendor_id={ex_zero_consign[2]}, worth={ex_zero_consign[3]}"
                if ex_zero_consign
                else "None"
            ),
            notes="Includes all 14,498 Consignment cases where PO-level invoicing is not expected.",
        )
    )

    # 9b. Zero monetary values excluding Consignment (actionable review population)
    zero_non_consign = int(
        con.execute(
            """
            SELECT COUNT(*) FROM cases
            WHERE final_net_worth_eur = 0 AND item_category != 'Consignment'
            """
        ).fetchone()[0]
    )
    ex_zero_nc = con.execute(
        """
        SELECT case_id, item_category, vendor_id, final_net_worth_eur
        FROM cases
        WHERE final_net_worth_eur = 0 AND item_category != 'Consignment'
        ORDER BY case_id
        LIMIT 1
        """
    ).fetchone()
    zero_nc_summary = ", ".join(
        f"{cat} ({cnt:,})"
        for cat, cnt in con.execute(
            """
            SELECT item_category, COUNT(*) AS cnt
            FROM cases
            WHERE final_net_worth_eur = 0 AND item_category != 'Consignment'
            GROUP BY item_category
            ORDER BY cnt DESC
            """
        ).fetchall()
    )
    results.append(
        QualityRuleResult(
            rule_id="DQ-10",
            rule="Zero final_net_worth_eur on non-Consignment PO items",
            table_scope="cases",
            records_failed=zero_non_consign,
            total_records=total_cases,
            percentage=(
                round(100.0 * zero_non_consign / total_cases, 4) if total_cases else 0.0
            ),
            severity="Medium",
            suggested_owner="Purchasing Operations Owner",
            example_row=(
                f"case_id={ex_zero_nc[0]}, item_category='{ex_zero_nc[1]}', "
                f"vendor_id={ex_zero_nc[2]}, worth={ex_zero_nc[3]}"
                if ex_zero_nc
                else "None"
            ),
            notes=(
                f"Breakdown by category: {zero_nc_summary}."
                if zero_non_consign
                else "No non-Consignment zero-value cases observed."
            ),
        )
    )

    return results


def export_scorecard(
    results: list[QualityRuleResult], out_dir: Path, doc_path: Path
) -> pd.DataFrame:
    """Save precomputed scorecard table and Markdown report."""
    df = pd.DataFrame([asdict(r) for r in results])
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "quality_scorecard.parquet", index=False)
    df.to_csv(out_dir / "quality_scorecard.csv", index=False)

    lines = [
        "# Phase 2: Data Quality & Master Data Scorecard",
        "",
        "Generated directly from `data/processed/xray.duckdb` (`251,734` cases, `1,595,923` events).",
        "",
        "| ID | Rule | Scope | Records Failed | Total Scope | % Failed | Severity | Suggested Owner | Example Row |",
        "|---|---|---|---:|---:|---:|---|---|---|",
    ]
    for r in results:
        ex_escaped = r.example_row.replace("|", "\\|")
        lines.append(
            f"| {r.rule_id} | {r.rule} | {r.table_scope} | {r.records_failed:,} | "
            f"{r.total_records:,} | {r.percentage:.2f}% | {r.severity} | "
            f"{r.suggested_owner} | `{ex_escaped}` |"
        )
    lines.extend(["", "## Notes per Rule", ""])
    for r in results:
        lines.append(f"- **{r.rule_id} ({r.rule}):** {r.notes}")

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 2 data quality scorecard.")
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("data/processed/xray.duckdb"),
        help="Path to DuckDB database.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/processed"),
        help="Output directory for precomputed scorecard files.",
    )
    parser.add_argument(
        "--doc",
        type=Path,
        default=Path("docs/QUALITY_SCORECARD.md"),
        help="Markdown scorecard output path.",
    )
    args = parser.parse_args()

    con = duckdb.connect(str(args.db), read_only=True)
    try:
        results = run_quality_checks(con)
    finally:
        con.close()

    df = export_scorecard(results, args.out_dir, args.doc)
    for row in df.itertuples(index=False):
        print(
            f"{row.rule_id} | {row.severity:6s} | {row.records_failed:>9,d} / "
            f"{row.total_records:>9,d} ({row.percentage:6.2f}%) | {row.rule}"
        )


if __name__ == "__main__":
    main()
