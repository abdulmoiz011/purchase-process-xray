"""Phase 3: Category-specific process map, variant analysis, and conformance rules."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

OPEN_CUTOFF_UTC = "2018-11-01 00:00:00+00"

CONFORMANCE_SQL = """
WITH event_agg AS (
    SELECT
        e.case_id,
        SUM(CASE WHEN e.activity = 'Record Goods Receipt' THEN 1 ELSE 0 END) AS gr_cnt,
        SUM(CASE WHEN e.activity = 'Cancel Goods Receipt' THEN 1 ELSE 0 END) AS cgr_cnt,
        SUM(CASE WHEN e.activity = 'Record Invoice Receipt' THEN 1 ELSE 0 END) AS ir_cnt,
        SUM(CASE WHEN e.activity = 'Cancel Invoice Receipt' THEN 1 ELSE 0 END) AS cir_cnt,
        SUM(CASE WHEN e.activity = 'Vendor creates invoice' THEN 1 ELSE 0 END) AS vi_cnt,
        SUM(CASE WHEN e.activity = 'Clear Invoice' THEN 1 ELSE 0 END) AS clr_cnt,
        SUM(
            CASE
                WHEN e.activity IN ('Delete Purchase Order Item', 'SRM: Deleted')
                THEN 1 ELSE 0
            END
        ) AS del_cnt,
        MIN(CASE WHEN e.activity = 'Create Purchase Order Item' THEN e.event_index END) AS first_po_idx,
        MIN(CASE WHEN e.activity = 'Vendor creates invoice' THEN e.event_index END) AS first_vi_idx,
        MIN(CASE WHEN e.activity = 'Record Goods Receipt' THEN e.event_index END) AS first_gr_idx,
        MIN(CASE WHEN e.activity = 'Record Invoice Receipt' THEN e.event_index END) AS first_ir_idx,
        MIN(CASE WHEN e.activity = 'Clear Invoice' THEN e.event_index END) AS first_clr_idx,
        MIN(
            CASE
                WHEN e.activity IN (
                    'Release Purchase Order',
                    'SRM: Document Completed',
                    'Change Approval for Purchase Order'
                )
                THEN e.event_index
            END
        ) AS first_app_idx,
        MAX(
            CASE
                WHEN e.activity IN ('Change Price', 'Change Quantity')
                THEN e.event_index
            END
        ) AS last_chg_idx,
        COUNT(DISTINCT e.cumulative_net_worth_eur) AS distinct_worth_cnt
    FROM events e
    GROUP BY e.case_id
),
flags AS (
    SELECT
        c.case_id,
        c.purchasing_document,
        c.item_category,
        c.item_type,
        c.spend_area,
        c.vendor_id,
        c.vendor_name,
        c.event_count,
        c.first_event_ts,
        c.last_event_ts,
        c.final_net_worth_eur,
        (ea.gr_cnt - ea.cgr_cnt) AS net_gr,
        (ea.ir_cnt - ea.cir_cnt) AS net_ir,
        ea.clr_cnt,
        ea.del_cnt,
        CASE
            WHEN ea.del_cnt > 0 THEN 'deleted'
            WHEN c.item_category = 'Consignment' AND (ea.gr_cnt - ea.cgr_cnt) > 0 THEN 'completed'
            WHEN c.item_category != 'Consignment' AND ea.clr_cnt > 0 THEN 'completed'
            WHEN c.last_event_ts >= TIMESTAMPTZ '{cutoff}' THEN 'open_recent'
            ELSE 'stale_incomplete'
        END AS lifecycle_status,
        -- R1: Cleared/Invoiced without net Goods Receipt (3-way categories)
        CASE
            WHEN c.item_category = '3-way match, invoice after GR'
                 AND ((ea.ir_cnt - ea.cir_cnt) > 0 OR ea.clr_cnt > 0)
                 AND (ea.gr_cnt - ea.cgr_cnt) <= 0
                THEN TRUE
            WHEN c.item_category = '3-way match, invoice before GR'
                 AND ea.clr_cnt > 0
                 AND (ea.gr_cnt - ea.cgr_cnt) <= 0
                THEN TRUE
            ELSE FALSE
        END AS r1_missing_gr,
        -- R2: Invoice cleared without net Invoice Receipt or cleared before Invoice Receipt
        CASE
            WHEN c.item_category != 'Consignment'
                 AND ea.clr_cnt > 0
                 AND (
                     (ea.ir_cnt - ea.cir_cnt) <= 0
                     OR ea.first_ir_idx IS NULL
                     OR ea.first_clr_idx < ea.first_ir_idx
                 )
                THEN TRUE
            ELSE FALSE
        END AS r2_cleared_no_ir,
        -- R3: Wrong step order (invoice posted/cleared before first Goods Receipt)
        CASE
            WHEN c.item_category = '3-way match, invoice after GR'
                 AND (
                     (ea.first_ir_idx IS NOT NULL AND ea.first_gr_idx IS NOT NULL AND ea.first_ir_idx < ea.first_gr_idx)
                     OR (ea.first_clr_idx IS NOT NULL AND ea.first_gr_idx IS NOT NULL AND ea.first_clr_idx < ea.first_gr_idx)
                 )
                THEN TRUE
            WHEN c.item_category = '3-way match, invoice before GR'
                 AND ea.first_clr_idx IS NOT NULL
                 AND ea.first_gr_idx IS NOT NULL
                 AND ea.first_clr_idx < ea.first_gr_idx
                THEN TRUE
            ELSE FALSE
        END AS r3_wrong_order,
        -- R4: Price or quantity changed after approval, invoice receipt, or clearing
        CASE
            WHEN ea.last_chg_idx IS NOT NULL AND (
                (ea.first_app_idx IS NOT NULL AND ea.last_chg_idx > ea.first_app_idx)
                OR (ea.first_ir_idx IS NOT NULL AND ea.last_chg_idx > ea.first_ir_idx)
                OR (ea.first_clr_idx IS NOT NULL AND ea.last_chg_idx > ea.first_clr_idx)
            )
                THEN TRUE
            ELSE FALSE
        END AS r4_post_change,
        -- R5: Category-forbidden activity (invoice on Consignment; GR on 2-way match)
        CASE
            WHEN c.item_category = 'Consignment'
                 AND (ea.ir_cnt > 0 OR ea.vi_cnt > 0 OR ea.clr_cnt > 0)
                THEN TRUE
            WHEN c.item_category = '2-way match'
                 AND ea.gr_cnt > 0
                THEN TRUE
            ELSE FALSE
        END AS r5_forbidden_step,
        -- R6: Post-facto PO (vendor invoice created before PO item existed)
        CASE
            WHEN ea.first_vi_idx IS NOT NULL
                 AND ea.first_po_idx IS NOT NULL
                 AND ea.first_vi_idx < ea.first_po_idx
                THEN TRUE
            ELSE FALSE
        END AS r6_post_facto_po,
        -- Informational only: running net worth value shifted across events
        (ea.distinct_worth_cnt > 1) AS info_worth_shift
    FROM cases c
    JOIN event_agg ea ON c.case_id = ea.case_id
)
SELECT
    *,
    (r1_missing_gr OR r2_cleared_no_ir OR r3_wrong_order OR r4_post_change OR r5_forbidden_step) AS has_core_violation,
    (r1_missing_gr OR r2_cleared_no_ir OR r3_wrong_order OR r4_post_change OR r5_forbidden_step OR r6_post_facto_po) AS has_any_violation,
    CONCAT_WS(
        ',',
        CASE WHEN r1_missing_gr THEN 'R1' END,
        CASE WHEN r2_cleared_no_ir THEN 'R2' END,
        CASE WHEN r3_wrong_order THEN 'R3' END,
        CASE WHEN r4_post_change THEN 'R4' END,
        CASE WHEN r5_forbidden_step THEN 'R5' END,
        CASE WHEN r6_post_facto_po THEN 'R6' END
    ) AS violation_rules,
    CASE
        WHEN (r1_missing_gr OR r2_cleared_no_ir OR r3_wrong_order OR r4_post_change OR r5_forbidden_step OR r6_post_facto_po)
            THEN 'violation'
        WHEN lifecycle_status = 'deleted' THEN 'deleted_clean'
        WHEN lifecycle_status = 'open_recent' THEN 'open_recent'
        WHEN lifecycle_status = 'stale_incomplete' THEN 'stale_incomplete'
        ELSE 'conformant'
    END AS conformance_bucket
