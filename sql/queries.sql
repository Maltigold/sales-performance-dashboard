-- Yearly sales, profit and margin
SELECT strftime('%Y', "Order Date") AS year,
       ROUND(SUM(Sales), 0)  AS sales,
       ROUND(SUM(Profit), 0) AS profit,
       ROUND(100.0 * SUM(Profit) / SUM(Sales), 1) AS margin_pct
FROM orders
GROUP BY year
ORDER BY year;

-- Margin by discount band
SELECT CASE WHEN Discount = 0 THEN '0 none'
            WHEN Discount <= 0.2 THEN '1 1-20%'
            WHEN Discount <= 0.4 THEN '2 21-40%'
            ELSE '3 over 40%' END AS discount_band,
       COUNT(*) AS order_lines,
       ROUND(100.0 * SUM(Profit) / SUM(Sales), 1) AS margin_pct
FROM orders
GROUP BY discount_band
ORDER BY discount_band;

-- Sub-categories ranked by profit, worst first (window function)
SELECT "Sub-Category" AS sub_category,
       ROUND(SUM(Profit), 0) AS profit,
       RANK() OVER (ORDER BY SUM(Profit)) AS rank_worst_first
FROM orders
GROUP BY sub_category
ORDER BY profit
LIMIT 5;

-- Return rate and manager by region
SELECT Region, Manager,
       ROUND(100.0 * AVG(Returned), 1) AS return_rate_pct
FROM orders
GROUP BY Region, Manager
ORDER BY return_rate_pct DESC;

-- Year-over-year sales growth by region in 2018 (CTE + LAG)
WITH yearly AS (
  SELECT Region, strftime('%Y', "Order Date") AS year, SUM(Sales) AS sales
  FROM orders GROUP BY Region, year
),
growth AS (
  SELECT Region, year, sales,
         LAG(sales) OVER (PARTITION BY Region ORDER BY year) AS prev_sales
  FROM yearly
)
SELECT Region, ROUND(sales, 0) AS sales_2018,
       ROUND(100.0 * (sales - prev_sales) / prev_sales, 1) AS yoy_growth_pct
FROM growth
WHERE year = '2018'
ORDER BY yoy_growth_pct DESC
