"""
Build the monthly KPI workbook: reports/monthly_kpi_report.xlsx

This is the artefact a stakeholder actually opens. Everything is formatted the
way a finished report should be: frozen headers, number formats, conditional
formatting on the metrics that need a reading, a native Excel chart, and a
definitions sheet so nobody has to ask what "net revenue" means.

Run:  python src/build_excel_report.py
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from db import q, run_sql_file

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "monthly_kpi_report.xlsx"

BLUE, ORANGE, INK, INK_SOFT, GRID = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#E4E3DF"


def build() -> Path:
    kpi = run_sql_file("01_monthly_revenue_trend")
    cat = run_sql_file("02_category_performance")
    channel = run_sql_file("05_channel_roi")
    cohorts = run_sql_file("04_cohort_retention")
    pareto = run_sql_file("06_top_products_pareto")
    mix = run_sql_file("07_repeat_purchase_rate")

    segments_path = ROOT / "reports" / "customer_segments.csv"
    segments = pd.read_csv(segments_path) if segments_path.exists() else None

    OUT.parent.mkdir(parents=True, exist_ok=True)
    writer = pd.ExcelWriter(OUT, engine="xlsxwriter", datetime_format="yyyy-mm-dd")
    wb = writer.book

    # ---- shared formats -------------------------------------------------
    f_title = wb.add_format({"bold": True, "font_size": 15, "font_color": INK})
    f_sub = wb.add_format({"font_size": 10, "font_color": INK_SOFT})
    f_h = wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": BLUE,
                         "border": 1, "border_color": BLUE, "align": "center",
                         "valign": "vcenter", "text_wrap": True})
    f_text = wb.add_format({"font_color": INK, "border": 1, "border_color": GRID})
    f_wrap = wb.add_format({"font_color": INK, "border": 1, "border_color": GRID,
                            "text_wrap": True, "valign": "top"})
    f_int = wb.add_format({"num_format": "#,##0", "border": 1, "border_color": GRID})
    f_money = wb.add_format({"num_format": "$#,##0", "border": 1, "border_color": GRID})
    f_money2 = wb.add_format({"num_format": "$#,##0.00", "border": 1, "border_color": GRID})
    f_pct = wb.add_format({"num_format": '0.0"%"', "border": 1, "border_color": GRID})
    f_ratio = wb.add_format({"num_format": "0.00", "border": 1, "border_color": GRID})
    f_bold = wb.add_format({"bold": True, "font_color": INK})

    FMT = {"int": f_int, "money": f_money, "money2": f_money2, "pct": f_pct,
           "ratio": f_ratio, "text": f_text, "wrap": f_wrap}

    def sheet(name: str, df: pd.DataFrame, title: str, note: str,
              widths: dict, formats: dict, start_row: int = 4):
        df.to_excel(writer, sheet_name=name, startrow=start_row, index=False, header=False)
        ws = writer.sheets[name]
        ws.hide_gridlines(2)
        ws.write(0, 0, title, f_title)
        ws.write(1, 0, note, f_sub)
        for col, header in enumerate(df.columns):
            ws.write(start_row - 1, col, header.replace("_", " ").title(), f_h)
            ws.set_column(col, col, widths.get(header, 14), FMT.get(formats.get(header, "text")))
        ws.freeze_panes(start_row, 0)
        ws.autofilter(start_row - 1, 0, start_row - 1 + len(df), len(df.columns) - 1)
        ws.set_row(start_row - 1, 30)
        return ws

    # ---- 1. Read me -----------------------------------------------------
    ws = wb.add_worksheet("Read me")
    ws.hide_gridlines(2)
    ws.set_column(0, 0, 30)
    ws.set_column(1, 1, 96)
    ws.write(0, 0, "NovaCart - monthly KPI report", f_title)
    ws.write(1, 0, f"Generated {datetime.now():%d %B %Y} from the project warehouse "
                   f"(data/warehouse/ecommerce.db)", f_sub)
    rows = [
        ("Sheet", "What it contains"),
        ("Monthly KPIs", "One row per month: revenue, orders, AOV, margin, customers, "
                         "marketing spend, CAC, ROAS, month-on-month and year-on-year growth."),
        ("Category", "Revenue, profit, margin and revenue share by product category, last 12 months."),
        ("Channel ROI", "Spend, new customers, CAC, ROAS and conversion rate by channel, last 12 months."),
        ("Cohort retention", "Monthly acquisition cohorts: % of each cohort ordering n months later."),
        ("New vs returning", "Monthly revenue split between first-time and returning buyers."),
        ("Top products", "SKUs ranked by revenue with cumulative share and ABC class."),
        ("Customer segments", "RFM segment summary: size, revenue, average order count and recency."),
        ("", ""),
        ("Definition", "How it is calculated"),
        ("Net revenue", "SUM(quantity x unit price) - order discount. Completed orders only."),
        ("Gross profit", "Net revenue - cost of goods sold."),
        ("Gross margin %", "Gross profit / net revenue."),
        ("AOV", "Net revenue / completed orders."),
        ("New customer", "A customer in the month of their first completed order."),
        ("CAC", "Paid media spend / new customers acquired. Blended unless a channel is named."),
        ("ROAS", "Net revenue / media spend, last-click attribution."),
        ("Return rate", "Returned orders / all orders placed in the month."),
        ("Retention (M+n)", "Share of an acquisition cohort that places an order n months later. "
                            "Order-based and monthly, not cumulative."),
        ("", ""),
        ("Caveat", "Attribution is single-touch (last click), so assisting channels are undervalued. "
                   "Returned and cancelled orders are excluded from revenue."),
        ("Source", "Synthetic dataset built for a portfolio project. The pipeline, metric "
                   "definitions and analysis are real; the company is not."),
    ]
    for i, (a, b) in enumerate(rows, start=3):
        ws.write(i, 0, a, f_bold)
        ws.write(i, 1, b, f_wrap)
    ws.set_row(3, 18)

    # ---- 2. Monthly KPIs -------------------------------------------------
    k = kpi[["order_month", "orders", "active_customers", "new_customers",
             "returning_customers", "units", "net_revenue", "gross_profit",
             "gross_margin_pct", "aov", "discount", "marketing_spend", "cac", "roas",
             "return_rate_pct", "mom_growth_pct", "yoy_growth_pct"]]
    ws = sheet("Monthly KPIs", k,
               "Monthly KPIs", "Completed orders only. Growth columns compare with the "
               "previous month and the same month last year.",
               widths={"order_month": 12, "active_customers": 13, "returning_customers": 14,
                       "gross_margin_pct": 13, "marketing_spend": 14, "return_rate_pct": 12,
                       "mom_growth_pct": 12, "yoy_growth_pct": 12},
               formats={"orders": "int", "active_customers": "int", "new_customers": "int",
                        "returning_customers": "int", "units": "int", "net_revenue": "money",
                        "gross_profit": "money", "gross_margin_pct": "pct", "aov": "money2",
                        "discount": "money", "marketing_spend": "money", "cac": "money2",
                        "roas": "ratio", "return_rate_pct": "pct", "mom_growth_pct": "pct",
                        "yoy_growth_pct": "pct"})
    n = len(k)
    # data bars on revenue, red/green on growth
    ws.conditional_format(4, 6, 3 + n, 6, {"type": "data_bar", "bar_color": BLUE,
                                           "bar_solid": True, "bar_only": False})
    for col in (15, 16):
        ws.conditional_format(4, col, 3 + n, col, {
            "type": "cell", "criteria": "<", "value": 0,
            "format": wb.add_format({"font_color": "#C22E2D", "num_format": '0.0"%"',
                                     "border": 1, "border_color": GRID})})

    chart = wb.add_chart({"type": "column"})
    chart.add_series({
        "name": "Net revenue",
        "categories": ["Monthly KPIs", 4, 0, 3 + n, 0],
        "values": ["Monthly KPIs", 4, 6, 3 + n, 6],
        "fill": {"color": BLUE}, "border": {"none": True},
        "gap": 40,
    })
    chart.set_title({"name": "Monthly net revenue",
                     "name_font": {"size": 12, "bold": True, "color": INK}})
    chart.set_legend({"none": True})
    chart.set_y_axis({"num_format": "$#,##0,\"K\"", "major_gridlines":
                      {"visible": True, "line": {"color": GRID}},
                      "line": {"none": True}})
    chart.set_x_axis({"line": {"color": GRID}})
    chart.set_size({"width": 760, "height": 290})
    chart.set_chartarea({"border": {"none": True}, "fill": {"color": "#FFFFFF"}})
    ws.insert_chart(f"A{n + 8}", chart)

    # ---- 3. Category -----------------------------------------------------
    ws = sheet("Category", cat, "Category performance - last 12 months",
               "Ranked by revenue. Margin is gross margin on merchandise.",
               widths={"category": 18, "revenue_share_pct": 16},
               formats={"orders": "int", "units": "int", "revenue": "money",
                        "profit": "money", "margin_pct": "pct", "revenue_share_pct": "pct"})
    ws.conditional_format(4, 3, 3 + len(cat), 3,
                          {"type": "data_bar", "bar_color": BLUE, "bar_solid": True})

    # ---- 4. Channel ROI --------------------------------------------------
    ws = sheet("Channel ROI", channel, "Channel performance - last 12 months",
               "Last-click attribution. CAC uses the channel a customer was first attributed to.",
               widths={"channel": 16, "conversion_rate_pct": 16, "profit_after_spend": 17,
                       "new_customers": 14},
               formats={"sessions": "int", "orders": "int", "new_customers": "int",
                        "spend": "money", "net_revenue": "money", "gross_profit": "money",
                        "conversion_rate_pct": "pct", "cac": "money2", "roas": "ratio",
                        "profit_after_spend": "money"})
    ws.conditional_format(4, 10, 3 + len(channel), 10, {
        "type": "3_color_scale", "min_color": "#F8C9C8", "mid_color": "#FFF4CC",
        "max_color": "#C7EBDC"})

    # ---- 5. Cohort retention --------------------------------------------
    piv = cohorts.pivot_table(index="cohort_month", columns="month_index",
                              values="retention_pct")
    last = cohorts["cohort_month"].max()
    for c in piv.index:
        avail = (int(last[:4]) - int(c[:4])) * 12 + (int(last[5:]) - int(c[5:]))
        piv.loc[c, [m for m in piv.columns if m > avail]] = np.nan
    piv = piv.loc[:, [m for m in piv.columns if m <= 12]]
    sizes = cohorts[cohorts["month_index"] == 0].set_index("cohort_month")["cohort_customers"]
    piv.insert(0, "cohort_size", sizes)
    piv = piv.reset_index().rename(columns={"cohort_month": "cohort",
                                            **{m: f"M{m}" for m in range(13)}})
    ws = sheet("Cohort retention", piv, "Monthly cohort retention",
               "Share of each acquisition cohort placing an order n months later. "
               "Blank = the cohort has not reached that month yet.",
               widths={"cohort": 12, "cohort_size": 12},
               formats={"cohort_size": "int", **{f"M{m}": "pct" for m in range(13)}})
    ws.conditional_format(4, 3, 3 + len(piv), 14, {
        "type": "3_color_scale", "min_color": "#FFFFFF", "mid_color": "#9EC5F4",
        "max_color": "#1C5CAB"})

    # ---- 6. New vs returning --------------------------------------------
    sheet("New vs returning", mix, "Revenue split: new vs returning customers",
          "A customer is 'new' in the month of their first completed order.",
          widths={"order_month": 13, "returning_revenue_share_pct": 22},
          formats={"new_revenue": "money", "returning_revenue": "money",
                   "returning_revenue_share_pct": "pct", "new_orders": "int",
                   "returning_orders": "int"})

    # ---- 7. Top products -------------------------------------------------
    top = pareto.head(50)
    sheet("Top products", top, "Top 50 products by revenue",
          "Cumulative % shows how much of total revenue is reached at that rank. "
          "A = top 50% of revenue, B = next 30%, C = the tail.",
          widths={"product_name": 34, "category": 16, "cumulative_revenue_pct": 18,
                  "revenue_rank": 12},
          formats={"revenue_rank": "int", "units": "int", "revenue": "money",
                   "cumulative_revenue_pct": "pct"})

    # ---- 8. Customer segments -------------------------------------------
    if segments is not None:
        seg = (segments.groupby("segment")
               .agg(customers=("customer_id", "count"),
                    avg_orders=("frequency", "mean"),
                    avg_recency_days=("recency_days", "mean"),
                    avg_lifetime_revenue=("monetary", "mean"),
                    lifetime_revenue=("monetary", "sum"))
               .reset_index().sort_values("lifetime_revenue", ascending=False))
        seg["customer_share_pct"] = (100 * seg["customers"] / seg["customers"].sum()).round(1)
        seg["revenue_share_pct"] = (100 * seg["lifetime_revenue"] /
                                    seg["lifetime_revenue"].sum()).round(1)
        seg[["avg_orders", "avg_recency_days", "avg_lifetime_revenue"]] = \
            seg[["avg_orders", "avg_recency_days", "avg_lifetime_revenue"]].round(1)
        ws = sheet("Customer segments", seg, "RFM segments",
                   "Built in notebook 03. Full customer-level file: reports/customer_segments.csv",
                   widths={"segment": 24, "avg_lifetime_revenue": 20, "avg_recency_days": 18,
                           "customer_share_pct": 18, "revenue_share_pct": 18},
                   formats={"customers": "int", "avg_orders": "ratio",
                            "avg_recency_days": "ratio", "avg_lifetime_revenue": "money2",
                            "lifetime_revenue": "money", "customer_share_pct": "pct",
                            "revenue_share_pct": "pct"})
        ws.conditional_format(4, 7, 3 + len(seg), 7,
                              {"type": "data_bar", "bar_color": ORANGE, "bar_solid": True})

    writer.close()
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"Wrote {path.relative_to(ROOT)}  ({path.stat().st_size/1000:.0f} KB)")
    print("Open it with:  open reports/monthly_kpi_report.xlsx")
