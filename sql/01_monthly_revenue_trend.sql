-- Q: How did revenue, orders and AOV move month over month, and where did we
--    grow or slip versus the same month last year?
SELECT
    k.*,
    ROUND(100.0 * (k.net_revenue - LAG(k.net_revenue) OVER (ORDER BY k.order_month))
          / LAG(k.net_revenue) OVER (ORDER BY k.order_month), 1)        AS mom_growth_pct,
    ROUND(100.0 * (k.net_revenue - LAG(k.net_revenue, 12) OVER (ORDER BY k.order_month))
          / LAG(k.net_revenue, 12) OVER (ORDER BY k.order_month), 1)    AS yoy_growth_pct
FROM v_monthly_kpi k
ORDER BY k.order_month;
