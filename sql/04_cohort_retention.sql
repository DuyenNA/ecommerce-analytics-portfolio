-- Q: Of the customers acquired in month X, how many came back to buy in the
--    months that followed? (monthly acquisition cohorts, order-based retention)
WITH orders AS (
    SELECT o.customer_id,
           f.cohort_month,
           o.order_month,
           -- whole months between the cohort month and the activity month
           (CAST(SUBSTR(o.order_month, 1, 4) AS INT) - CAST(SUBSTR(f.cohort_month, 1, 4) AS INT)) * 12
         + (CAST(SUBSTR(o.order_month, 6, 2) AS INT) - CAST(SUBSTR(f.cohort_month, 6, 2) AS INT)) AS month_index,
           o.net_revenue
    FROM v_order_revenue o
    JOIN v_customer_first_order f ON f.customer_id = o.customer_id
    WHERE o.order_status = 'completed'
),
cohort_size AS (
    SELECT cohort_month, COUNT(DISTINCT customer_id) AS cohort_customers
    FROM orders WHERE month_index = 0 GROUP BY cohort_month
)
SELECT o.cohort_month,
       s.cohort_customers,
       o.month_index,
       COUNT(DISTINCT o.customer_id)                                              AS active_customers,
       ROUND(100.0 * COUNT(DISTINCT o.customer_id) / s.cohort_customers, 1)       AS retention_pct,
       ROUND(SUM(o.net_revenue), 2)                                               AS revenue,
       ROUND(SUM(o.net_revenue) / s.cohort_customers, 2)                          AS revenue_per_cohort_customer
FROM orders o
JOIN cohort_size s ON s.cohort_month = o.cohort_month
GROUP BY o.cohort_month, o.month_index, s.cohort_customers
ORDER BY o.cohort_month, o.month_index;
