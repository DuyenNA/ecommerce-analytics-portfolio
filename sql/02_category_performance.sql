-- Q: Which categories carry revenue, which carry profit, and how concentrated
--    is the business? (revenue share + margin, last 12 months)
WITH bounds AS (
    SELECT MAX(order_month) AS last_month FROM v_category_performance
),
last_12 AS (
    SELECT c.*
    FROM v_category_performance c, bounds b
    WHERE c.order_month > SUBSTR(DATE(b.last_month || '-01', '-12 months'), 1, 7)
)
SELECT category,
       SUM(orders)                                                  AS orders,
       SUM(units)                                                   AS units,
       ROUND(SUM(revenue), 2)                                       AS revenue,
       ROUND(SUM(profit), 2)                                        AS profit,
       ROUND(100.0 * SUM(profit) / SUM(revenue), 1)                 AS margin_pct,
       ROUND(100.0 * SUM(revenue) / (SELECT SUM(revenue) FROM last_12), 1) AS revenue_share_pct
FROM last_12
GROUP BY category
ORDER BY revenue DESC;
