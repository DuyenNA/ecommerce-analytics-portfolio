-- Q: Which acquisition channels pay for themselves? Spend, CAC, ROAS and
--    first-order profit per channel over the last 12 months.
WITH bounds AS (SELECT MAX(month) AS last_month FROM v_channel_monthly),
last_12 AS (
    SELECT v.* FROM v_channel_monthly v, bounds b
    WHERE v.month > SUBSTR(DATE(b.last_month || '-01', '-12 months'), 1, 7)
)
SELECT channel,
       SUM(sessions)                                                AS sessions,
       SUM(orders)                                                  AS orders,
       SUM(new_customers)                                           AS new_customers,
       ROUND(SUM(spend), 2)                                         AS spend,
       ROUND(SUM(net_revenue), 2)                                   AS net_revenue,
       ROUND(SUM(gross_profit), 2)                                  AS gross_profit,
       ROUND(100.0 * SUM(orders) / NULLIF(SUM(sessions), 0), 2)     AS conversion_rate_pct,
       ROUND(SUM(spend) / NULLIF(SUM(new_customers), 0), 2)         AS cac,
       ROUND(SUM(net_revenue) / NULLIF(SUM(spend), 0), 2)           AS roas,
       ROUND(SUM(gross_profit) - SUM(spend), 2)                     AS profit_after_spend
FROM last_12
GROUP BY channel
ORDER BY net_revenue DESC;
