-- Q: For every customer, the three inputs of an RFM segmentation.
--    Recency is measured against the last order date in the dataset.
WITH asof AS (
    SELECT MAX(order_date) AS snapshot_date FROM v_order_revenue WHERE order_status = 'completed'
)
SELECT r.customer_id,
       c.acquisition_channel,
       c.country,
       MIN(r.order_date)                                             AS first_order_date,
       MAX(r.order_date)                                             AS last_order_date,
       CAST(JULIANDAY((SELECT snapshot_date FROM asof)) - JULIANDAY(MAX(r.order_date)) AS INT) AS recency_days,
       COUNT(*)                                                      AS frequency,
       ROUND(SUM(r.net_revenue), 2)                                  AS monetary,
       ROUND(AVG(r.net_revenue), 2)                                  AS avg_order_value,
       ROUND(SUM(r.gross_profit), 2)                                 AS lifetime_profit
FROM v_order_revenue r
JOIN dim_customers c ON c.customer_id = r.customer_id
WHERE r.order_status = 'completed'
GROUP BY r.customer_id, c.acquisition_channel, c.country;
