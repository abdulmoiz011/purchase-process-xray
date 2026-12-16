# Defect Log

| ID | Phase | Description | Severity | Status | Fix |
|---|---|---|---|---|---|
| DEF-001 | Phase 7 (Deploy) | Streamlit Community Cloud defaulted to Python 3.14 and stalled trying to compile pinned `pandas==2.2.3` from source. | High | Fixed | Changed `app/requirements.txt` to minimum `>=` bounds so prebuilt wheels install directly (and recommend Python 3.13 in Streamlit Cloud Advanced Settings). |
