# NovaCart — e-commerce performance review

**Period covered:** 2024-01 to 2026-09 · **Prepared:** 08 December 2026
**Scope:** trading performance, customer retention and paid acquisition efficiency.
**Sources:** order, customer, product, web-session and media-spend extracts, cleaned and
loaded into the project warehouse. Full working in `notebooks/01`–`05`.

---

## The headline

Revenue over the last twelve months reached **$2.14M**, up
**55%** on the twelve months before, on
**11,904 orders** (+52%). Average order value was effectively flat at
**$180** (+1.3%), so the growth is **volume, not price**.

Gross margin held at **30.3%**. The business acquired **6,214 new customers**
for **$314K** of media spend — a blended cost of **$51** each.

> **The one number to argue about:** a customer generates **$337** of revenue in their first
> twelve months — about **1.8×** their first order — which is
> **$102** of gross profit. That figure is the ceiling on what acquisition can
> afford to pay, and one channel is already above it.

---

## Five findings

**1 · Growth is real, and it is being bought with volume.**
Orders grew 52% while average order value moved +1.3%. That puts
the weight of the plan on acquisition cost and repeat purchase, not on merchandising.

**2 · Repeat purchase is the ceiling on the business.**
Only **39% of buyers ever place a second order**. Monthly retention is
**14%** in month one and **5.5%** by month six. Six in ten second
orders arrive within 60 days of the first — so retention spend has to land inside that window.

**3 · Checkout is the cheapest revenue available.**
Only **21% of checkout starts become orders**. These are sessions the business has
already paid for and customers who have already decided to buy; the loss is friction, not demand.

**4 · One paid channel does not pay back.**
**Influencer** costs **$153** per customer against a twelve-month profit of
**$102** (ROAS 1.00). **Affiliate** acquires at
**$57** (ROAS 4.64) and is smaller than the channels that cost more.

**5 · Promotions are paid for in margin, and not all promotions are equal.**
Promo months run at **27.3%** margin against **31.6%** the rest of the year.
The deep codes are the cause: BF25 orders convert at **10%** margin versus
**33%** with no coupon. Free shipping is the exception — it holds margin and
carries the **highest average order value of any code** ($193 vs $187).

Customer value is also concentrated: **5% of buyers (the Champions segment) generate
18% of customer revenue**, while **23% of lifetime revenue sits with
2,914 customers who have gone quiet** — the natural target for win-back.

---

## What to do about it

| Priority | Action | Owner | Why it is first | How we would know it worked |
|---|---|---|---|---|
| 1 | Diagnose and fix checkout (shipping reveal, guest checkout, payment errors) | Product | Traffic is already paid for; this is the highest-leverage point in the funnel | +2pp checkout-to-order conversion |
| 2 | Build a 60-day second-order programme (day 7 / 21 / 45 triggers) | CRM | 39% repeat rate is the binding constraint on growth | +3pp on 60-day repeat rate |
| 3 | Cut Influencer spend by 60%, reallocate to Affiliate in 20% steps | Marketing | CAC above the twelve-month profit ceiling is a structural loss | Blended CAC down, new-customer volume flat |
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
