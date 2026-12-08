-- Q: How concentrated is revenue across the catalogue? (Pareto / ABC view)
WITH product_rev AS (
    SELECT product_id, product_name, category,
           ROUND(SUM(item_revenue), 2) AS revenue,
           SUM(quantity)               AS units
    FROM v_item_sales
    WHERE order_status = 'completed'
    GROUP BY product_id, product_name, category
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (ORDER BY revenue DESC)                 AS revenue_rank,
           SUM(revenue) OVER (ORDER BY revenue DESC
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_revenue,
           SUM(revenue) OVER ()                                      AS total_revenue
    FROM product_rev
)
SELECT revenue_rank, product_id, product_name, category, units, revenue,
       ROUND(100.0 * running_revenue / total_revenue, 1) AS cumulative_revenue_pct,
       CASE WHEN 100.0 * running_revenue / total_revenue <= 50 THEN 'A'
            WHEN 100.0 * running_revenue / total_revenue <= 80 THEN 'B'
            ELSE 'C' END                                  AS abc_class
FROM ranked
ORDER BY revenue_rank;
