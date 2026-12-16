"""Phase 6 integration test: sample XES -> ingest -> analytics -> precomputed tables."""

from __future__ import annotations

from pathlib import Path

import duckdb

from src.access import build_q3_ranking, compute_sod_tables
from src.bottlenecks import compute_rework_summary, compute_step_durations, summarize_waits
from src.conformance import (
    build_cat_spend_summary,
    build_category_summary,
    compute_process_maps,
    evaluate_conformance,
)
from src.ingest import build_duckdb, reconcile, stream_xes_to_parquet
from src.quality import export_scorecard, run_quality_checks


SAMPLE_XES = """<?xml version="1.0" encoding="UTF-8"?>
<log xes.version="1849.2016" xes.features="">
  <trace>
    <string key="concept:name" value="PO1_00001"/>
    <string key="Purchasing Document" value="PO1"/>
    <string key="Item" value="00001"/>
    <string key="Item Type" value="Standard"/>
    <string key="Item Category" value="3-way match, invoice before GR"/>
    <string key="Document Type" value="EC Purchase order"/>
    <string key="Purch. Doc. Category name" value="Purchase order"/>
    <string key="Company" value="companyID_0000"/>
    <string key="Vendor" value="vendorID_0001"/>
    <string key="Name" value="vendor_0001"/>
    <string key="Source" value="sourceSystemID_0000"/>
    <string key="Spend classification text" value="NPR"/>
    <string key="Spend area text" value="Packaging"/>
    <string key="Sub spend area text" value="Cartons"/>
    <boolean key="GR-Based Inv. Verif." value="false"/>
    <boolean key="Goods Receipt" value="true"/>
    <event>
      <string key="concept:name" value="Create Purchase Order Item"/>
      <string key="User" value="user_001"/>
      <string key="org:resource" value="user_001"/>
      <float key="Cumulative net worth (EUR)" value="500.0"/>
      <date key="time:timestamp" value="2018-03-01T10:00:00.000Z"/>
    </event>
    <event>
      <string key="concept:name" value="Record Goods Receipt"/>
      <string key="User" value="user_002"/>
      <string key="org:resource" value="user_002"/>
      <float key="Cumulative net worth (EUR)" value="500.0"/>
      <date key="time:timestamp" value="2018-03-05T10:00:00.000Z"/>
    </event>
    <event>
      <string key="concept:name" value="Record Invoice Receipt"/>
      <string key="User" value="user_003"/>
      <string key="org:resource" value="user_003"/>
      <float key="Cumulative net worth (EUR)" value="500.0"/>
      <date key="time:timestamp" value="2018-03-10T10:00:00.000Z"/>
    </event>
    <event>
      <string key="concept:name" value="Clear Invoice"/>
      <string key="User" value="user_004"/>
      <string key="org:resource" value="user_004"/>
      <float key="Cumulative net worth (EUR)" value="500.0"/>
      <date key="time:timestamp" value="2018-03-20T10:00:00.000Z"/>
    </event>
  </trace>
  <trace>
    <string key="concept:name" value="PO2_00001"/>
    <string key="Purchasing Document" value="PO2"/>
    <string key="Item" value="00001"/>
    <string key="Item Type" value="Standard"/>
    <string key="Item Category" value="3-way match, invoice before GR"/>
    <string key="Document Type" value="EC Purchase order"/>
    <string key="Purch. Doc. Category name" value="Purchase order"/>
    <string key="Company" value="companyID_0000"/>
    <string key="Vendor" value="vendorID_0002"/>
    <string key="Name" value="vendor_0002"/>
    <string key="Source" value="sourceSystemID_0000"/>
    <string key="Spend classification text" value="NPR"/>
    <string key="Spend area text" value="Marketing"/>
    <string key="Sub spend area text" value="Print"/>
    <boolean key="GR-Based Inv. Verif." value="false"/>
    <boolean key="Goods Receipt" value="true"/>
    <event>
      <string key="concept:name" value="Create Purchase Order Item"/>
      <string key="User" value="user_010"/>
      <string key="org:resource" value="user_010"/>
      <float key="Cumulative net worth (EUR)" value="1000.0"/>
      <date key="time:timestamp" value="2018-04-01T10:00:00.000Z"/>
    </event>
    <event>
      <string key="concept:name" value="Record Invoice Receipt"/>
      <string key="User" value="user_015"/>
      <string key="org:resource" value="user_015"/>
      <float key="Cumulative net worth (EUR)" value="1000.0"/>
      <date key="time:timestamp" value="2018-04-05T10:00:00.000Z"/>
    </event>
    <event>
      <string key="concept:name" value="Clear Invoice"/>
      <string key="User" value="user_015"/>
      <string key="org:resource" value="user_015"/>
      <float key="Cumulative net worth (EUR)" value="1000.0"/>
      <date key="time:timestamp" value="2018-04-12T10:00:00.000Z"/>
    </event>
  </trace>
</log>
"""


def test_end_to_end_sample_xes_pipeline(tmp_path: Path) -> None:
    xes_file = tmp_path / "sample.xes"
    xes_file.write_text(SAMPLE_XES, encoding="utf-8")
    out_dir = tmp_path / "processed"
    db_path = out_dir / "xray.duckdb"

    stats = stream_xes_to_parquet(xes_file, out_dir)
    build_duckdb(out_dir, db_path)
    rec = reconcile(db_path, stats)
    assert rec["source_cases"] == rec["target_cases"] == 2
    assert rec["source_events"] == rec["target_events"] == 7
    assert rec["source_final_worth"] == rec["target_final_worth"] == 1500.0

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        dq_res = run_quality_checks(con)
        dq_df = export_scorecard(dq_res, out_dir, tmp_path / "dq.md")
        assert int(dq_df.loc[dq_df["rule_id"] == "DQ-01", "records_failed"].iloc[0]) == 0

        conf_cases = evaluate_conformance(con)
        conf_cases.to_parquet(out_dir / "conformance_cases.parquet", index=False)
        cat_sum = build_category_summary(conf_cases)
        cat_spend = build_cat_spend_summary(conf_cases)
        variants_df, dfg_df = compute_process_maps(con)
        assert int(cat_sum["total_cases"].sum()) == 2
        assert int(cat_sum["conformant"].sum()) == 1
        assert int(cat_sum["violation_all"].sum()) == 1
        assert int(cat_spend["violation_all"].sum()) == 1
        assert not variants_df.empty and not dfg_df.empty

        durations_df = compute_step_durations(con)
        waits_step = summarize_waits(durations_df, ["step_name"], min_cases=1)
        rework_df, _ = compute_rework_summary(con)
        assert float(waits_step.loc[waits_step["step_name"] == "IR -> Clear", "p50_days"].iloc[0]) == 8.5
        assert rework_df.empty

        _, sod_summary, _, sod_cases = compute_sod_tables(con)
        sod4 = sod_summary.set_index("sod_id").loc["SOD-4"]
        assert sod4["human_cases"] == 1
        assert list(sod_cases["case_id"]) == ["PO2_00001"]

        ranking_df, review_queue = build_q3_ranking(
            out_dir / "conformance_cases.parquet", sod_cases, out_dir
        )
        assert int(ranking_df.loc[ranking_df["pattern_id"] == "Q3-01", "cases_affected"].iloc[0]) == 1
        assert list(review_queue["case_id"]) == ["PO2_00001"]
    finally:
        con.close()
