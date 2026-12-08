-- ===========================================================================
-- NovaCart analytics layer
-- One place where the business definitions live, so every notebook, the
-- dashboard and the Excel report compute the same numbers.
--
-- Revenue rules used throughout the project:
--   gross_revenue = SUM(quantity * unit_price)           (merchandise value)
--   net_revenue   = gross_revenue - order discount        (what we recognise)
--   gross_profit  = net_revenue - COGS                    (product margin)
--   Only orders with status 'completed' count as revenue.
--   'returned' orders are tracked separately as the return rate.
--   'cancelled' orders never shipped and are excluded from everything.
--   Shipping fee is a pass-through cost and is excluded from revenue.
-- ===========================================================================

DROP VIEW IF EXISTS v_order_revenue;
CREATE VIEW v_order_revenue AS
SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    o.order_month,
    o.order_status,
    o.order_channel,
    o.device,
    o.country,
    o.city,
    o.payment_method,
    o.coupon_code,
    i.n_items,
    i.units,
    i.gross_revenue,
    o.discount_amount,
    ROUND(i.gross_revenue - o.discount_amount, 2)            AS net_revenue,
    i.cogs,
    ROUND(i.gross_revenue - o.discount_amount - i.cogs, 2)   AS gross_profit,
    o.shipping_fee
FROM fact_orders o
JOIN (
    SELECT order_id,
           COUNT(*)                            AS n_items,
           SUM(quantity)                       AS units,
           ROUND(SUM(quantity * unit_price), 2) AS gross_revenue,
           ROUND(SUM(quantity * unit_cost), 2)  AS cogs
    FROM fact_order_items
    GROUP BY order_id
) i ON i.order_id = o.order_id;

-- First purchase per customer: the anchor for cohorts and for new vs returning
DROP VIEW IF EXISTS v_customer_first_order;
CREATE VIEW v_customer_first_order AS
SELECT customer_id,
       MIN(order_date)                 AS first_order_date,
       SUBSTR(MIN(order_date), 1, 7)   AS cohort_month
FROM v_order_revenue
WHERE order_status = 'completed'
GROUP BY customer_id;

-- Order grain, enriched with customer context + new/returning flag
DROP VIEW IF EXISTS v_orders_enriched;
CREATE VIEW v_orders_enriched AS
SELECT r.*,
       c.acquisition_channel,
       c.country           AS customer_country,
       c.signup_date,
       c.age_band,
       c.gender,
       f.first_order_date,
       f.cohort_month,
       CASE WHEN r.order_date = f.first_order_date THEN 'New' ELSE 'Returning' END AS customer_type
FROM v_order_revenue r
LEFT JOIN dim_customers c        ON c.customer_id = r.customer_id
LEFT JOIN v_customer_first_order f ON f.customer_id = r.customer_id;

-- Daily sales, used by the trend charts
DROP VIEW IF EXISTS v_daily_sales;
CREATE VIEW v_daily_sales AS
SELECT order_date,
       COUNT(*)                                   AS orders,
       COUNT(DISTINCT customer_id)                AS customers,
       ROUND(SUM(net_revenue), 2)                 AS net_revenue,
       ROUND(SUM(gross_profit), 2)                AS gross_profit,
       SUM(units)                                 AS units
FROM v_order_revenue
WHERE order_status = 'completed'
GROUP BY order_date;

-- The monthly KPI table the business actually reviews
DROP VIEW IF EXISTS v_monthly_kpi;
CREATE VIEW v_monthly_kpi AS
WITH sold AS (
    SELECT order_month,
           COUNT(*)                    AS orders,
           COUNT(DISTINCT customer_id) AS active_customers,
           SUM(units)                  AS units,
           ROUND(SUM(net_revenue), 2)  AS net_revenue,
           ROUND(SUM(discount_amount), 2) AS discount,
           ROUND(SUM(gross_profit), 2) AS gross_profit
    FROM v_order_revenue
    WHERE order_status = 'completed'
    GROUP BY order_month
),
placed AS (
    SELECT order_month,
           COUNT(*)                                                           AS orders_placed,
           SUM(CASE WHEN order_status = 'returned'  THEN 1 ELSE 0 END)        AS returned_orders,
           SUM(CASE WHEN order_status = 'cancelled' THEN 1 ELSE 0 END)        AS cancelled_orders
    FROM v_order_revenue
    GROUP BY order_month
),
newcust AS (
    SELECT SUBSTR(first_order_date, 1, 7) AS order_month,
           COUNT(*)                       AS new_customers
    FROM v_customer_first_order
    GROUP BY 1
),
spend AS (
    SELECT SUBSTR(spend_date, 1, 7) AS order_month,
           ROUND(SUM(spend), 2)     AS marketing_spend
    FROM fact_marketing_spend
    GROUP BY 1
)
SELECT s.order_month,
       s.orders,
       s.active_customers,
       COALESCE(n.new_customers, 0)                                   AS new_customers,
       s.active_customers - COALESCE(n.new_customers, 0)              AS returning_customers,
       s.units,
       s.net_revenue,
       s.discount,
       s.gross_profit,
       ROUND(s.net_revenue / s.orders, 2)                             AS aov,
       ROUND(1.0 * s.units / s.orders, 2)                             AS units_per_order,
       ROUND(100.0 * s.gross_profit / s.net_revenue, 2)               AS gross_margin_pct,
       ROUND(100.0 * p.returned_orders / p.orders_placed, 2)          AS return_rate_pct,
       ROUND(100.0 * p.cancelled_orders / p.orders_placed, 2)         AS cancel_rate_pct,
       COALESCE(m.marketing_spend, 0)                                 AS marketing_spend,
       ROUND(COALESCE(m.marketing_spend, 0) / NULLIF(n.new_customers, 0), 2) AS cac,
       ROUND(s.net_revenue / NULLIF(m.marketing_spend, 0), 2)         AS roas
