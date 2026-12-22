-- 1. Monthly revenue with month-over-month growth
WITH m AS (SELECT date_trunc('month', order_date)::date AS month,
  SUM(quantity*unit_price) AS revenue FROM transactions GROUP BY 1)
SELECT month, revenue,
  ROUND(100*(revenue / NULLIF(LAG(revenue) OVER (ORDER BY month),0) - 1),1) AS mom_pct
FROM m ORDER BY month;

-- 2. RFM scores
WITH c AS (SELECT customer_id,
  (SELECT MAX(order_date)+1 FROM transactions) - MAX(order_date) AS recency,
  COUNT(DISTINCT order_id) AS frequency, SUM(quantity*unit_price) AS monetary
  FROM transactions GROUP BY customer_id)
SELECT *, NTILE(5) OVER (ORDER BY recency DESC) AS r,
  NTILE(5) OVER (ORDER BY frequency) AS f,
  NTILE(5) OVER (ORDER BY monetary) AS m FROM c;

-- 3. Cohort retention
WITH a AS (SELECT DISTINCT customer_id, date_trunc('month', order_date) AS month FROM transactions),
b AS (SELECT *, MIN(month) OVER (PARTITION BY customer_id) AS cohort FROM a),
n AS (SELECT cohort,
  (EXTRACT(YEAR FROM age(month,cohort))*12 + EXTRACT(MONTH FROM age(month,cohort)))::int AS month_no,
  COUNT(*) AS active FROM b GROUP BY 1,2)
SELECT cohort::date, month_no, active,
  ROUND(100.0*active / FIRST_VALUE(active) OVER (PARTITION BY cohort ORDER BY month_no),1) AS retention_pct
FROM n ORDER BY 1,2;

-- 4. 90-day churn rate by country
WITH c AS (SELECT customer_id, MIN(country) AS country, MAX(order_date) AS last_order
  FROM transactions GROUP BY 1)
SELECT country, ROUND(100.0*AVG((last_order <
  (SELECT MAX(order_date)-89 FROM transactions))::int),1) AS churn_pct
FROM c GROUP BY 1 ORDER BY 2 DESC;

-- 5. Top 3 products per category
SELECT * FROM (SELECT category, product, SUM(quantity*unit_price) AS revenue,
  RANK() OVER (PARTITION BY category ORDER BY SUM(quantity*unit_price) DESC) AS rnk
  FROM transactions GROUP BY 1,2) t WHERE rnk <= 3;
