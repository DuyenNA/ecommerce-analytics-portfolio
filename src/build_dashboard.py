"""
Build the single-file executive dashboard: reports/dashboard.html

Everything (including the plotting library) is embedded in the file, so it opens
with a double-click on any machine, online or offline - no server, no install.

Run:  python src/build_dashboard.py
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import get_plotlyjs

from db import q, run_sql_file

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "dashboard.html"

# Same fixed-order palette as the notebooks, so a colour means the same thing
# in the dashboard as it does in the analysis.
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948")
INK, INK_SOFT, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"

LAYOUT = dict(
    paper_bgcolor=SURFACE,
    plot_bgcolor=SURFACE,
    font=dict(family="Helvetica Neue, Helvetica, Arial, sans-serif", size=12, color=INK_SOFT),
    margin=dict(l=8, r=8, t=8, b=8),
    hoverlabel=dict(bgcolor="#ffffff", bordercolor=GRID,
                    font=dict(color=INK, size=12)),
    xaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, ticks="outside",
               tickcolor=GRID, automargin=True),
    yaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID, automargin=True),
    legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, bgcolor="rgba(0,0,0,0)"),
    showlegend=False,
    dragmode=False,
)

CONFIG = {"displayModeBar": False, "responsive": True}


def fig_div(fig: go.Figure, height: int = 320) -> str:
    fig.update_layout(**LAYOUT, height=height)
    return fig.to_html(full_html=False, include_plotlyjs=False, config=CONFIG,
                       default_height=height)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def load():
    kpi = run_sql_file("01_monthly_revenue_trend")
    cat = run_sql_file("02_category_performance")
    channel = run_sql_file("05_channel_roi")
    mix = run_sql_file("07_repeat_purchase_rate")
    cohorts = run_sql_file("04_cohort_retention")
    pareto = run_sql_file("06_top_products_pareto")

    funnel = q("""
        SELECT SUM(sessions) s, SUM(product_views) v, SUM(add_to_cart) a,
               SUM(checkout_start) c FROM fact_web_sessions
    """).iloc[0]
    orders_n = q("SELECT COUNT(*) n FROM v_order_revenue WHERE order_status='completed'")["n"][0]
    margin = q("""SELECT SUM(gross_profit)/SUM(net_revenue) m
                  FROM v_order_revenue WHERE order_status='completed'""")["m"][0]
    return kpi, cat, channel, mix, cohorts, pareto, funnel, orders_n, margin


def money(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"${v/1_000:.0f}K"
    return f"${v:,.0f}"


# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------

def tile(label: str, value: str, delta: float | None, note: str, good_is_up=True) -> str:
    if delta is None:
        chip = f'<span class="chip chip-flat">{note}</span>'
    else:
        up = delta >= 0
        good = up if good_is_up else not up
        arrow = "▲" if up else "▼"
        cls = "chip-good" if good else "chip-bad"
        chip = (f'<span class="chip {cls}">{arrow} {abs(delta):.1f}%</span>'
                f'<span class="chip-note">{note}</span>')
    return f"""
      <div class="tile">
        <div class="tile-label">{label}</div>
        <div class="tile-value">{value}</div>
        <div class="tile-foot">{chip}</div>
      </div>"""


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def chart_revenue(kpi: pd.DataFrame) -> str:
    m = pd.to_datetime(kpi["order_month"] + "-01")
    ma = kpi["net_revenue"].rolling(3, center=True).mean()
    fig = go.Figure()
    fig.add_bar(x=m, y=kpi["net_revenue"], name="Net revenue", marker_color=BLUE,
                marker_line_width=0,
                hovertemplate="<b>%{x|%b %Y}</b><br>Net revenue %{y:$,.0f}<extra></extra>")
    fig.add_scatter(x=m, y=ma, name="3-month average", mode="lines",
                    line=dict(color=ORANGE, width=2.5),
                    hovertemplate="3-month average %{y:$,.0f}<extra></extra>")
    fig.update_layout(hovermode="x unified", showlegend=True,
                      yaxis_tickprefix="$", yaxis_tickformat="~s")
    return fig_div(fig, 330)


def chart_category(cat: pd.DataFrame) -> str:
    c = cat.sort_values("revenue")
    fig = go.Figure()
    fig.add_bar(x=c["revenue"], y=c["category"], orientation="h", marker_color=BLUE,
                marker_line_width=0,
                text=[f"{s:.0f}% of revenue · {m:.0f}% margin"
                      for s, m in zip(c["revenue_share_pct"], c["margin_pct"])],
                textposition="outside", textfont=dict(size=11, color=INK_SOFT),
                hovertemplate="<b>%{y}</b><br>Revenue %{x:$,.0f}<extra></extra>")
    fig.update_layout(xaxis_tickprefix="$", xaxis_tickformat="~s",
                      xaxis_range=[0, c["revenue"].max() * 1.75])
    return fig_div(fig, 330)


def chart_mix(mix: pd.DataFrame) -> str:
    m = pd.to_datetime(mix["order_month"] + "-01")
    fig = go.Figure()
    fig.add_bar(x=m, y=mix["new_revenue"], name="New customers", marker_color=BLUE,
                marker_line_width=0,
                hovertemplate="New %{y:$,.0f}<extra></extra>")
    fig.add_bar(x=m, y=mix["returning_revenue"], name="Returning customers",
                marker_color=ORANGE, marker_line=dict(width=1.5, color=SURFACE),
                hovertemplate="Returning %{y:$,.0f}<extra></extra>")
    fig.update_layout(barmode="stack", hovermode="x unified", showlegend=True,
                      yaxis_tickprefix="$", yaxis_tickformat="~s")
    return fig_div(fig, 320)


def chart_cac(channel: pd.DataFrame, ltv_profit: float) -> str:
    p = channel[channel["spend"] > 0].sort_values("cac")
    colors = [GREEN if c <= ltv_profit * 0.6 else (YELLOW if c <= ltv_profit else RED)
              for c in p["cac"]]
    fig = go.Figure()
    fig.add_bar(x=p["cac"], y=p["channel"], orientation="h", marker_color=colors,
                marker_line_width=0,
                customdata=np.stack([p["roas"], p["new_customers"]], axis=-1),
                hovertemplate=("<b>%{y}</b><br>CAC %{x:$,.0f}<br>ROAS %{customdata[0]:.2f}"
                               "<br>New customers %{customdata[1]:,}<extra></extra>"))
    xmax = max(p["cac"].max(), ltv_profit) * 1.62
    fig.add_scatter(x=[xmax * 0.66] * len(p), y=p["channel"], mode="text",
                    text=[f"${c:,.0f}  ·  payback {ltv_profit/c:.1f}x" for c in p["cac"]],
                    textposition="middle right", textfont=dict(size=11, color=INK_SOFT),
                    hoverinfo="skip")
    fig.add_vline(x=ltv_profit, line=dict(color=INK, width=1.6, dash="dash"))
    fig.add_annotation(x=ltv_profit, y=len(p) - 0.35, xanchor="left", yanchor="bottom",
                       text=f"  ceiling: ${ltv_profit:,.0f} profit per customer",
                       showarrow=False, font=dict(size=11, color=INK))
    fig.update_layout(xaxis_tickprefix="$", xaxis_range=[0, xmax])
    return fig_div(fig, 300)


def chart_retention(cohorts: pd.DataFrame) -> str:
    piv = cohorts.pivot_table(index="cohort_month", columns="month_index", values="retention_pct")
    last = cohorts["cohort_month"].max()
    for c in piv.index:
        avail = (int(last[:4]) - int(c[:4])) * 12 + (int(last[5:]) - int(c[5:]))
        piv.loc[c, [m for m in piv.columns if m > avail]] = np.nan
    curve = piv.loc[:, [m for m in piv.columns if 1 <= m <= 12]].mean()

    fig = go.Figure()
    fig.add_scatter(x=[f"M{i}" for i in curve.index], y=curve.values, mode="lines+markers",
                    line=dict(color=BLUE, width=2.5), marker=dict(size=7),
                    fill="tozeroy", fillcolor="rgba(42,120,214,0.10)",
                    hovertemplate="%{x}: %{y:.1f}% of the cohort ordered<extra></extra>")
    fig.update_layout(yaxis_ticksuffix="%", yaxis_rangemode="tozero")
    return fig_div(fig, 300)


def chart_funnel(funnel, orders_n: int) -> str:
    stages = ["Sessions", "Product views", "Add to cart", "Checkout started", "Order placed"]
    values = [int(funnel["s"]), int(funnel["v"]), int(funnel["a"]), int(funnel["c"]), int(orders_n)]
    ramp = ["#1c5cab", "#2a78d6", "#3987e5", "#5598e7", "#86b6ef"]
    conv = [None] + [100 * values[i] / values[i - 1] for i in range(1, len(values))]
    fig = go.Figure()
    fig.add_bar(x=values[::-1], y=stages[::-1], orientation="h",
                marker_color=ramp[::-1], marker_line_width=0,
                text=[(f"{v:,.0f}" if c is None else f"{v:,.0f}  ({c:.0f}% of previous step)")
                      for v, c in zip(values[::-1], conv[::-1])],
                textposition="outside", textfont=dict(size=11, color=INK_SOFT),
                hovertemplate="<b>%{y}</b><br>%{x:,.0f}<extra></extra>")
    fig.update_layout(xaxis_tickformat="~s", xaxis_range=[0, values[0] * 1.45])
    return fig_div(fig, 300)


def table_products(pareto: pd.DataFrame) -> str:
    top = pareto.head(10)
    rows = "".join(
        f"<tr><td class='rank'>{r.revenue_rank}</td><td>{r.product_name}</td>"
        f"<td class='muted'>{r.category}</td><td class='num'>{r.units:,}</td>"
        f"<td class='num'>{money(r.revenue)}</td>"
        f"<td class='num'>{r.cumulative_revenue_pct:.1f}%</td></tr>"
        for r in top.itertuples())
    return f"""
    <table class="data">
      <thead><tr><th>#</th><th>Product</th><th>Category</th><th class="num">Units</th>
      <th class="num">Revenue</th><th class="num">Cumulative</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>"""


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f4f3f0;color:#0b0b0b;
     font:15px/1.55 "Helvetica Neue",Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:32px 20px 56px}
header{margin-bottom:22px}
h1{font-size:25px;margin:0 0 6px;letter-spacing:-.2px}
.sub{color:#52514e;font-size:14px;margin:0}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0 26px}
@media (max-width:900px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}}
.tile{background:#fff;border:1px solid #e4e3df;border-radius:12px;padding:14px 16px}
.tile-label{font-size:11px;text-transform:uppercase;letter-spacing:.07em;color:#52514e}
.tile-value{font-size:25px;font-weight:650;margin:7px 0 6px;letter-spacing:-.4px}
.tile-foot{font-size:12px;display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.chip{font-weight:650}
.chip-good{color:#0f7a56}.chip-bad{color:#c22e2d}.chip-flat{color:#52514e;font-weight:500}
.chip-note{color:#8a8880}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.card{background:#fff;border:1px solid #e4e3df;border-radius:12px;padding:16px 16px 10px;min-width:0}
.card.full{grid-column:1/-1}
.card h2{font-size:15px;margin:0 0 3px;font-weight:650}
.card p.note{font-size:12.5px;color:#52514e;margin:0 0 10px}
table.data{width:100%;border-collapse:collapse;font-size:13px;margin-top:4px}
table.data th{text-align:left;font-weight:600;color:#52514e;font-size:11px;
  text-transform:uppercase;letter-spacing:.06em;padding:7px 8px;border-bottom:1px solid #e4e3df}
table.data td{padding:7px 8px;border-bottom:1px solid #f0efec}
table.data tr:last-child td{border-bottom:none}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
td.rank{color:#8a8880;width:28px}
td.muted{color:#52514e}
.scroll{overflow-x:auto}
footer{margin-top:26px;font-size:12.5px;color:#52514e;line-height:1.7}
footer b{color:#0b0b0b}
@media (max-width:860px){.grid{grid-template-columns:1fr}}
"""


