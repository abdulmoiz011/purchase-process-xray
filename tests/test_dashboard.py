"""Phase 6/7 dashboard smoke and source-reconciliation tests."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest


def test_streamlit_dashboard_renders_all_tabs_and_reconciles() -> None:
    app_path = Path("app/streamlit_app.py")
    at = AppTest.from_file(str(app_path)).run(timeout=30)
    assert not at.exception

    # Verify KPI metrics reconcile with precomputed summary tables
    precomputed = Path("app/precomputed")
    cs = pd.read_parquet(precomputed / "conformance_summary.parquet")
    expected_total = int(cs["total_cases"].sum())
    expected_viol = int(cs["violation_all"].sum())
    expected_core = int(cs["violation_core_r1_r5"].sum())

    metric_values = [m.value for m in at.metric]
    assert f"{expected_total:,}" in metric_values
    assert f"{expected_viol:,}" in metric_values
    assert f"{expected_core:,}" in metric_values

    # Cross-check app/precomputed totals match data/processed source totals when present
    processed = Path("data/processed")
    if (processed / "conformance_summary.parquet").exists():
        src_cs = pd.read_parquet(processed / "conformance_summary.parquet")
        assert int(src_cs["total_cases"].sum()) == expected_total
        assert int(src_cs["violation_all"].sum()) == expected_viol
        assert int(src_cs["violation_core_r1_r5"].sum()) == expected_core
