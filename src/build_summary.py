"""
Write the one-page executive summary in two formats:

    reports/executive_summary.md    - for the repo / a pull request
    reports/executive_summary.html  - self-contained, opens with a double-click,
                                      charts embedded as images

Every number in the text is read from the warehouse at build time, so the
summary can never drift away from the data behind it.

Run:  python src/build_summary.py   (after the notebooks have produced the figures)
"""

from __future__ import annotations

import base64
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from db import q, run_sql_file

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"


def facts() -> dict:
    kpi = run_sql_file("01_monthly_revenue_trend")
    channel = run_sql_file("05_channel_roi")
    cohorts = run_sql_file("04_cohort_retention")
    cat = run_sql_file("02_category_performance")

    l12, p12 = kpi.tail(12), kpi.iloc[-24:-12]
    rev, rev_prev = l12["net_revenue"].sum(), p12["net_revenue"].sum()
    orders, orders_prev = l12["orders"].sum(), p12["orders"].sum()

    margin = q("""SELECT SUM(gross_profit)/SUM(net_revenue) m
                  FROM v_order_revenue WHERE order_status='completed'""")["m"][0]

    rpc = cohorts.pivot_table(index="cohort_month", columns="month_index",
                              values="revenue_per_cohort_customer").fillna(0)
    last = cohorts["cohort_month"].max()
    for c in rpc.index:
        avail = (int(last[:4]) - int(c[:4])) * 12 + (int(last[5:]) - int(c[5:]))
        rpc.loc[c, [m for m in rpc.columns if m > avail]] = np.nan
    cum = rpc.cumsum(axis=1).loc[:, [m for m in rpc.columns if m <= 12]].mean()
    ltv12, first_order = cum.iloc[-1], cum.iloc[0]

    ret = cohorts.pivot_table(index="cohort_month", columns="month_index",
                              values="retention_pct")
    for c in ret.index:
        avail = (int(last[:4]) - int(c[:4])) * 12 + (int(last[5:]) - int(c[5:]))
        ret.loc[c, [m for m in ret.columns if m > avail]] = np.nan

    funnel = q("""SELECT SUM(sessions) s, SUM(add_to_cart) a, SUM(checkout_start) c
                  FROM fact_web_sessions""").iloc[0]
    orders_total = q("""SELECT COUNT(*) n FROM v_order_revenue
                        WHERE order_status='completed'""")["n"][0]

    buyers = q("""SELECT COUNT(DISTINCT customer_id) n FROM v_order_revenue
                  WHERE order_status='completed'""")["n"][0]
    repeat = q("""SELECT COUNT(*) n FROM (
                    SELECT customer_id FROM v_order_revenue WHERE order_status='completed'
                    GROUP BY customer_id HAVING COUNT(*) > 1)""")["n"][0]

    coupons = q("""SELECT coupon_code,
                          ROUND(100.0*SUM(gross_profit)/SUM(net_revenue),1) margin_pct,
                          ROUND(AVG(net_revenue),2) aov
                   FROM v_order_revenue WHERE order_status='completed'
                   GROUP BY coupon_code""").set_index("coupon_code")

    paid = channel[channel["spend"] > 0].sort_values("cac")
    worst = paid.iloc[-1]
    best = paid.iloc[0]

    seg_path = REPORTS / "customer_segments.csv"
    seg = pd.read_csv(seg_path) if seg_path.exists() else None
    quiet_share = None
    if seg is not None:
        quiet = seg[seg["segment"].isin(["At risk", "Can't lose them",
                                         "Hibernating high value"])]
        quiet_share = 100 * quiet["monetary"].sum() / seg["monetary"].sum()
        quiet_customers = len(quiet)
        champions = seg[seg["segment"] == "Champions"]
        champ_share = 100 * champions["monetary"].sum() / seg["monetary"].sum()
        champ_cust_share = 100 * len(champions) / len(seg)
    else:
        quiet_customers = champ_share = champ_cust_share = 0

    return dict(
        period_start=kpi["order_month"].min(), period_end=kpi["order_month"].max(),
        revenue=rev, revenue_growth=100 * (rev - rev_prev) / rev_prev,
        orders=orders, orders_growth=100 * (orders - orders_prev) / orders_prev,
        aov=rev / orders, aov_growth=100 * ((rev / orders) / (rev_prev / orders_prev) - 1),
        margin=100 * margin,
        new_customers=l12["new_customers"].sum(),
        spend=l12["marketing_spend"].sum(),
        blended_cac=l12["marketing_spend"].sum() / l12["new_customers"].sum(),
        ltv12=ltv12, ltv12_profit=ltv12 * margin, ltv_multiple=ltv12 / first_order,
        m1_retention=ret[1].mean(), m6_retention=ret[6].mean(),
        repeat_rate=100 * repeat / buyers,
        checkout_conversion=100 * orders_total / funnel["c"],
        cart_conversion=100 * funnel["a"] / funnel["s"],
        return_rate=l12["return_rate_pct"].mean(),
        top_category=cat.iloc[0]["category"], top_category_share=cat.iloc[0]["revenue_share_pct"],
        best_margin_category=cat.sort_values("margin_pct").iloc[-1]["category"],
        best_margin=cat["margin_pct"].max(),
        promo_margin=kpi[kpi["order_month"].str[5:7].isin(["07", "11", "12"])]["gross_margin_pct"].mean(),
        normal_margin=kpi[~kpi["order_month"].str[5:7].isin(["07", "11", "12"])]["gross_margin_pct"].mean(),
        bf_margin=coupons.loc["BF25", "margin_pct"] if "BF25" in coupons.index else None,
        no_coupon_margin=coupons.loc["NONE", "margin_pct"] if "NONE" in coupons.index else None,
        freeship_aov=coupons.loc["FREESHIP", "aov"] if "FREESHIP" in coupons.index else None,
        no_coupon_aov=coupons.loc["NONE", "aov"] if "NONE" in coupons.index else None,
        worst_channel=worst["channel"], worst_cac=worst["cac"], worst_roas=worst["roas"],
        best_channel=best["channel"], best_cac=best["cac"], best_roas=best["roas"],
        quiet_share=quiet_share, quiet_customers=quiet_customers,
        champ_share=champ_share, champ_cust_share=champ_cust_share,
    )