FROM flags
"""


def evaluate_conformance(
    con: duckdb.DuckDBPyConnection, open_cutoff_utc: str = OPEN_CUTOFF_UTC
) -> pd.DataFrame:
    """Evaluate conformance rules R1-R6 and lifecycle status for every PO item."""
    sql = CONFORMANCE_SQL.format(cutoff=open_cutoff_utc)
    return con.execute(sql).df()


def build_cat_spend_summary(cases_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize conformance counts grouped by item_category and spend_area for fast dashboard filtering."""
    df = cases_df.copy()
    df["spend_area_clean"] = df["spend_area"].fillna("").astype(str).str.strip().replace("", "(Blank)")
    grouped = (
        df.groupby(["item_category", "spend_area_clean"], as_index=False)
        .agg(
            total_cases=("case_id", "count"),
            conformant=("conformance_bucket", lambda s: int((s == "conformant").sum())),
            violation_all=("conformance_bucket", lambda s: int((s == "violation").sum())),
            violation_core=("has_core_violation", "sum"),
            open_recent=("conformance_bucket", lambda s: int((s == "open_recent").sum())),
            stale_incomplete=("conformance_bucket", lambda s: int((s == "stale_incomplete").sum())),
            deleted_clean=("conformance_bucket", lambda s: int((s == "deleted_clean").sum())),
            r1_missing_gr=("r1_missing_gr", "sum"),
            r2_cleared_no_ir=("r2_cleared_no_ir", "sum"),
            r3_wrong_order=("r3_wrong_order", "sum"),
            r4_post_change=("r4_post_change", "sum"),
            r5_forbidden_step=("r5_forbidden_step", "sum"),
            r6_post_facto_po=("r6_post_facto_po", "sum"),
            worth_sum=("final_net_worth_eur", "sum"),
        )
        .rename(columns={"spend_area_clean": "spend_area"})
    )
    for col in (
        "violation_core",
        "r1_missing_gr",
        "r2_cleared_no_ir",
        "r3_wrong_order",
        "r4_post_change",
        "r5_forbidden_step",
        "r6_post_facto_po",
    ):
        grouped[col] = grouped[col].astype(int)
    return grouped.sort_values("total_cases", ascending=False).reset_index(drop=True)