FROM sold s
LEFT JOIN placed  p ON p.order_month = s.order_month
LEFT JOIN newcust n ON n.order_month = s.order_month
LEFT JOIN spend   m ON m.order_month = s.order_month
ORDER BY s.order_month;

-- Product / category grain
DROP VIEW IF EXISTS v_item_sales;
CREATE VIEW v_item_sales AS
SELECT i.order_item_id,
       i.order_id,
       o.order_date,
       o.order_month,
       o.order_status,
       o.customer_id,
       i.product_id,
       p.product_name,
       p.category,
       p.subcategory,
       p.brand,
       i.quantity,
       i.unit_price,
       i.unit_cost,
       ROUND(i.quantity * i.unit_price, 2)                    AS item_revenue,
       ROUND(i.quantity * (i.unit_price - i.unit_cost), 2)    AS item_profit
FROM fact_order_items i
JOIN fact_orders  o ON o.order_id   = i.order_id
JOIN dim_products p ON p.product_id = i.product_id;

DROP VIEW IF EXISTS v_category_performance;
CREATE VIEW v_category_performance AS
SELECT category,
       order_month,
       COUNT(DISTINCT order_id)          AS orders,
       SUM(quantity)                     AS units,
       ROUND(SUM(item_revenue), 2)       AS revenue,
       ROUND(SUM(item_profit), 2)        AS profit,
       ROUND(100.0 * SUM(item_profit) / NULLIF(SUM(item_revenue), 0), 2) AS margin_pct
FROM v_item_sales
WHERE order_status = 'completed'
GROUP BY category, order_month;

-- Marketing funnel + paid efficiency, by channel and month
DROP VIEW IF EXISTS v_channel_monthly;
CREATE VIEW v_channel_monthly AS
WITH traffic AS (
    SELECT SUBSTR(session_date, 1, 7) AS month,
           channel,
           SUM(sessions)       AS sessions,
           SUM(product_views)  AS product_views,
           SUM(add_to_cart)    AS add_to_cart,
           SUM(checkout_start) AS checkout_start
    FROM fact_web_sessions
    GROUP BY 1, 2
),
sales AS (
    SELECT order_month AS month,
           order_channel AS channel,
           COUNT(*)                       AS orders,
           ROUND(SUM(net_revenue), 2)     AS net_revenue,
           ROUND(SUM(gross_profit), 2)    AS gross_profit
    FROM v_order_revenue
    WHERE order_status = 'completed'
    GROUP BY 1, 2
),
acq AS (
    SELECT SUBSTR(f.first_order_date, 1, 7) AS month,
           c.acquisition_channel            AS channel,
           COUNT(*)                         AS new_customers
    FROM v_customer_first_order f
    JOIN dim_customers c ON c.customer_id = f.customer_id
    GROUP BY 1, 2
),
cost AS (
    SELECT SUBSTR(spend_date, 1, 7) AS month,
           channel,
           ROUND(SUM(spend), 2) AS spend,
           SUM(clicks)          AS clicks,
           SUM(impressions)     AS impressions
    FROM fact_marketing_spend
    GROUP BY 1, 2
)
SELECT t.month,
       t.channel,
       t.sessions,
       t.product_views,
       t.add_to_cart,
       t.checkout_start,
       COALESCE(s.orders, 0)        AS orders,
       COALESCE(s.net_revenue, 0)   AS net_revenue,
       COALESCE(s.gross_profit, 0)  AS gross_profit,
       COALESCE(a.new_customers, 0) AS new_customers,
       COALESCE(c.spend, 0)         AS spend,
       COALESCE(c.clicks, 0)        AS clicks,
       ROUND(100.0 * COALESCE(s.orders, 0) / NULLIF(t.sessions, 0), 2)      AS conversion_rate_pct,
       ROUND(COALESCE(s.net_revenue, 0) / NULLIF(t.sessions, 0), 2)         AS revenue_per_session,
       ROUND(COALESCE(c.spend, 0) / NULLIF(a.new_customers, 0), 2)          AS cac,
       ROUND(COALESCE(s.net_revenue, 0) / NULLIF(c.spend, 0), 2)            AS roas
FROM traffic t
LEFT JOIN sales s ON s.month = t.month AND s.channel = t.channel
LEFT JOIN acq   a ON a.month = t.month AND a.channel = t.channel
LEFT JOIN cost  c ON c.month = t.month AND c.channel = t.channel;

-- Session funnel by device (conversion diagnostics)
DROP VIEW IF EXISTS v_funnel_device;
CREATE VIEW v_funnel_device AS
SELECT device,
       SUM(sessions)       AS sessions,
       SUM(product_views)  AS product_views,
       SUM(add_to_cart)    AS add_to_cart,
       SUM(checkout_start) AS checkout_start
FROM fact_web_sessions
GROUP BY device;
