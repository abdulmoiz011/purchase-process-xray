"""Phase 5: Segregation of duties (SoD) and Q3 priority review ranking.

Note: Event logs record *who executed an activity* in the observed transactions,
not the full set of ERP roles or permissions a user holds.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

SOD_RULES: list[tuple[str, str, str, str, int]] = [
    ("SOD-1", "Create PO & Record GR", "Create Purchase Order Item", "Record Goods Receipt", 4),
    ("SOD-2", "Record GR & Record IR", "Record Goods Receipt", "Record Invoice Receipt", 5),
    ("SOD-3", "Create PO & Record IR", "Create Purchase Order Item", "Record Invoice Receipt", 5),
    ("SOD-4", "Record IR & Clear Invoice", "Record Invoice Receipt", "Clear Invoice", 5),
    ("SOD-5", "Remove Block & Clear Invoice", "Remove Payment Block", "Clear Invoice", 5),
    ("SOD-6", "Create PO & Clear Invoice", "Create Purchase Order Item", "Clear Invoice", 5),
    ("SOD-7", "Create Req & Create PO", "Create Purchase Requisition Item", "Create Purchase Order Item", 3),
    ("SOD-8", "Release PO & Change Price", "Release Purchase Order", "Change Price", 4),
]


def compute_sod_tables(
    con: duckdb.DuckDBPyConnection,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compute user-type stats, SoD rule summary (human vs batch), top human SoD users, and case-level human SoD flags."""
    user_types_df = con.execute(
        """
        SELECT
            CASE
                WHEN user_id LIKE 'user_%' THEN 'Human (user_*)'
                WHEN user_id LIKE 'batch_%' THEN 'Batch (batch_*)'
                ELSE 'Unattributed (NONE)'
            END AS user_type,
            COUNT(*) AS event_count,
            COUNT(DISTINCT user_id) AS distinct_users,
            COUNT(DISTINCT case_id) AS distinct_cases
        FROM events
        GROUP BY 1
        ORDER BY event_count DESC
        """
    ).df()

    summary_rows = []
    human_case_rule_frames: list[pd.DataFrame] = []
    human_user_rule_frames: list[pd.DataFrame] = []

    for sod_id, label, act_a, act_b, severity_weight in SOD_RULES:
        overlaps = con.execute(
            """
            SELECT
                e.case_id,
                e.user_id,
                CASE
                    WHEN e.user_id LIKE 'user_%' THEN 'human'
                    WHEN e.user_id LIKE 'batch_%' THEN 'batch'
                    ELSE 'other'
                END AS actor_type
            FROM events e
            WHERE e.activity IN (?, ?)
              AND e.user_id != 'NONE'
            GROUP BY e.case_id, e.user_id
            HAVING MAX(CASE WHEN e.activity = ? THEN 1 ELSE 0 END) = 1
               AND MAX(CASE WHEN e.activity = ? THEN 1 ELSE 0 END) = 1
            """,
            [act_a, act_b, act_a, act_b],
        ).df()

        human_ov = overlaps[overlaps["actor_type"] == "human"]
        batch_ov = overlaps[overlaps["actor_type"] == "batch"]

        human_cases = int(human_ov["case_id"].nunique())
        human_users = int(human_ov["user_id"].nunique())
        batch_cases = int(batch_ov["case_id"].nunique())
        batch_users = int(batch_ov["user_id"].nunique())

        summary_rows.append(
            {
                "sod_id": sod_id,
                "rule_name": label,
                "activity_a": act_a,
                "activity_b": act_b,
                "severity_weight": severity_weight,
                "human_cases": human_cases,
                "human_users": human_users,
                "batch_cases": batch_cases,
                "batch_users": batch_users,
            }
        )

        if not human_ov.empty:
            c_df = human_ov[["case_id"]].drop_duplicates().copy()
            c_df["sod_id"] = sod_id
            c_df["severity_weight"] = severity_weight
            human_case_rule_frames.append(c_df)

            u_df = (
                human_ov.groupby("user_id", as_index=False)["case_id"]
                .nunique()
                .rename(columns={"case_id": "case_count"})
            )
            u_df["sod_id"] = sod_id
            u_df["rule_name"] = label
            human_user_rule_frames.append(u_df)

    sod_summary_df = pd.DataFrame(summary_rows)

    if human_user_rule_frames:
        all_user_rules = pd.concat(human_user_rule_frames, ignore_index=True)
        top_users_df = (
            all_user_rules.sort_values(["case_count", "sod_id"], ascending=[False, True])
            .reset_index(drop=True)
        )
    else:
        top_users_df = pd.DataFrame(columns=["user_id", "case_count", "sod_id", "rule_name"])

    if human_case_rule_frames:
        all_case_rules = pd.concat(human_case_rule_frames, ignore_index=True)
        sod_cases_df = (
            all_case_rules.groupby("case_id", as_index=False)
            .agg(
                human_sod_rules=("sod_id", lambda s: ",".join(sorted(set(s)))),
                human_sod_count=("sod_id", "nunique"),
                max_sod_severity=("severity_weight", "max"),
            )
        )
    else:
        sod_cases_df = pd.DataFrame(
            columns=["case_id", "human_sod_rules", "human_sod_count", "max_sod_severity"]
        )

    return user_types_df, sod_summary_df, top_users_df, sod_cases_df


