-- Q: What share of each month's revenue comes from returning customers, and
--    how quickly do first-time buyers come back for a second order?
SELECT order_month,
       ROUND(SUM(CASE WHEN customer_type = 'New'       THEN net_revenue ELSE 0 END), 2) AS new_revenue,
       ROUND(SUM(CASE WHEN customer_type = 'Returning' THEN net_revenue ELSE 0 END), 2) AS returning_revenue,
       ROUND(100.0 * SUM(CASE WHEN customer_type = 'Returning' THEN net_revenue ELSE 0 END)
             / SUM(net_revenue), 1)                                                     AS returning_revenue_share_pct,
       SUM(CASE WHEN customer_type = 'New'       THEN 1 ELSE 0 END)                     AS new_orders,
       SUM(CASE WHEN customer_type = 'Returning' THEN 1 ELSE 0 END)                     AS returning_orders
FROM v_orders_enriched
WHERE order_status = 'completed'
GROUP BY order_month
ORDER BY order_month;