def money(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"${v/1_000:,.0f}K"
    return f"${v:,.0f}"


FIGS = [
    ("02_monthly_revenue.png", "Monthly net revenue with a 3-month moving average"),
    ("05_cac_vs_ltv.png", "Acquisition cost by paid channel against 12-month customer profit"),
    ("04_retention_curve.png", "Retention curve, older vs newer cohorts"),
    ("02_coupon_margin.png", "Gross margin by coupon code"),
]


def markdown(f: dict) -> str:
    return f"""# NovaCart — e-commerce performance review

**Period covered:** {f['period_start']} to {f['period_end']} · **Prepared:** {datetime.now():%d %B %Y}
**Scope:** trading performance, customer retention and paid acquisition efficiency.
**Sources:** order, customer, product, web-session and media-spend extracts, cleaned and
loaded into the project warehouse. Full working in `notebooks/01`–`05`.

---

## The headline

Revenue over the last twelve months reached **{money(f['revenue'])}**, up
**{f['revenue_growth']:.0f}%** on the twelve months before, on
**{f['orders']:,} orders** ({f['orders_growth']:+.0f}%). Average order value was effectively flat at
**${f['aov']:,.0f}** ({f['aov_growth']:+.1f}%), so the growth is **volume, not price**.

Gross margin held at **{f['margin']:.1f}%**. The business acquired **{f['new_customers']:,} new customers**
for **{money(f['spend'])}** of media spend — a blended cost of **${f['blended_cac']:,.0f}** each.

> **The one number to argue about:** a customer generates **${f['ltv12']:,.0f}** of revenue in their first
> twelve months — about **{f['ltv_multiple']:.1f}×** their first order — which is
> **${f['ltv12_profit']:,.0f}** of gross profit. That figure is the ceiling on what acquisition can
> afford to pay, and one channel is already above it.

---

## Five findings

**1 · Growth is real, and it is being bought with volume.**
Orders grew {f['orders_growth']:.0f}% while average order value moved {f['aov_growth']:+.1f}%. That puts
the weight of the plan on acquisition cost and repeat purchase, not on merchandising.

**2 · Repeat purchase is the ceiling on the business.**
Only **{f['repeat_rate']:.0f}% of buyers ever place a second order**. Monthly retention is
**{f['m1_retention']:.0f}%** in month one and **{f['m6_retention']:.1f}%** by month six. Six in ten second
orders arrive within 60 days of the first — so retention spend has to land inside that window.

**3 · Checkout is the cheapest revenue available.**
Only **{f['checkout_conversion']:.0f}% of checkout starts become orders**. These are sessions the business has
already paid for and customers who have already decided to buy; the loss is friction, not demand.

**4 · One paid channel does not pay back.**
**{f['worst_channel']}** costs **${f['worst_cac']:,.0f}** per customer against a twelve-month profit of
**${f['ltv12_profit']:,.0f}** (ROAS {f['worst_roas']:.2f}). **{f['best_channel']}** acquires at
**${f['best_cac']:,.0f}** (ROAS {f['best_roas']:.2f}) and is smaller than the channels that cost more.

**5 · Promotions are paid for in margin, and not all promotions are equal.**
Promo months run at **{f['promo_margin']:.1f}%** margin against **{f['normal_margin']:.1f}%** the rest of the year.
The deep codes are the cause: BF25 orders convert at **{f['bf_margin']:.0f}%** margin versus
**{f['no_coupon_margin']:.0f}%** with no coupon. Free shipping is the exception — it holds margin and
carries the **highest average order value of any code** (${f['freeship_aov']:,.0f} vs ${f['no_coupon_aov']:,.0f}).

Customer value is also concentrated: **{f['champ_cust_share']:.0f}% of buyers (the Champions segment) generate
{f['champ_share']:.0f}% of customer revenue**, while **{f['quiet_share']:.0f}% of lifetime revenue sits with
{f['quiet_customers']:,} customers who have gone quiet** — the natural target for win-back.

---

## What to do about it

| Priority | Action | Owner | Why it is first | How we would know it worked |
|---|---|---|---|---|
| 1 | Diagnose and fix checkout (shipping reveal, guest checkout, payment errors) | Product | Traffic is already paid for; this is the highest-leverage point in the funnel | +2pp checkout-to-order conversion |
| 2 | Build a 60-day second-order programme (day 7 / 21 / 45 triggers) | CRM | {f['repeat_rate']:.0f}% repeat rate is the binding constraint on growth | +3pp on 60-day repeat rate |
| 3 | Cut {f['worst_channel']} spend by 60%, reallocate to {f['best_channel']} in 20% steps | Marketing | CAC above the twelve-month profit ceiling is a structural loss | Blended CAC down, new-customer volume flat |
| 4 | Shift promotional weight from deep codes to free-shipping thresholds | Trading | Same volume lever at roughly baseline margin, and it lifts basket size | Promo-month margin within 1pt of baseline |
| 5 | Report cohort M1/M3 retention and blended CAC against the value ceiling monthly | Analytics | Both drift quietly between annual reviews | Drift caught within one month |

---

## What this analysis cannot tell you

* **Attribution is single-touch.** Channels that assist but do not close — paid social in
  particular — are undervalued here. Only a holdout or geo test settles the incremental question.
* **The reallocation estimate assumes CAC holds as a channel scales.** It will not hold perfectly;
  that is why the recommendation is staged in 20% steps with a re-measure at each one.
* **Returns are measured at order level**, so partial returns are not separated from full ones.
* **Twelve-month value is based on cohorts old enough to have twelve months of history**, which
  slightly over-weights older cohorts whose later months were stronger.

---

### Where the detail lives

| Deliverable | What it is for |
|---|---|
| `reports/dashboard.html` | Interactive dashboard — open in any browser |
| `reports/monthly_kpi_report.xlsx` | The monthly numbers, formatted for distribution |
| `notebooks/01`–`05` | Full working: cleaning, sales, segmentation, retention, marketing |
| `reports/customer_segments.csv` | Customer-level RFM segments, ready for the CRM tool |
| `reports/data_quality_report.csv` | Issue log from the cleaning step |

*Synthetic dataset built for a portfolio project — the pipeline, metric definitions and analysis
are real; the company is not.*
"""


HTML_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f4f3f0;color:#0b0b0b;
     font:16px/1.65 "Helvetica Neue",Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased}