def build() -> Path:
    kpi, cat, channel, mix, cohorts, pareto, funnel, orders_n, margin = load()

    l12, p12 = kpi.tail(12), kpi.iloc[-24:-12]
    rev, rev_prev = l12["net_revenue"].sum(), p12["net_revenue"].sum()
    orders, orders_prev = l12["orders"].sum(), p12["orders"].sum()
    aov, aov_prev = rev / orders, rev_prev / orders_prev
    newc, newc_prev = l12["new_customers"].sum(), p12["new_customers"].sum()
    spend = l12["marketing_spend"].sum()
    cac, cac_prev = spend / newc, p12["marketing_spend"].sum() / newc_prev
    gm = 100 * l12["gross_profit"].sum() / rev
    gm_prev = 100 * p12["gross_profit"].sum() / rev_prev
    ret = l12["return_rate_pct"].mean()
    ret_prev = p12["return_rate_pct"].mean()

    # 12-month value per acquired customer (same calculation as notebook 04)
    rpc = cohorts.pivot_table(index="cohort_month", columns="month_index",
                              values="revenue_per_cohort_customer").fillna(0)
    last = cohorts["cohort_month"].max()
    for c in rpc.index:
        avail = (int(last[:4]) - int(c[:4])) * 12 + (int(last[5:]) - int(c[5:]))
        rpc.loc[c, [m for m in rpc.columns if m > avail]] = np.nan
    ltv12 = rpc.cumsum(axis=1).loc[:, [m for m in rpc.columns if m <= 12]].mean().iloc[-1]
    ltv_profit = ltv12 * margin

    pct = lambda now, before: 100 * (now - before) / before

    tiles = "".join([
        tile("Net revenue", money(rev), pct(rev, rev_prev), "vs prior 12 months"),
        tile("Orders", f"{orders:,}", pct(orders, orders_prev), "vs prior 12 months"),
        tile("Average order value", f"${aov:,.0f}", pct(aov, aov_prev), "vs prior 12 months"),
        tile("Gross margin", f"{gm:.1f}%", pct(gm, gm_prev), "vs prior 12 months"),
        tile("New customers", f"{newc:,}", pct(newc, newc_prev), "vs prior 12 months"),
        tile("Blended CAC", f"${cac:,.0f}", pct(cac, cac_prev), "vs prior 12 months",
             good_is_up=False),
        tile("Return rate", f"{ret:.1f}%", pct(ret, ret_prev), "vs prior 12 months",
             good_is_up=False),
        tile("12-month value / customer", f"${ltv12:,.0f}", None,
             f"{money(ltv_profit)} gross profit"),
    ])

    period = f"{kpi['order_month'].min()} to {kpi['order_month'].max()}"
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NovaCart · E-commerce performance dashboard</title>
<style>{CSS}</style>
<script>{get_plotlyjs()}</script>
</head><body><div class="wrap">
<header>
  <h1>NovaCart — e-commerce performance dashboard</h1>
  <p class="sub">Period {period} · headline figures compare the last 12 months with the 12 months before ·
  built from the SQLite warehouse, generated {datetime.now():%d %b %Y}</p>
