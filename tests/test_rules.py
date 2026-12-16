"""Phase 6 unit tests: tiny hand-made pass/fail cases for every rule."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import duckdb
import pandas as pd

from src.access import compute_sod_tables
from src.bottlenecks import summarize_waits
from src.conformance import build_cat_spend_summary, evaluate_conformance
from src.quality import run_quality_checks


def _make_db(cases_rows: list[tuple], events_rows: list[tuple]) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    con.execute(
        """
        CREATE TABLE cases (
            case_id VARCHAR,
            purchasing_document VARCHAR,
            item VARCHAR,
            item_type VARCHAR,
            item_category VARCHAR,
            document_type VARCHAR,
            purch_doc_category_name VARCHAR,
            company VARCHAR,
            vendor_id VARCHAR,
            vendor_name VARCHAR,
            source_system VARCHAR,
            spend_classification VARCHAR,
            spend_area VARCHAR,
            sub_spend_area VARCHAR,
            gr_based_inv_verif BOOLEAN,
            goods_receipt_flag BOOLEAN,
            event_count BIGINT,
            first_event_ts TIMESTAMPTZ,
            last_event_ts TIMESTAMPTZ,
            final_net_worth_eur DOUBLE
        )
        """
    )
    con.execute(
        """
        CREATE TABLE events (
            case_id VARCHAR,
            event_index BIGINT,
            activity VARCHAR,
            timestamp TIMESTAMPTZ,
            user_id VARCHAR,
            org_resource VARCHAR,
            cumulative_net_worth_eur DOUBLE
        )
        """
    )
    if cases_rows:
        con.executemany(
            "INSERT INTO cases VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            cases_rows,
        )
    if events_rows:
        con.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)", events_rows)
    return con


def _case_row(
    case_id: str,
    category: str,
    *,
    vendor_id: str = "vendorID_1",
    vendor_name: str = "vendor_1",
    spend_area: str = "Packaging",
    first_ts: datetime = datetime(2018, 5, 1, 9, 0, tzinfo=timezone.utc),
    last_ts: datetime = datetime(2018, 5, 10, 9, 0, tzinfo=timezone.utc),
    worth: float = 100.0,
    event_count: int = 3,
) -> tuple:
    return (
        case_id,
        case_id.split("_")[0],
        "00001",
        "Standard",
        category,
        "EC Purchase order",
        "Purchase order",
        "companyID_0000",
        vendor_id,
        vendor_name,
        "sourceSystemID_0000",
        "NPR",
        spend_area,
        "Boxes",
        category == "3-way match, invoice after GR",
        category != "2-way match",
        event_count,
        first_ts,
        last_ts,
        worth,
    )


def _ev(
    case_id: str,
    idx: int,
    activity: str,
    day: int = 1,
    user: str = "user_001",
    worth: float = 100.0,
    year: int = 2018,
    month: int = 5,
) -> tuple:
    ts = datetime(year, month, day, 10, idx, tzinfo=timezone.utc)
    return (case_id, idx, activity, ts, user, user, worth)


def test_r1_missing_gr_pass_and_fail() -> None:
    cases = [
        _case_row("C1_PASS", "3-way match, invoice before GR"),
        _case_row("C1_FAIL", "3-way match, invoice before GR"),
        _case_row("C1_AFTER_FAIL", "3-way match, invoice after GR"),
    ]
    events = [
        _ev("C1_PASS", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C1_PASS", 1, "Record Goods Receipt", 2, "user_2"),
        _ev("C1_PASS", 2, "Record Invoice Receipt", 3, "user_3"),
        _ev("C1_PASS", 3, "Clear Invoice", 4, "user_4"),
        # Cleared with 1 GR and 1 Cancel GR -> net GR = 0
        _ev("C1_FAIL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C1_FAIL", 1, "Record Goods Receipt", 2, "user_2"),
        _ev("C1_FAIL", 2, "Cancel Goods Receipt", 3, "user_2"),
        _ev("C1_FAIL", 3, "Record Invoice Receipt", 4, "user_3"),
        _ev("C1_FAIL", 4, "Clear Invoice", 5, "user_4"),
        # Invoice after GR with IR > 0 and no GR
        _ev("C1_AFTER_FAIL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C1_AFTER_FAIL", 1, "Record Invoice Receipt", 2, "user_3"),
    ]
    con = _make_db(cases, events)
    df = evaluate_conformance(con).set_index("case_id")
    assert bool(df.loc["C1_PASS", "r1_missing_gr"]) is False
    assert bool(df.loc["C1_FAIL", "r1_missing_gr"]) is True
    assert bool(df.loc["C1_AFTER_FAIL", "r1_missing_gr"]) is True


def test_r2_cleared_no_ir_pass_and_fail() -> None:
    cases = [
        _case_row("C2_PASS", "2-way match"),
        _case_row("C2_FAIL_CANCEL", "2-way match"),
        _case_row("C2_FAIL_ORDER", "2-way match"),
    ]
    events = [
        _ev("C2_PASS", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C2_PASS", 1, "Record Invoice Receipt", 2, "user_2"),
        _ev("C2_PASS", 2, "Clear Invoice", 3, "user_3"),
        # Cleared, then invoice receipt cancelled -> net IR = 0
        _ev("C2_FAIL_CANCEL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C2_FAIL_CANCEL", 1, "Record Invoice Receipt", 2, "user_2"),
        _ev("C2_FAIL_CANCEL", 2, "Clear Invoice", 3, "user_3"),
        _ev("C2_FAIL_CANCEL", 3, "Cancel Invoice Receipt", 4, "user_2"),
        # Clear before Record IR
        _ev("C2_FAIL_ORDER", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C2_FAIL_ORDER", 1, "Clear Invoice", 2, "user_3"),
        _ev("C2_FAIL_ORDER", 2, "Record Invoice Receipt", 3, "user_2"),
    ]
    con = _make_db(cases, events)
    df = evaluate_conformance(con).set_index("case_id")
    assert bool(df.loc["C2_PASS", "r2_cleared_no_ir"]) is False
    assert bool(df.loc["C2_FAIL_CANCEL", "r2_cleared_no_ir"]) is True
    assert bool(df.loc["C2_FAIL_ORDER", "r2_cleared_no_ir"]) is True


def test_r3_wrong_order_by_category() -> None:
    cases = [
        _case_row("C3_BEFORE_OK", "3-way match, invoice before GR"),
        _case_row("C3_BEFORE_FAIL", "3-way match, invoice before GR"),
        _case_row("C3_AFTER_OK", "3-way match, invoice after GR"),
        _case_row("C3_AFTER_FAIL", "3-way match, invoice after GR"),
    ]
    events = [
        # Invoice before GR: IR before GR is allowed if Clear waits until after GR
        _ev("C3_BEFORE_OK", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C3_BEFORE_OK", 1, "Record Invoice Receipt", 2, "user_2"),
        _ev("C3_BEFORE_OK", 2, "Record Goods Receipt", 3, "user_3"),
        _ev("C3_BEFORE_OK", 3, "Clear Invoice", 4, "user_4"),
        # Invoice before GR: Clear before GR fails
        _ev("C3_BEFORE_FAIL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C3_BEFORE_FAIL", 1, "Record Invoice Receipt", 2, "user_2"),
        _ev("C3_BEFORE_FAIL", 2, "Clear Invoice", 3, "user_4"),
        _ev("C3_BEFORE_FAIL", 3, "Record Goods Receipt", 4, "user_3"),
        # Invoice after GR: Vendor sends invoice before GR, but ERP posts IR after GR -> PASS
        _ev("C3_AFTER_OK", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C3_AFTER_OK", 1, "Vendor creates invoice", 2, "NONE"),
        _ev("C3_AFTER_OK", 2, "Record Goods Receipt", 3, "user_3"),
        _ev("C3_AFTER_OK", 3, "Record Invoice Receipt", 4, "user_2"),
        _ev("C3_AFTER_OK", 4, "Clear Invoice", 5, "user_4"),
        # Invoice after GR: ERP posts IR before GR -> FAIL
        _ev("C3_AFTER_FAIL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C3_AFTER_FAIL", 1, "Record Invoice Receipt", 2, "user_2"),
        _ev("C3_AFTER_FAIL", 2, "Record Goods Receipt", 3, "user_3"),
        _ev("C3_AFTER_FAIL", 3, "Clear Invoice", 4, "user_4"),
    ]
    con = _make_db(cases, events)
    df = evaluate_conformance(con).set_index("case_id")
    assert bool(df.loc["C3_BEFORE_OK", "r3_wrong_order"]) is False
    assert bool(df.loc["C3_BEFORE_FAIL", "r3_wrong_order"]) is True
    assert bool(df.loc["C3_AFTER_OK", "r3_wrong_order"]) is False
    assert bool(df.loc["C3_AFTER_FAIL", "r3_wrong_order"]) is True


def test_r4_post_change_pass_and_fail() -> None:
    cases = [
        _case_row("C4_PASS", "Consignment"),
        _case_row("C4_FAIL", "3-way match, invoice before GR"),
    ]
    events = [
        # Change Quantity BEFORE GR/Approval/IR -> PASS
        _ev("C4_PASS", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C4_PASS", 1, "Change Quantity", 2, "user_1"),
        _ev("C4_PASS", 2, "Record Goods Receipt", 3, "user_2"),
        # Change Price AFTER Record Invoice Receipt -> FAIL
        _ev("C4_FAIL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C4_FAIL", 1, "Record Goods Receipt", 2, "user_2"),
        _ev("C4_FAIL", 2, "Record Invoice Receipt", 3, "user_3"),
        _ev("C4_FAIL", 3, "Change Price", 4, "user_1"),
        _ev("C4_FAIL", 4, "Clear Invoice", 5, "user_4"),
    ]
    con = _make_db(cases, events)
    df = evaluate_conformance(con).set_index("case_id")
    assert bool(df.loc["C4_PASS", "r4_post_change"]) is False
    assert bool(df.loc["C4_FAIL", "r4_post_change"]) is True


def test_r5_forbidden_step_and_r6_post_facto_and_lifecycle() -> None:
    cases = [
        _case_row("C5_CON_PASS", "Consignment"),
        _case_row("C5_CON_FAIL", "Consignment"),
        _case_row("C5_2WAY_FAIL", "2-way match"),
        _case_row("C6_FAIL", "2-way match"),
        _case_row(
            "OPEN_REC",
            "3-way match, invoice before GR",
            last_ts=datetime(2018, 12, 15, 9, 0, tzinfo=timezone.utc),
        ),
        _case_row("DEL_CLEAN", "Consignment"),
    ]
    events = [
        _ev("C5_CON_PASS", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C5_CON_PASS", 1, "Record Goods Receipt", 2, "user_2"),
        _ev("C5_CON_FAIL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C5_CON_FAIL", 1, "Record Invoice Receipt", 2, "user_3"),
        _ev("C5_2WAY_FAIL", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("C5_2WAY_FAIL", 1, "Record Goods Receipt", 2, "user_2"),
        _ev("C6_FAIL", 0, "Vendor creates invoice", 1, "NONE"),
        _ev("C6_FAIL", 1, "Create Purchase Order Item", 2, "user_1"),
        _ev("OPEN_REC", 0, "Create Purchase Order Item", 15, "user_1", month=12),
        _ev("DEL_CLEAN", 0, "Create Purchase Order Item", 1, "user_1"),
        _ev("DEL_CLEAN", 1, "Delete Purchase Order Item", 2, "user_1"),
    ]
    con = _make_db(cases, events)
    df = evaluate_conformance(con).set_index("case_id")
    assert bool(df.loc["C5_CON_PASS", "r5_forbidden_step"]) is False
    assert df.loc["C5_CON_PASS", "conformance_bucket"] == "conformant"
    assert bool(df.loc["C5_CON_FAIL", "r5_forbidden_step"]) is True
    assert bool(df.loc["C5_2WAY_FAIL", "r5_forbidden_step"]) is True
    assert bool(df.loc["C6_FAIL", "r6_post_facto_po"]) is True
    assert df.loc["OPEN_REC", "conformance_bucket"] == "open_recent"
    assert df.loc["DEL_CLEAN", "conformance_bucket"] == "deleted_clean"

    cat_spend = build_cat_spend_summary(df.reset_index())
    assert int(cat_spend["total_cases"].sum()) == len(cases)


def test_quality_rules_detect_known_failures() -> None:
    cases = [
        _case_row("Q1", "3-way match, invoice before GR", vendor_id="V1", vendor_name="DupCo", spend_area="", worth=0.0),
        _case_row("Q2", "Consignment", vendor_id="V2", vendor_name="DupCo", spend_area="IT", worth=0.0),
    ]
    events = [
        _ev("Q1", 0, "Vendor creates invoice", 1, "NONE", worth=0.0, year=1999),
        _ev("Q1", 1, "Record Goods Receipt", 2, "user_1", worth=0.0, year=2018),
        _ev("Q1", 2, "Record Goods Receipt", 2, "user_1", worth=0.0, year=2018),  # duplicate
        _ev("Q2", 0, "Create Purchase Order Item", 1, "user_2", worth=0.0, year=2018),
    ]
    # Make Q1 idx 1 & 2 share identical timestamp for duplicate check
    events[2] = ("Q1", 2, "Record Goods Receipt", events[1][3], "user_1", "user_1", 0.0)
    con = _make_db(cases, events)
    res = {r.rule_id: r for r in run_quality_checks(con)}
    assert res["DQ-02"].records_failed == 1  # blank spend_area
    assert res["DQ-03"].records_failed == 1  # NONE user
    assert res["DQ-04"].records_failed == 1  # 1999 out-of-period
    assert res["DQ-05"].records_failed == 1  # 1 excess duplicate event
    assert res["DQ-07"].records_failed == 1  # DupCo -> V1, V2
    assert res["DQ-09"].records_failed == 2  # both worth=0
    assert res["DQ-10"].records_failed == 1  # only Q1 is non-Consignment worth=0


def test_bottlenecks_min_group_and_percentiles() -> None:
    rows = []
    # Group A: 30 cases (1..30 days) -> kept
    for i in range(1, 31):
        rows.append({"step_name": "IR -> Clear", "spend_area": "BigGroup", "wait_days": float(i)})
    # Group B: 29 cases -> excluded (< 30)
    for i in range(1, 30):
        rows.append({"step_name": "IR -> Clear", "spend_area": "TinyGroup", "wait_days": 100.0})
    df = pd.DataFrame(rows)
    out = summarize_waits(df, ["step_name", "spend_area"], min_cases=30)
    assert list(out["spend_area"]) == ["BigGroup"]
    assert out.iloc[0]["case_count"] == 30
    assert out.iloc[0]["p50_days"] == 15.5


def test_access_human_vs_batch_sod() -> None:
    cases = [
        _case_row("S_HUMAN", "3-way match, invoice before GR"),
        _case_row("S_BATCH", "3-way match, invoice before GR"),
    ]
    events = [
        _ev("S_HUMAN", 0, "Create Purchase Order Item", 1, "user_001"),
        _ev("S_HUMAN", 1, "Record Goods Receipt", 2, "user_001"),
        _ev("S_BATCH", 0, "Create Purchase Order Item", 1, "batch_01"),
        _ev("S_BATCH", 1, "Record Goods Receipt", 2, "batch_01"),
    ]
    con = _make_db(cases, events)
    _, sod_summary, _, sod_cases = compute_sod_tables(con)
    sod1 = sod_summary.set_index("sod_id").loc["SOD-1"]
    assert sod1["human_cases"] == 1
    assert sod1["batch_cases"] == 1
    assert list(sod_cases["case_id"]) == ["S_HUMAN"]