def build_q3_ranking(
    conformance_cases_path: Path, sod_cases_df: pd.DataFrame, out_dir: Path
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rank exception and human SoD access patterns for Q3 review priority."""
    conf_df = pd.read_parquet(conformance_cases_path)
    merged = conf_df.merge(sod_cases_df, on="case_id", how="left")
    merged["human_sod_rules"] = merged["human_sod_rules"].fillna("")
    merged["human_sod_count"] = merged["human_sod_count"].fillna(0).astype(int)
    merged["max_sod_severity"] = merged["max_sod_severity"].fillna(0).astype(int)
    merged["has_human_sod"] = merged["human_sod_count"] > 0

    total_worth = float(merged["final_net_worth_eur"].sum()) or 1.0

    # Pattern catalog: (pattern_id, category, description, severity_weight, mask)
    patterns: list[tuple[str, str, str, int, pd.Series]] = [
        (
            "Q3-01",
            "Combined Control + Access Overlap",
            "PO items with BOTH a conformance violation (R1-R6) AND a human SoD overlap",
            5,
            merged["has_any_violation"] & merged["has_human_sod"],
        ),
        (
            "Q3-02",
            "AP Payment Self-Clearance (SOD-4)",
            "Same human user executed Record Invoice Receipt and Clear Invoice",
            5,
            merged["human_sod_rules"].str.contains("SOD-4", regex=False),
        ),
        (
            "Q3-03",
            "Block Removal + Payment (SOD-5)",
            "Same human user executed Remove Payment Block and Clear Invoice",
            5,
            merged["human_sod_rules"].str.contains("SOD-5", regex=False),
        ),
        (
            "Q3-04",
            "Cleared Without Net GR/IR or Wrong Order (R1/R2/R3)",
            "Invoice cleared without net GR (R1), without net IR (R2), or before GR (R3)",
            5,
            merged["r1_missing_gr"] | merged["r2_cleared_no_ir"] | merged["r3_wrong_order"],
        ),
        (
            "Q3-05",
            "Buyer Self-Receipt (SOD-1)",
            "Same human user created PO Item and recorded Goods Receipt",
            4,
            merged["human_sod_rules"].str.contains("SOD-1", regex=False),
        ),
        (
            "Q3-06",
            "Post-Approval/Invoice Price or Qty Edit (R4)",
            "Change Price or Change Quantity executed after Approval, IR, or Clear",
            4,
            merged["r4_post_change"],
        ),
        (
            "Q3-07",
            "Approver Price Change (SOD-8)",
            "Same human user released PO and changed Price",
            4,
            merged["human_sod_rules"].str.contains("SOD-8", regex=False),
        ),
        (
            "Q3-08",
            "Post-Facto PO / Maverick Buying (R6)",
            "Vendor invoice received before PO item was created",
            3,
            merged["r6_post_facto_po"],
        ),
        (
            "Q3-09",
            "Requester Self-Ordering (SOD-7)",
            "Same human user created Purchase Requisition Item and Purchase Order Item",
            3,
            merged["human_sod_rules"].str.contains("SOD-7", regex=False),
        ),
    ]

    rows = []
    for pid, name, desc, sev, mask in patterns:
        sub = merged.loc[mask]
        cnt = int(len(sub))
        worth_sum = float(sub["final_net_worth_eur"].sum())
        worth_share_pct = round(100.0 * worth_sum / total_worth, 2)
        # Priority score = severity_weight * log10(cases + 1) * (1 + worth_share_pct / 100)
        import math

        priority_score = round(sev * math.log10(cnt + 1) * (1.0 + worth_share_pct / 100.0), 2) if cnt else 0.0
        rows.append(
            {
                "pattern_id": pid,
                "pattern_name": name,
                "description": desc,
                "severity_weight": sev,
                "cases_affected": cnt,
                "relative_worth_sum": round(worth_sum, 2),
                "worth_share_pct": worth_share_pct,
                "priority_score": priority_score,
            }
        )

    ranking_df = (
        pd.DataFrame(rows)
        .sort_values(["priority_score", "severity_weight", "cases_affected"], ascending=[False, False, False])
        .reset_index(drop=True)
    )
    ranking_df.insert(0, "rank", range(1, len(ranking_df) + 1))

    # Build top case-level review queue (needs review first: combined overlap + high relative worth)
    review_cases = merged[merged["has_any_violation"] | merged["has_human_sod"]].copy()
    review_cases["case_risk_score"] = (
        review_cases["r1_missing_gr"].astype(int) * 5
        + review_cases["r2_cleared_no_ir"].astype(int) * 5
        + review_cases["r3_wrong_order"].astype(int) * 5
        + review_cases["r4_post_change"].astype(int) * 4
        + review_cases["r6_post_facto_po"].astype(int) * 3
        + review_cases["max_sod_severity"]
    )
    review_queue = review_cases.sort_values(
        ["case_risk_score", "final_net_worth_eur", "case_id"],
        ascending=[False, False, True],
    )[
        [
            "case_id",
            "purchasing_document",
            "item_category",
            "spend_area",
            "vendor_id",
            "vendor_name",
            "final_net_worth_eur",
            "violation_rules",
            "human_sod_rules",
            "case_risk_score",
        ]
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    ranking_df.to_parquet(out_dir / "q3_priority_ranking.parquet", index=False)
    ranking_df.to_csv(out_dir / "q3_priority_ranking.csv", index=False)
    review_queue.to_parquet(out_dir / "access_review_queue.parquet", index=False)
    return ranking_df, review_queue


def write_access_doc(
    user_types_df: pd.DataFrame,
    sod_summary_df: pd.DataFrame,
    top_users_df: pd.DataFrame,
    ranking_df: pd.DataFrame,
    review_queue: pd.DataFrame,
    doc_path: Path,
) -> None:
    """Write docs/ACCESS_REVIEW.md with human vs batch SoD findings and Q3 ranked review list."""
    lines = [
        "# Phase 5: Access & Segregation of Duties Review (Q3)",
        "",
        "> **Scope & Governance Caveat:** This event log shows **who actually executed each step** in the recorded transactions—not the full set of ERP roles or authorizations held by those accounts. Any flagged item or user pattern is an **exception requiring review**, never proof of fraud.",
        "",
        "## 1. Human vs Batch vs Unattributed Activity",
        "",
        "| Actor Type | Events | Distinct Accounts | Distinct PO Items |",
        "|---|---:|---:|---:|",
    ]
    for r in user_types_df.itertuples(index=False):
        lines.append(
            f"| {r.user_type} | {r.event_count:,} | {r.distinct_users:,} | {r.distinct_cases:,} |"
        )

    lines.extend(
        [
            "",
            "## 2. Segregation of Duties (SoD) Matrix: Human vs Batch",
            "",
            "| ID | Sensitive Step Pair | Severity | Human Cases | Human Users | Batch Cases | Batch Users |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for r in sod_summary_df.itertuples(index=False):
        lines.append(
            f"| {r.sod_id} | {r.rule_name} (`{r.activity_a}` + `{r.activity_b}`) | "
            f"{r.severity_weight} | {r.human_cases:,} | {r.human_users:,} | "
            f"{r.batch_cases:,} | {r.batch_users:,} |"
        )

    lines.extend(
        [
            "",
            "## 3. Q3 Ranked Review Priority & Ranking Logic",
            "",
            "**Ranking Formula:** `priority_score = severity_weight * log10(cases_affected + 1) * (1 + worth_share_pct / 100)`",
            "- `severity_weight` (`3`–`5`): `5` for payment/clearing/control-overlap risks, `4` for buyer-GR/post-edit risks, `3` for upstream requisition/post-facto PO risks.",
            "- `log10(cases_affected + 1)`: captures operational scale without letting high-volume low-severity steps bury critical payment exceptions.",
            "- `(1 + worth_share_pct / 100)`: weights relative transformed spend exposure.",
            "",
            "| Rank | Pattern | Severity | Cases Affected | Relative Worth Share | Priority Score |",
            "|---:|---|---:|---:|---:|---:|",
        ]
    )
    for r in ranking_df.itertuples(index=False):
        lines.append(
            f"| {r.rank} | **{r.pattern_id}: {r.pattern_name}** — {r.description} | "
            f"{r.severity_weight} | {r.cases_affected:,} | {r.worth_share_pct:.2f}% | {r.priority_score:.2f} |"
        )

    lines.extend(
        [
            "",
            "## 4. Top Human Accounts in SoD Exceptions (Needs Access Review)",
            "",
            "| User ID | SoD Rule | Cases |",
            "|---|---|---:|",
        ]
    )
    for r in top_users_df.head(10).itertuples(index=False):
        lines.append(f"| `{r.user_id}` | {r.sod_id} ({r.rule_name}) | {r.case_count:,} |")

    lines.extend(
        [
            "",
            "## 5. Top 10 Highest-Risk PO Items for Immediate Review",
            "",
            "| Case ID | Category | Spend Area | Conformance Rules | Human SoD Rules | Risk Score | Relative Worth |",
            "|---|---|---|---|---|---:|---:|",
        ]
    )
    for r in review_queue.head(10).itertuples(index=False):
        lines.append(
            f"| `{r.case_id}` | {r.item_category} | {r.spend_area or '(Blank)'} | "
            f"`{r.violation_rules or '-'}` | `{r.human_sod_rules or '-'}` | "
            f"{r.case_risk_score} | {r.final_net_worth_eur:,.0f} |"
        )

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 5 SoD & Q3 priority analysis.")
    parser.add_argument("--db", type=Path, default=Path("data/processed/xray.duckdb"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--doc", type=Path, default=Path("docs/ACCESS_REVIEW.md"))
    args = parser.parse_args()

    con = duckdb.connect(str(args.db), read_only=True)
    try:
        user_types_df, sod_summary_df, top_users_df, sod_cases_df = compute_sod_tables(con)
    finally:
        con.close()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    user_types_df.to_parquet(args.out_dir / "user_type_summary.parquet", index=False)
    sod_summary_df.to_parquet(args.out_dir / "sod_summary.parquet", index=False)
    top_users_df.to_parquet(args.out_dir / "sod_top_users.parquet", index=False)
    sod_cases_df.to_parquet(args.out_dir / "sod_cases.parquet", index=False)

    ranking_df, review_queue = build_q3_ranking(
        args.out_dir / "conformance_cases.parquet", sod_cases_df, args.out_dir
    )
    write_access_doc(
        user_types_df, sod_summary_df, top_users_df, ranking_df, review_queue, args.doc
    )

    print("=== SOD SUMMARY (HUMAN VS BATCH) ===")
    print(sod_summary_df[["sod_id", "rule_name", "human_cases", "human_users", "batch_cases", "batch_users"]].to_string(index=False))
    print("\n=== Q3 PRIORITY RANKING ===")
    print(ranking_df[["rank", "pattern_id", "pattern_name", "cases_affected", "worth_share_pct", "priority_score"]].to_string(index=False))


if __name__ == "__main__":
    main()
