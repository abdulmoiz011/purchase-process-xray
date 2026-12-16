"""Phase 7: Purchase Process X-Ray 5-tab Streamlit dashboard.

Reads lightweight precomputed Parquet tables from app/precomputed/ so it can
deploy on a free host without uploading raw BPI Challenge 2019 data.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent / "precomputed"


@st.cache_data
def load_tables() -> dict[str, pd.DataFrame]:
    """Load all precomputed dashboard tables from app/precomputed/."""
    names = [
        "conformance_summary",
        "conformance_by_cat_spend",
        "process_variants",
        "process_dfg",
        "bottlenecks_by_step",
        "bottlenecks_by_category",
        "bottlenecks_by_spend_area",
        "bottlenecks_by_vendor",
        "rework_summary",
        "quality_scorecard",
        "user_type_summary",
        "sod_summary",
        "sod_top_users",
        "q3_priority_ranking",
        "access_review_queue",
    ]
    return {name: pd.read_parquet(DATA_DIR / f"{name}.parquet") for name in names}


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame to XLSX bytes for download."""
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Exceptions")
    return buf.getvalue()


def main() -> None:
    st.set_page_config(page_title="Purchase Process X-Ray", layout="wide")
    tables = load_tables()

    st.title("Purchase Process X-Ray")
    st.caption(
        "BPI Challenge 2019 (DOI: 10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) | "
        "Monetary values are transformed/anonymised (relative comparison only)."
    )

    cat_spend = tables["conformance_by_cat_spend"].copy()
    categories = ["All"] + sorted(cat_spend["item_category"].unique().tolist())
    spend_areas = ["All"] + sorted(cat_spend["spend_area"].unique().tolist())

    with st.sidebar:
        st.header("Filters")
        selected_cat = st.selectbox("Item Category", categories, index=0)
        selected_spend = st.selectbox("Spend Area", spend_areas, index=0)
        st.markdown("---")
        st.info(
            "Governance note: Flagged items and access patterns are exceptions "
            "for review, not proof of fraud. Logs show executed actions, not full ERP permissions."
        )

    # Apply sidebar filters to category x spend summary and review queue
    cs_filt = cat_spend.copy()
    queue_filt = tables["access_review_queue"].copy()
    queue_filt["spend_area"] = (
        queue_filt["spend_area"].fillna("").astype(str).str.strip().replace("", "(Blank)")
    )
    if selected_cat != "All":
        cs_filt = cs_filt[cs_filt["item_category"] == selected_cat]
        queue_filt = queue_filt[queue_filt["item_category"] == selected_cat]
    if selected_spend != "All":
        cs_filt = cs_filt[cs_filt["spend_area"] == selected_spend]
        queue_filt = queue_filt[queue_filt["spend_area"] == selected_spend]

    tot_cases = int(cs_filt["total_cases"].sum())
    tot_viol = int(cs_filt["violation_all"].sum())
    tot_core = int(cs_filt["violation_core"].sum())
    tot_conf = int(cs_filt["conformant"].sum())
    tot_open = int(cs_filt["open_recent"].sum() + cs_filt["stale_incomplete"].sum())
    tot_del = int(cs_filt["deleted_clean"].sum())
    off_path_pct = (100.0 * tot_viol / tot_cases) if tot_cases else 0.0
    core_pct = (100.0 * tot_core / tot_cases) if tot_cases else 0.0

    tab_overview, tab_process, tab_bottlenecks, tab_dq, tab_access = st.tabs(
        ["Overview", "Process", "Bottlenecks", "Data Quality", "Access Review"]
    )

    # --- TAB 1: OVERVIEW ---
    with tab_overview:
        st.subheader("Executive Summary: Where Purchasing Goes Off-Path & What to Fix First")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("PO Items (Filtered)", f"{tot_cases:,}")
        c2.metric("Off-Path (R1-R6)", f"{tot_viol:,}", f"{off_path_pct:.2f}% of items", delta_color="inverse")
        c3.metric("Core Violations (R1-R5)", f"{tot_core:,}", f"{core_pct:.2f}% of items", delta_color="inverse")
        c4.metric("Conformant Completed", f"{tot_conf:,}")
        c5.metric("Open / Deleted Clean", f"{tot_open:,} / {tot_del:,}")

        by_cat_disp = (
            cs_filt.groupby("item_category", as_index=False)[
                ["conformant", "violation_all", "open_recent", "stale_incomplete", "deleted_clean"]
            ]
            .sum()
            .melt(id_vars="item_category", var_name="Status", value_name="Cases")
        )
        fig_ov = px.bar(
            by_cat_disp,
            x="item_category",
            y="Cases",
            color="Status",
            title="PO Item Lifecycle & Conformance Breakdown by Category",
            barmode="stack",
        )
        st.plotly_chart(fig_ov, use_container_width=True)
        st.caption(
            "**Action:** Focus process enforcement on `3-way match, invoice before GR` (highest violation count) "
            "and require upfront PO creation for `2-way match` (`57.95%` post-facto PO rate)."
        )

        rule_totals = pd.DataFrame(
            {
                "Rule": [
                    "R1: Cleared/Invoiced No GR",
                    "R2: Cleared No Net IR",
                    "R3: Cleared Before GR",
                    "R4: Post-Approval/IR Edit",
                    "R5: Forbidden Step",
                    "R6: Post-Facto PO",
                ],
                "Cases": [
                    int(cs_filt["r1_missing_gr"].sum()),
                    int(cs_filt["r2_cleared_no_ir"].sum()),
                    int(cs_filt["r3_wrong_order"].sum()),
                    int(cs_filt["r4_post_change"].sum()),
                    int(cs_filt["r5_forbidden_step"].sum()),
                    int(cs_filt["r6_post_facto_po"].sum()),
                ],
            }
        )
        fig_rules = px.bar(
            rule_totals,
            x="Rule",
            y="Cases",
            title="Violations by Conformance Rule (Filtered Slice)",
            text="Cases",
        )
        st.plotly_chart(fig_rules, use_container_width=True)
        st.caption(
            "**Action:** Lock price/quantity edits after invoice receipt (`R4`) and block invoices without an approved PO (`R6`) "
            "to eliminate the top two conformance drivers."
        )

    # --- TAB 2: PROCESS ---
    with tab_process:
        st.subheader("Q1: Process Variants & Directly-Follows Transitions")
        proc_cat = (
            selected_cat
            if selected_cat != "All"
            else "3-way match, invoice before GR"
        )
        st.write(f"Showing process map details for **`{proc_cat}`** (filter Item Category in sidebar to switch).")

        variants_sub = tables["process_variants"]
        variants_sub = variants_sub[variants_sub["item_category"] == proc_cat]
        dfg_sub = tables["process_dfg"]
        dfg_sub = dfg_sub[dfg_sub["item_category"] == proc_cat].head(10).copy()
        dfg_sub["transition"] = dfg_sub["source_activity"] + " -> " + dfg_sub["target_activity"]

        fig_dfg = px.bar(
            dfg_sub.sort_values("transition_count", ascending=True),
            x="transition_count",
            y="transition",
            orientation="h",
            title=f"Top 10 Process Transitions: {proc_cat}",
        )
        st.plotly_chart(fig_dfg, use_container_width=True)
        st.caption(
            "**Action:** Standardize approval and block-removal handoffs along the dominant transitions so items "
            "move straight from goods receipt to clearing without detours."
        )

        st.markdown("**Top Process Variants**")
        st.dataframe(variants_sub, use_container_width=True, hide_index=True)

    # --- TAB 3: BOTTLENECKS ---
    with tab_bottlenecks:
        st.subheader("Q2: Waiting Time Bottlenecks (p50 & p90 Days, Groups n >= 30)")
        col_a, col_b = st.columns(2)
        with col_a:
            steps_df = tables["bottlenecks_by_step"]
            fig_steps = px.bar(
                steps_df.melt(
                    id_vars="step_name",
                    value_vars=["p50_days", "p90_days"],
                    var_name="Metric",
                    value_name="Days",
                ),
                x="step_name",
                y="Days",
                color="Metric",
                barmode="group",
                title="Overall Milestone Waiting Times (p50 vs p90 Days)",
            )
            st.plotly_chart(fig_steps, use_container_width=True)
            st.caption(
                "**Action:** Target `IR -> Clear` (p50 42.05 d) and `Remove Block -> Clear` (p50 28.90 d) first, "
                "verifying whether payment terms or dispute blocks drive the 97-day p90 tail."
            )

        with col_b:
            spend_b = tables["bottlenecks_by_spend_area"]
            spend_ir = spend_b[spend_b["step_name"] == "IR -> Clear"].head(10)
            if selected_spend != "All":
                spend_ir = spend_b[spend_b["spend_area"] == selected_spend]
            fig_spend = px.bar(
                spend_ir.sort_values("p50_days", ascending=True),
                x="p50_days",
                y="spend_area" if selected_spend == "All" else "step_name",
                orientation="h",
                hover_data=["case_count", "p90_days"],
                title=(
                    "Top 10 Slowest Spend Areas on IR -> Clear (n >= 30)"
                    if selected_spend == "All"
                    else f"Step Waits for Spend Area: {selected_spend} (n >= 30)"
                ),
            )
            st.plotly_chart(fig_spend, use_container_width=True)
            st.caption(
                "**Action:** Audit `Packaging` (76,608 cases, p50 69.03 d) and chemical spend areas with AP & Sourcing "
                "to separate intentional Net-60/90 terms from disputed invoices."
            )

        vendor_b = tables["bottlenecks_by_vendor"]
        vendor_ir = vendor_b[vendor_b["step_name"] == "IR -> Clear"].head(10)
        fig_vend = px.bar(
            vendor_ir.sort_values("p50_days", ascending=True),
            x="p50_days",
            y="vendor_id",
            orientation="h",
            hover_data=["vendor_name", "case_count", "p90_days"],
            title="Top 10 Slowest Vendors on IR -> Clear (n >= 30)",
        )
        st.plotly_chart(fig_vend, use_container_width=True)
        st.caption(
            "**Action:** Review payment blocks and contract terms with high-volume slow vendors (`vendorID_0136`, `vendorID_0120`) "
            "before onboarding automation."
        )

        rework_df = tables["rework_summary"].head(10)
        fig_rew = px.bar(
            rework_df.sort_values("case_count", ascending=True),
            x="case_count",
            y="activity",
            color="rework_type",
            orientation="h",
            title="Top 10 Rework & Block Activities (Cases Affected)",
        )
        st.plotly_chart(fig_rew, use_container_width=True)
        st.caption(
            "**Action:** Reduce payment blocks (55,839 cases) and post-PO quantity/price edits (17,590 / 11,224 cases) "
            "through stricter catalog pricing and upfront order validation."
        )

    # --- TAB 4: DATA QUALITY ---
    with tab_dq:
        st.subheader("Data Quality & Master Data Scorecard")
        dq_df = tables["quality_scorecard"]
        fig_dq = px.bar(
            dq_df[dq_df["records_failed"] > 0].sort_values("percentage", ascending=True),
            x="percentage",
            y="rule_id",
            color="severity",
            orientation="h",
            hover_data=["rule", "records_failed", "suggested_owner"],
            title="Data Quality Rules Failure Rate (%)",
        )
        st.plotly_chart(fig_dq, use_container_width=True)
        st.caption(
            "**Action:** Assign Vendor Master Data Steward to merge the 50 multi-ID vendor names (`DQ-07`, 22,002 cases) "
            "and enforce ERP posting-date bounds to prevent `1948`/`2020` typos (`DQ-04`)."
        )
        st.dataframe(dq_df, use_container_width=True, hide_index=True)

    # --- TAB 5: ACCESS REVIEW ---
    with tab_access:
        st.subheader("Q3: Segregation of Duties (SoD) & Priority Exception Queue")
        st.info(
            "Reminder: Event logs show who executed each step, not all ERP roles/permissions they hold. "
            "Batch accounts (`batch_*`) are separated from human users (`user_*`)."
        )

        q3_df = tables["q3_priority_ranking"]
        fig_q3 = px.bar(
            q3_df.sort_values("priority_score", ascending=True),
            x="priority_score",
            y="pattern_name",
            orientation="h",
            hover_data=["cases_affected", "worth_share_pct", "severity_weight"],
            title="Q3 Ranked Review Priorities (Severity x Scale x Relative Worth)",
        )
        st.plotly_chart(fig_q3, use_container_width=True)
        st.caption(
            "**Action:** Start access and control remediation with `SOD-4` (15 AP users both recording and clearing invoices) "
            "and the 956 items combining conformance + human SoD overlaps."
        )

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            st.markdown("**Human vs Batch SoD Matrix**")
            st.dataframe(tables["sod_summary"], use_container_width=True, hide_index=True)
        with col_s2:
            st.markdown("**Top Human Users in SoD Exceptions**")
            st.dataframe(tables["sod_top_users"].head(15), use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown(f"**Filtered Exception & Access Review Queue (`{len(queue_filt):,}` items)**")
        export_cap = queue_filt.head(5000)
        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                "Download Exceptions (CSV)",
                data=export_cap.to_csv(index=False).encode("utf-8"),
                file_name="purchase_xray_exceptions.csv",
                mime="text/csv",
            )
        with dl2:
            st.download_button(
                "Download Exceptions (Excel .xlsx)",
                data=to_excel_bytes(export_cap),
                file_name="purchase_xray_exceptions.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        st.dataframe(queue_filt.head(200), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