</header>

<div class="tiles">{tiles}</div>

<div class="grid">
  <div class="card full">
    <h2>Monthly net revenue</h2>
    <p class="note">Completed orders only, net of discounts. The line is a 3-month moving average.</p>
    {chart_revenue(kpi)}
  </div>

  <div class="card">
    <h2>Revenue by category</h2>
    <p class="note">Last 12 months. Share of revenue and gross margin are labelled on each bar.</p>
    {chart_category(cat)}
  </div>

  <div class="card">
    <h2>New vs returning revenue</h2>
    <p class="note">A customer counts as new in the month of their first completed order.</p>
    {chart_mix(mix)}
  </div>

  <div class="card">
    <h2>Acquisition cost by paid channel</h2>
    <p class="note">Last 12 months. The dashed line is the gross profit one customer generates in
    their first 12 months — spend above it does not pay back within the year.</p>
    {chart_cac(channel, ltv_profit)}
  </div>

  <div class="card">
    <h2>Retention curve</h2>
    <p class="note">Share of an acquisition cohort placing an order n months later, averaged across
    cohorts. Incomplete cohort-months are excluded.</p>
    {chart_retention(cohorts)}
  </div>

  <div class="card full">
    <h2>On-site funnel</h2>
    <p class="note">Whole period. Each bar is labelled with its conversion from the step above it.</p>
    {chart_funnel(funnel, orders_n)}
  </div>

  <div class="card full">
    <h2>Top 10 products by revenue</h2>
    <p class="note">Cumulative column shows how much of total revenue is reached by that rank.</p>
    <div class="scroll">{table_products(pareto)}</div>
  </div>
</div>

<footer>
  <b>Definitions.</b> Net revenue = sum(quantity × unit price) − order discount, completed orders only;
  cancelled and returned orders are excluded from revenue and tracked separately.
  Gross margin = (net revenue − cost of goods) ÷ net revenue. Blended CAC = total paid media spend ÷
  new customers acquired, all channels. ROAS and channel revenue are last-click.
  <br><b>Caveat.</b> Attribution is single-touch, so assisting channels are undervalued here.
  <br><b>Source.</b> Synthetic dataset built for a portfolio project — the pipeline, definitions and
  analysis are real, the company is not.
</footer>
</div></body></html>"""

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    path = build()
    size = path.stat().st_size / 1_000_000
    print(f"Wrote {path.relative_to(ROOT)}  ({size:.1f} MB)")
    print("Open it with:  open reports/dashboard.html")
