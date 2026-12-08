# NovaCart — E-commerce Analytics

**▶ [Live dashboard](https://duyenna.github.io/ecommerce-analytics-portfolio/reports/dashboard.html)**
 · **[Executive summary](https://duyenna.github.io/ecommerce-analytics-portfolio/reports/executive_summary.html)**
 · no install needed, opens in any browser

End-to-end analytics project on a synthetic online retailer: **raw extracts → cleaning →
SQL warehouse → analysis notebooks → dashboard, Excel report and an executive summary.**

It is built the way the work actually arrives in a data analyst's week — a messy export, a
vague business question, and a stakeholder who needs an answer they can act on — rather than
as a modelling exercise.

| Deliverable | Open it with |
|---|---|
| **Interactive dashboard** — `reports/dashboard.html` | [view online](https://duyenna.github.io/ecommerce-analytics-portfolio/reports/dashboard.html), or double-click locally (works offline) |
| **Executive summary** — `reports/executive_summary.html` (also `.md`) | [view online](https://duyenna.github.io/ecommerce-analytics-portfolio/reports/executive_summary.html), or double-click locally |
| **Monthly KPI workbook** — `reports/monthly_kpi_report.xlsx` | Excel / Numbers / Google Sheets |
| **Analysis notebooks** — `notebooks/01`–`05` | Jupyter, VS Code, or read on GitHub (outputs are saved) |
| **Customer segments** — `reports/customer_segments.csv` | the CRM hand-off |
| **Data quality issue log** — `reports/data_quality_report.csv` | the cleaning audit trail |

---

## The business questions

| # | Question | Where it is answered |
|---|---|---|
| 1 | Can we trust this data? What is wrong with it? | `01_data_audit_and_cleaning.ipynb` |
| 2 | How is revenue tracking, and what is driving it — volume, price, or discounting? | `02_sales_performance.ipynb` |
| 3 | Who are our best customers, who is slipping away, and how much revenue is at stake? | `03_customer_segmentation_rfm.ipynb` |
| 4 | How long does it take to earn back the cost of acquiring a customer? | `04_cohort_retention.ipynb` |
| 5 | Which marketing channels should get next year's budget? | `05_marketing_funnel_and_channel_roi.ipynb` |

Each notebook ends with **findings and recommendations** — notebooks 02–05 with a table that
names an owner and the reason or measurable target, notebook 01 with fixes for the data owner —
because an analysis that stops at the chart has not finished.

---

## Headline results

*(Last 12 months vs the 12 months before, from the generated dataset.)*

* Revenue **+55%** on **+52% orders** with average order value flat — growth is **volume, not price**.
* **39%** of buyers ever place a second order; six in ten second orders arrive **within 60 days**.
* A customer is worth **~1.8× their first order** over 12 months — **$102 of gross profit**, which
  is the ceiling on acquisition cost. One paid channel is already above it at **$153 CAC**.
* Only **21% of checkout starts become orders** — the cheapest revenue available, because the
  traffic has already been paid for.
* Promo months run **4 points below** baseline gross margin; the deep coupon codes are the cause,
  while free shipping holds margin *and* carries the highest average order value.

---

## Project structure

```
ecommerce-analytics-portfolio/
├── data/
│   ├── raw/           six CSV extracts, deliberately messy
│   ├── processed/     cleaned, analysis-ready tables + quarantined rows
│   └── warehouse/     ecommerce.db — SQLite warehouse with the analytics views (built locally, git-ignored)
├── sql/
│   ├── 00_create_views.sql       the metric layer: every business definition lives here
│   └── 01..07_*.sql              one saved query per business question
├── src/
│   ├── generate_data.py          builds the synthetic dataset
│   ├── build_warehouse.py        loads the cleaned tables, creates views, runs QA checks
│   ├── build_dashboard.py        reports/dashboard.html
│   ├── build_excel_report.py     reports/monthly_kpi_report.xlsx
│   ├── build_summary.py          reports/executive_summary.{md,html}
│   ├── db.py                     shared warehouse connection + query helpers
│   └── viz_style.py              one chart style for the whole project
├── notebooks/        01–05, executed with outputs saved
├── reports/          dashboard, summary, workbook, segment file, issue log, figures/
└── scripts/run_all.sh            rebuilds everything from scratch
```

---

## How to run it

**Just want to look?** The generated data, executed notebooks and finished reports are already
in the repository. Open the [live dashboard](https://duyenna.github.io/ecommerce-analytics-portfolio/reports/dashboard.html)
or `reports/dashboard.html` from a clone; no installation needed.

**To rebuild everything yourself** you need Python 3.10 or newer (tested on 3.13) and, on
Windows, the manual steps further down. Everything runs locally: no database server, no cloud
account, no API keys.

### macOS / Linux

```bash
git clone https://github.com/DuyenNA/ecommerce-analytics-portfolio.git ecommerce-analytics-portfolio
cd ecommerce-analytics-portfolio

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

bash scripts/run_all.sh       # regenerates data, cleans it, builds the warehouse,
                              # runs all 5 notebooks, rebuilds every report
```

A full rebuild takes about a minute on a laptop. The fixed seed means you get the same
numbers as the committed reports.

### Windows (PowerShell)

```powershell
git clone https://github.com/DuyenNA/ecommerce-analytics-portfolio.git ecommerce-analytics-portfolio
cd ecommerce-analytics-portfolio

python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src/generate_data.py
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 01_data_audit_and_cleaning.ipynb
cd ..
python src/build_warehouse.py
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 02_sales_performance.ipynb 03_customer_segmentation_rfm.ipynb 04_cohort_retention.ipynb 05_marketing_funnel_and_channel_roi.ipynb
cd ..
python src/build_dashboard.py
python src/build_excel_report.py
python src/build_summary.py
```

The order matters: notebook 01 writes the cleaned tables that `build_warehouse.py` loads, and
notebooks 02–05 and the reports read from that warehouse.

### Opening the results

| | macOS | Windows | Linux |
|---|---|---|---|
| Dashboard | `open reports/dashboard.html` | `start reports\dashboard.html` | `xdg-open reports/dashboard.html` |
| Summary | `open reports/executive_summary.html` | `start reports\executive_summary.html` | `xdg-open reports/executive_summary.html` |
| Workbook | `open reports/monthly_kpi_report.xlsx` | `start reports\monthly_kpi_report.xlsx` | `xdg-open reports/monthly_kpi_report.xlsx` |

To step through the notebooks interactively, run `jupyter lab` from the project folder with
the virtual environment active.

> **Exploring notebooks 02–05 without the full rebuild?** They read from
> `data/warehouse/ecommerce.db`, which is not committed to git. Build it first with
> `python src/build_warehouse.py`; this takes a few seconds and uses the cleaned tables already
> in `data/processed/`.

`run_all.sh` re-executes the notebooks in place, so their saved outputs are overwritten each time
it runs.

### Running it in VS Code

The repository ships with a `.vscode/` folder (settings, tasks and recommended extensions), so
most of the setup is already done.

1. **Open the folder.** Use *File → Open Folder…* and pick `ecommerce-analytics-portfolio`
   (the project root, not a subfolder). Install the recommended **Python** and **Jupyter**
   extensions when VS Code offers them.
2. **Create the environment.** Open the integrated terminal (`` Ctrl+` ``) and run the
   `venv` + `pip install` lines from the macOS/Linux or Windows section above.
   Alternatively, run *Python: Create Environment* from the Command Palette, choose **Venv**, and
   tick `requirements.txt`.
3. **Select the interpreter.** On macOS/Linux `.venv` is picked up automatically. On Windows,
   run *Python: Select Interpreter* from the Command Palette and choose `.venv\Scripts\python.exe`.
4. **Run the pipeline.** Press `Ctrl+Shift+B` (`Cmd+Shift+B` on macOS) to run the default build
   task, **Run full pipeline**, which calls `scripts/run_all.sh`. On Windows this task needs
   bash, so run the PowerShell steps above in the terminal instead.
5. **Use the other tasks.** *Terminal → Run Task…* lists the rest:

   | Task | What it does |
   |---|---|
   | Run full pipeline | Full rebuild, same as `bash scripts/run_all.sh` (macOS / Linux) |
   | Rebuild warehouse (SQL views) | Rebuilds `ecommerce.db` and its views; run it after editing `sql/00_create_views.sql` |
   | Rebuild reports | Rebuilds the dashboard, the Excel workbook and the executive summary |
   | Open dashboard | Opens `reports/dashboard.html` in your default browser |

6. **Work in the notebooks.** Open any file in `notebooks/`, click **Select Kernel** in the top
   right, and choose the `.venv` interpreter. Notebooks run with `notebooks/` as their working
   directory (set in `.vscode/settings.json`), which their relative paths rely on. Before
   running notebooks 02–05 on a fresh clone, run the **Rebuild warehouse** task once.

---

## The dataset

Synthetic, generated by `src/generate_data.py` with a fixed seed, so the project is fully
reproducible and contains no real customer data. It covers **33 months (Jan 2024 – Sep 2026)**:

| File | Grain | Rows |
|---|---|---|
| `customers.csv` | one row per registered customer | ~23,000 |
| `orders.csv` | one row per order | ~29,000 |
| `order_items.csv` | one row per order line | ~56,000 |
| `products.csv` | one row per SKU | 221 |
| `marketing_spend.csv` | day × paid channel | ~4,000 |
| `web_sessions.csv` | day × channel × device | ~21,000 |

The generator deliberately builds in the things that make analysis interesting — compound
growth, Q4 and promo-day spikes, a mid-2025 soft patch, channel-dependent retention, a
Pareto-shaped catalogue — **and the things that make it realistic**: duplicate export rows,
two date formats, drifting channel labels, internal test accounts, refund artefacts posted as
negative quantities.

Notebook 01 finds all of it, logs it, and reconciles the cost of the cleaning step.

---

## Metric definitions

Defined once in `sql/00_create_views.sql` and used by every notebook, the dashboard and the
workbook, so no two deliverables can disagree.

| Metric | Definition |
|---|---|
| Net revenue | `SUM(quantity × unit_price) − order discount`, **completed orders only** |
| Gross profit | Net revenue − cost of goods sold |
| AOV | Net revenue ÷ completed orders |
| New customer | A customer in the month of their **first completed order** |
| Retention (M+n) | Share of an acquisition cohort placing an order n months later — order-based, monthly, not cumulative |
| CAC | Paid media spend ÷ new customers acquired (blended unless a channel is named) |
| ROAS | Net revenue ÷ media spend, last-click |
| Return rate | Returned orders ÷ all orders placed in the month |

Cancelled orders are excluded everywhere; returned orders are excluded from revenue and
tracked separately as the return rate. Shipping fees are a pass-through and are not revenue.

**Known limitation, stated up front:** attribution is single-touch, so channels that assist but
do not close are undervalued. Every channel number should be read as "under last-click".

---

## Skills this project demonstrates

* **SQL** — CTEs, window functions (`LAG`, `ROW_NUMBER`, running totals), cohort indexing, a
  reusable view layer that holds the metric definitions
* **Python / pandas** — profiling, cleaning, reconciliation, RFM scoring, cohort matrices
* **Analytics** — KPI reporting, YoY and MoM decomposition, RFM segmentation, cohort retention,
  LTV vs CAC, funnel conversion, Pareto/ABC analysis
* **Data quality** — issue log, quarantine over silent deletion, reconciliation of what cleaning cost
* **Communication** — an executive summary with recommendations, a dashboard a stakeholder can
  open unaided, and a workbook formatted for distribution
* **Engineering habits** — a reproducible pipeline, shared style and query helpers, referential
  and data-quality checks that flag problems loudly at build time

---

*Synthetic dataset built for a portfolio project — the pipeline, metric definitions and analysis
are real; the company is not.*