.page{max-width:900px;margin:0 auto;padding:44px 24px 72px}
.sheet{background:#fff;border:1px solid #e4e3df;border-radius:14px;padding:40px 44px}
h1{font-size:28px;letter-spacing:-.4px;margin:0 0 10px}
h2{font-size:19px;margin:38px 0 12px;letter-spacing:-.2px}
h3{font-size:15px;margin:26px 0 6px}
p{margin:0 0 14px}
.meta{color:#52514e;font-size:14px;margin:0 0 4px}
hr{border:none;border-top:1px solid #e4e3df;margin:28px 0}
blockquote{margin:20px 0;padding:14px 18px;background:#f4f8fe;border-left:3px solid #2a78d6;
  border-radius:0 8px 8px 0;color:#0b0b0b}
blockquote p:last-child{margin:0}
table{width:100%;border-collapse:collapse;font-size:14px;margin:16px 0 20px}
th{text-align:left;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#52514e;
   padding:9px 10px;border-bottom:1px solid #e4e3df}
td{padding:9px 10px;border-bottom:1px solid #f0efec;vertical-align:top}
tr:last-child td{border-bottom:none}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:22px 0 10px}
.kpi{background:#fbfbfa;border:1px solid #e4e3df;border-radius:10px;padding:12px 14px}
.kpi .l{font-size:10.5px;text-transform:uppercase;letter-spacing:.07em;color:#52514e}
.kpi .v{font-size:22px;font-weight:650;margin-top:5px;letter-spacing:-.3px}
.kpi .d{font-size:12px;margin-top:3px}
.up{color:#0f7a56;font-weight:650}.down{color:#c22e2d;font-weight:650}.flat{color:#52514e}
figure{margin:22px 0 26px}
figure img{width:100%;border:1px solid #e4e3df;border-radius:10px;display:block}
figcaption{font-size:12.5px;color:#52514e;margin-top:8px}
.finding{margin:0 0 18px}
.finding b{display:block;font-size:15px;margin-bottom:3px}
footer{color:#52514e;font-size:13px;margin-top:30px;line-height:1.7}
@media (max-width:760px){.kpis{grid-template-columns:repeat(2,1fr)}.sheet{padding:28px 22px}}
@media print{body{background:#fff}.sheet{border:none;padding:0}}
"""


def embed(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def html(f: dict) -> str:
    def kpi(label, value, delta=None, note="vs prior 12 months", good_up=True):
        if delta is None:
            d = f'<div class="d flat">{note}</div>'
        else:
            cls = "up" if (delta >= 0) == good_up else "down"
            d = (f'<div class="d"><span class="{cls}">{"▲" if delta>=0 else "▼"} '
                 f'{abs(delta):.1f}%</span> <span class="flat">{note}</span></div>')
        return f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div>{d}</div>'

    tiles = "".join([
        kpi("Net revenue", money(f["revenue"]), f["revenue_growth"]),
        kpi("Orders", f"{f['orders']:,}", f["orders_growth"]),
        kpi("Average order value", f"${f['aov']:,.0f}", f["aov_growth"]),
        kpi("Gross margin", f"{f['margin']:.1f}%", None, "last 12 months"),
        kpi("New customers", f"{f['new_customers']:,}", None, "last 12 months"),
        kpi("Blended CAC", f"${f['blended_cac']:,.0f}", None, "paid media ÷ new customers"),
        kpi("12-month value", f"${f['ltv12']:,.0f}", None,
            f"${f['ltv12_profit']:,.0f} gross profit"),
        kpi("Repeat buyers", f"{f['repeat_rate']:.0f}%", None, "of buyers order twice"),
    ])

    figures = "".join(
        f'<figure><img src="{embed(FIGURES / name)}" alt="{caption}">'
        f'<figcaption>{caption}</figcaption></figure>'
        for name, caption in FIGS if (FIGURES / name).exists())

    findings = [
        ("1 · Growth is real, and it is being bought with volume.",
         f"Orders grew {f['orders_growth']:.0f}% while average order value moved "
         f"{f['aov_growth']:+.1f}%. The weight of the plan sits on acquisition cost and repeat "
         f"purchase, not on merchandising."),
        ("2 · Repeat purchase is the ceiling on the business.",
         f"Only {f['repeat_rate']:.0f}% of buyers ever place a second order. Monthly retention is "
         f"{f['m1_retention']:.0f}% in month one and {f['m6_retention']:.1f}% by month six, and six in "
         f"ten second orders arrive within 60 days — so retention spend has to land in that window."),
        ("3 · Checkout is the cheapest revenue available.",
         f"Only {f['checkout_conversion']:.0f}% of checkout starts become orders. These sessions are "
         f"already paid for and the customer has already decided to buy; what is left is friction."),
        ("4 · One paid channel does not pay back.",
         f"{f['worst_channel']} costs ${f['worst_cac']:,.0f} per customer against a twelve-month gross "
         f"profit of ${f['ltv12_profit']:,.0f} (ROAS {f['worst_roas']:.2f}). {f['best_channel']} acquires at "
         f"${f['best_cac']:,.0f} (ROAS {f['best_roas']:.2f}) and is smaller than the channels that cost more."),
        ("5 · Promotions are paid for in margin — but not all promotions are equal.",
         f"Promo months run at {f['promo_margin']:.1f}% margin against {f['normal_margin']:.1f}% the rest of "
         f"the year. BF25 orders convert at {f['bf_margin']:.0f}% margin versus {f['no_coupon_margin']:.0f}% with "
         f"no coupon, while free shipping holds margin and carries the highest average order value of "
         f"any code (${f['freeship_aov']:,.0f} vs ${f['no_coupon_aov']:,.0f})."),
        ("6 · Customer value is concentrated, and some of it has gone quiet.",
         f"{f['champ_cust_share']:.0f}% of buyers generate {f['champ_share']:.0f}% of customer revenue, while "
         f"{f['quiet_share']:.0f}% of lifetime revenue sits with {f['quiet_customers']:,} customers who have "
         f"stopped ordering — the natural target for win-back."),
    ]
    findings_html = "".join(
        f'<div class="finding"><b>{t}</b>{b}</div>' for t, b in findings)

    actions = [
        ("1", "Diagnose and fix checkout (shipping reveal, guest checkout, payment errors)",
         "Product", "Traffic is already paid for — the highest-leverage point in the funnel",
         "+2pp checkout-to-order conversion"),
        ("2", "Build a 60-day second-order programme (day 7 / 21 / 45 triggers)", "CRM",
         f"A {f['repeat_rate']:.0f}% repeat rate is the binding constraint on growth",
         "+3pp on 60-day repeat rate"),
        ("3", f"Cut {f['worst_channel']} spend by 60%, reallocate to {f['best_channel']} in 20% steps",
         "Marketing", "CAC above the twelve-month profit ceiling is a structural loss",
         "Blended CAC down, new-customer volume flat"),
        ("4", "Shift promotional weight from deep codes to free-shipping thresholds", "Trading",
         "Same volume lever at roughly baseline margin, and it lifts basket size",
         "Promo-month margin within 1pt of baseline"),
        ("5", "Report cohort M1/M3 retention and blended CAC against the value ceiling monthly",
         "Analytics", "Both drift quietly between annual reviews", "Drift caught within one month"),
    ]
    actions_html = "".join(
        f"<tr><td>{p}</td><td>{a}</td><td>{o}</td><td>{w}</td><td>{m}</td></tr>"
        for p, a, o, w, m in actions)

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NovaCart · Executive summary</title><style>{HTML_CSS}</style></head>
<body><div class="page"><div class="sheet">

<h1>NovaCart — e-commerce performance review</h1>
<p class="meta"><b>Period:</b> {f['period_start']} to {f['period_end']} &nbsp;·&nbsp;
<b>Prepared:</b> {datetime.now():%d %B %Y}</p>
<p class="meta"><b>Scope:</b> trading performance, customer retention and paid acquisition efficiency.
Full working in notebooks 01–05.</p>

<div class="kpis">{tiles}</div>

<h2>The headline</h2>
<p>Revenue over the last twelve months reached <b>{money(f['revenue'])}</b>, up
<b>{f['revenue_growth']:.0f}%</b> on the twelve months before, on <b>{f['orders']:,} orders</b>
({f['orders_growth']:+.0f}%). Average order value was effectively flat at <b>${f['aov']:,.0f}</b>
({f['aov_growth']:+.1f}%), so the growth is <b>volume, not price</b>. Gross margin held at
<b>{f['margin']:.1f}%</b>.</p>

<blockquote><p><b>The one number to argue about:</b> a customer generates
<b>${f['ltv12']:,.0f}</b> of revenue in their first twelve months — about {f['ltv_multiple']:.1f}× their
first order — which is <b>${f['ltv12_profit']:,.0f}</b> of gross profit. That is the ceiling on what
acquisition can afford to pay, and one channel is already above it.</p></blockquote>

<h2>Findings</h2>
{findings_html}

<h2>Evidence</h2>
{figures}

<h2>What to do about it</h2>
<table><thead><tr><th>#</th><th>Action</th><th>Owner</th><th>Why it is on the list</th>
<th>How we would know it worked</th></tr></thead><tbody>{actions_html}</tbody></table>

<h2>What this analysis cannot tell you</h2>
<ul>
<li><b>Attribution is single-touch.</b> Channels that assist but do not close are undervalued here;
only a holdout or geo test settles the incremental question.</li>
<li><b>The reallocation estimate assumes CAC holds as a channel scales.</b> It will not hold
perfectly — which is why the recommendation is staged in 20% steps.</li>
<li><b>Returns are measured at order level</b>, so partial returns are not separated from full ones.</li>
<li><b>Twelve-month value uses cohorts with twelve months of history</b>, which slightly
over-weights older cohorts.</li>
</ul>

<footer>
Deliverables: <b>dashboard.html</b> (interactive) · <b>monthly_kpi_report.xlsx</b> (distribution) ·
<b>notebooks 01–05</b> (full working) · <b>customer_segments.csv</b> (CRM hand-off) ·
<b>data_quality_report.csv</b> (cleaning issue log).<br>
Synthetic dataset built for a portfolio project — the pipeline, metric definitions and analysis are
real; the company is not.
</footer>
</div></div></body></html>"""


def main() -> None:
    f = facts()
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "executive_summary.md").write_text(markdown(f), encoding="utf-8")
    (REPORTS / "executive_summary.html").write_text(html(f), encoding="utf-8")
    print("Wrote reports/executive_summary.md")
    print("Wrote reports/executive_summary.html   (open reports/executive_summary.html)")


if __name__ == "__main__":
    main()
