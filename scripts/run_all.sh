#!/usr/bin/env bash
# Rebuild the whole project from scratch: data -> cleaning -> warehouse -> analysis -> reports.
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
PY="${PYTHON:-$ROOT/.venv/bin/python}"
[ -x "$PY" ] || PY="$(command -v python3)"

banner() { printf "\n\033[1m%s\033[0m\n" "$1"; }

banner "1/5  Generating the raw extracts"
$PY src/generate_data.py

banner "2/5  Cleaning (notebook 01)"
cd notebooks
$PY -m jupyter nbconvert --to notebook --execute --inplace \
    01_data_audit_and_cleaning.ipynb --ExecutePreprocessor.timeout=900
cd ..

banner "3/5  Building the SQLite warehouse"
$PY src/build_warehouse.py

banner "4/5  Running the analysis notebooks"
cd notebooks
for nb in 02_sales_performance 03_customer_segmentation_rfm \
          04_cohort_retention 05_marketing_funnel_and_channel_roi; do
    echo "  - $nb"
    $PY -m jupyter nbconvert --to notebook --execute --inplace \
        "$nb.ipynb" --ExecutePreprocessor.timeout=900
done
cd ..

banner "5/5  Building the reports"
$PY src/build_dashboard.py
$PY src/build_excel_report.py
$PY src/build_summary.py

banner "Done. Open the results:"
cat <<'MSG'
  open reports/dashboard.html
  open reports/executive_summary.html
  open reports/monthly_kpi_report.xlsx
MSG