def build_category_summary(cases_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize conformance buckets and rule counts by item_category."""
    rows = []
    for cat, grp in cases_df.groupby("item_category", sort=True):
        total = len(grp)
        conformant = int((grp["conformance_bucket"] == "conformant").sum())
        violation = int((grp["conformance_bucket"] == "violation").sum())
        core_violation = int(grp["has_core_violation"].sum())
        open_recent = int((grp["conformance_bucket"] == "open_recent").sum())
        stale = int((grp["conformance_bucket"] == "stale_incomplete").sum())
        deleted_clean = int((grp["conformance_bucket"] == "deleted_clean").sum())
        closed_evaluable = conformant + violation
        rows.append(
            {
                "item_category": cat,
                "total_cases": total,
                "conformant": conformant,
                "violation_all": violation,
                "violation_core_r1_r5": core_violation,
                "open_recent": open_recent,
                "stale_incomplete": stale,
                "deleted_clean": deleted_clean,
                "off_path_pct_all_cases": round(100.0 * violation / total, 2) if total else 0.0,
                "off_path_pct_core_all": round(100.0 * core_violation / total, 2) if total else 0.0,
                "off_path_pct_evaluable": (
                    round(100.0 * violation / closed_evaluable, 2) if closed_evaluable else 0.0
                ),
                "r1_missing_gr": int(grp["r1_missing_gr"].sum()),
                "r2_cleared_no_ir": int(grp["r2_cleared_no_ir"].sum()),
                "r3_wrong_order": int(grp["r3_wrong_order"].sum()),
                "r4_post_change": int(grp["r4_post_change"].sum()),
                "r5_forbidden_step": int(grp["r5_forbidden_step"].sum()),
                "r6_post_facto_po": int(grp["r6_post_facto_po"].sum()),
                "info_worth_shift": int(grp["info_worth_shift"].sum()),
            }
        )
    summary_df = pd.DataFrame(rows).sort_values("total_cases", ascending=False).reset_index(drop=True)
    return summary_df


def compute_process_maps(
    con: duckdb.DuckDBPyConnection, top_variants: int = 10, top_edges: int = 20
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract top process variants and directly-follows edges per item_category."""
    variants_df = con.execute(
        f"""
        WITH trace_variants AS (
            SELECT
                c.case_id,
                c.item_category,
                STRING_AGG(e.activity, ' -> ' ORDER BY e.event_index) AS variant
            FROM cases c
            JOIN events e ON c.case_id = e.case_id
            GROUP BY c.case_id, c.item_category
        ),
        counts AS (
            SELECT
                item_category,
                variant,
                COUNT(*) AS case_count,
                ROW_NUMBER() OVER (PARTITION BY item_category ORDER BY COUNT(*) DESC, variant) AS rn
            FROM trace_variants
            GROUP BY item_category, variant
        ),
        cat_totals AS (
            SELECT item_category, COUNT(*) AS cat_total FROM cases GROUP BY item_category
        )
        SELECT
            c.item_category,
            c.rn AS rank,
            c.case_count,
            ROUND(100.0 * c.case_count / ct.cat_total, 2) AS pct_of_category,
            c.variant
        FROM counts c
        JOIN cat_totals ct ON c.item_category = ct.item_category
        WHERE c.rn <= {top_variants}
        ORDER BY c.item_category, c.rn
        """
    ).df()

    dfg_df = con.execute(
        f"""
        WITH ordered AS (
            SELECT
                c.item_category,
                e.activity AS source_activity,
                LEAD(e.activity) OVER (PARTITION BY e.case_id ORDER BY e.event_index) AS target_activity
            FROM events e
            JOIN cases c ON e.case_id = c.case_id
        ),
        edges AS (
            SELECT
                item_category,
                source_activity,
                target_activity,
                COUNT(*) AS transition_count,
                ROW_NUMBER() OVER (
                    PARTITION BY item_category
                    ORDER BY COUNT(*) DESC, source_activity, target_activity
                ) AS rn
            FROM ordered
            WHERE target_activity IS NOT NULL
            GROUP BY item_category, source_activity, target_activity
        )
        SELECT item_category, rn AS rank, source_activity, target_activity, transition_count
        FROM edges
        WHERE rn <= {top_edges}
        ORDER BY item_category, rn
        """
    ).df()

    return variants_df, dfg_df


def sample_traced_cases(
    con: duckdb.DuckDBPyConnection, cases_df: pd.DataFrame, max_cases: int = 10
) -> list[dict]:
    """Select up to 10 diverse flagged cases across rules/categories and fetch full event timelines."""
    flagged = cases_df[cases_df["has_any_violation"]].copy()
    selected_ids: list[str] = []

    # Pick representative cases covering every triggered rule and category
    target_filters = [
        ("R1", flagged["r1_missing_gr"] & (flagged["item_category"] == "3-way match, invoice after GR")),
        ("R1", flagged["r1_missing_gr"] & (flagged["item_category"] == "3-way match, invoice before GR")),
        ("R2", flagged["r2_cleared_no_ir"] & (flagged["item_category"] == "3-way match, invoice before GR")),
        ("R2", flagged["r2_cleared_no_ir"] & (flagged["item_category"] == "2-way match")),
        ("R3", flagged["r3_wrong_order"] & (flagged["item_category"] == "3-way match, invoice before GR")),
        ("R4", flagged["r4_post_change"] & (flagged["item_category"] == "3-way match, invoice after GR")),
        ("R4", flagged["r4_post_change"] & (flagged["item_category"] == "3-way match, invoice before GR")),
        ("R4", flagged["r4_post_change"] & (flagged["item_category"] == "Consignment")),
        ("R6", flagged["r6_post_facto_po"] & (flagged["item_category"] == "2-way match")),
        ("R6", flagged["r6_post_facto_po"] & (flagged["item_category"] == "3-way match, invoice after GR")),
    ]
    for _, mask in target_filters:
        if len(selected_ids) >= max_cases:
            break
        candidates = flagged.loc[mask & ~flagged["case_id"].isin(selected_ids), "case_id"]
        if not candidates.empty:
            selected_ids.append(str(candidates.iloc[0]))

    if len(selected_ids) < max_cases:
        for cid in flagged["case_id"]:
            if len(selected_ids) >= max_cases:
                break
            if str(cid) not in selected_ids:
                selected_ids.append(str(cid))

    traces = []
    for cid in selected_ids:
        meta = cases_df.loc[cases_df["case_id"] == cid].iloc[0]
        events = con.execute(
            """
            SELECT event_index, activity, timestamp AT TIME ZONE 'UTC' AS ts_utc, user_id, cumulative_net_worth_eur
            FROM events
            WHERE case_id = ?
            ORDER BY event_index
            """,
            [cid],
        ).fetchall()
        traces.append(
            {
                "case_id": cid,
                "item_category": meta["item_category"],
                "lifecycle_status": meta["lifecycle_status"],
                "violation_rules": meta["violation_rules"],
                "net_gr": int(meta["net_gr"]),
                "net_ir": int(meta["net_ir"]),
                "events": events,
            }
        )
    return traces


def write_conformance_doc(
    summary_df: pd.DataFrame,
    variants_df: pd.DataFrame,
    dfg_df: pd.DataFrame,
    traced_cases: list[dict],
    doc_path: Path,
) -> None:
    """Write docs/CONFORMANCE.md with Q1 answers, variants, DFG, and 10 hand-traced cases."""
    tot_cases = int(summary_df["total_cases"].sum())
    tot_viol = int(summary_df["violation_all"].sum())
    tot_core = int(summary_df["violation_core_r1_r5"].sum())
    tot_conf = int(summary_df["conformant"].sum())
    tot_open = int(summary_df["open_recent"].sum())
    tot_stale = int(summary_df["stale_incomplete"].sum())
    tot_del = int(summary_df["deleted_clean"].sum())
    tot_eval = tot_conf + tot_viol

    lines = [
        "# Phase 3: Process Map, Variants & Conformance (Q1)",
        "",
        "## Q1 Answer: Share of Purchase Order Items Off the Expected Path",
        "",
        f"- **Total PO items analyzed:** `{tot_cases:,}`",
        f"- **Off-path (all rules `R1`–`R6`, across all items):** `{tot_viol:,}` / `{tot_cases:,}` (**{100.0 * tot_viol / tot_cases:.2f}%**)",
        f"- **Off-path (core matching/change rules `R1`–`R5` only, excluding post-facto PO `R6`):** `{tot_core:,}` / `{tot_cases:,}` (**{100.0 * tot_core / tot_cases:.2f}%**)",
        f"- **Off-path among closed/evaluable items (`conformant + violation = {tot_eval:,}`):** **{100.0 * tot_viol / tot_eval:.2f}%**",
        f"- **Lifecycle separation (not counted as violations unless a rule triggered):** `{tot_conf:,}` conformant completed, `{tot_open:,}` open recent (`>= 2018-11-01`), `{tot_stale:,}` stale incomplete (`< 2018-11-01`), and `{tot_del:,}` cleanly deleted items.",
        "",
        "## Category Breakdown",
        "",
        "| Item Category | Total | Conformant | Violation (R1-R6) | Core (R1-R5) | Open Recent | Stale Incomplete | Deleted Clean | Off-Path % (All) | Off-Path % (Evaluable) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary_df.itertuples(index=False):
        lines.append(
            f"| {r.item_category} | {r.total_cases:,} | {r.conformant:,} | {r.violation_all:,} | "
            f"{r.violation_core_r1_r5:,} | {r.open_recent:,} | {r.stale_incomplete:,} | "
            f"{r.deleted_clean:,} | {r.off_path_pct_all_cases:.2f}% | {r.off_path_pct_evaluable:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Rule Breakdown by Category",
            "",
            "| Item Category | R1 Missing GR | R2 Cleared No IR | R3 Wrong Order | R4 Post-Approval/IR Change | R5 Forbidden Step | R6 Post-Facto PO | Info: Worth Shift |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in summary_df.itertuples(index=False):
        lines.append(
            f"| {r.item_category} | {r.r1_missing_gr:,} | {r.r2_cleared_no_ir:,} | "
            f"{r.r3_wrong_order:,} | {r.r4_post_change:,} | {r.r5_forbidden_step:,} | "
            f"{r.r6_post_facto_po:,} | {r.info_worth_shift:,} |"
        )

    lines.extend(["", "## Top 5 Process Variants & Top Directly-Follows Edges per Category", ""])
    for cat in summary_df["item_category"]:
        lines.append(f"### {cat}")
        lines.append("**Top 5 Variants:**")
        for v in variants_df[variants_df["item_category"] == cat].head(5).itertuples(index=False):
            lines.append(f"- `#{v.rank}` (`{v.case_count:,}`, `{v.pct_of_category:.2f}%`): `{v.variant}`")
        lines.append("")
        lines.append("**Top 5 Process Map Transitions:**")
        for e in dfg_df[dfg_df["item_category"] == cat].head(5).itertuples(index=False):
            lines.append(f"- `{e.source_activity}` -> `{e.target_activity}` (`{e.transition_count:,}`)")
        lines.append("")

    lines.extend(["## Hand-Traced Flagged Cases (10 Verification Examples)", ""])
    for i, tc in enumerate(traced_cases, start=1):
        lines.append(
            f"### Trace {i}: `{tc['case_id']}` | {tc['item_category']} | Rules: `{tc['violation_rules']}` "
            f"| Status: `{tc['lifecycle_status']}` | net_gr={tc['net_gr']}, net_ir={tc['net_ir']}"
        )
        for idx, act, ts_utc, user_id, worth in tc["events"]:
            lines.append(f"- `[{idx}]` `{ts_utc}Z` | **{act}** | user=`{user_id}` | worth={worth}")
        lines.append("")

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 3 conformance & process map analysis.")
    parser.add_argument("--db", type=Path, default=Path("data/processed/xray.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--doc", type=Path, default=Path("docs/CONFORMANCE.md"))
    args = parser.parse_args()

    con = duckdb.connect(str(args.db), read_only=True)
    try:
        cases_df = evaluate_conformance(con)
        summary_df = build_category_summary(cases_df)
        variants_df, dfg_df = compute_process_maps(con)
        traced = sample_traced_cases(con, cases_df, max_cases=10)
    finally:
        con.close()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cases_df.to_parquet(args.out_dir / "conformance_cases.parquet", index=False)
    build_cat_spend_summary(cases_df).to_parquet(
        args.out_dir / "conformance_by_cat_spend.parquet", index=False
    )
    summary_df.to_parquet(args.out_dir / "conformance_summary.parquet", index=False)
    summary_df.to_csv(args.out_dir / "conformance_summary.csv", index=False)
    variants_df.to_parquet(args.out_dir / "process_variants.parquet", index=False)
    dfg_df.to_parquet(args.out_dir / "process_dfg.parquet", index=False)

    write_conformance_doc(summary_df, variants_df, dfg_df, traced, args.doc)

    print("=== CONFORMANCE SUMMARY BY CATEGORY ===")
    print(summary_df.to_string(index=False))
    print(f"\nHand-traced {len(traced)} flagged cases written to {args.doc}.")


if __name__ == "__main__":
    main()
