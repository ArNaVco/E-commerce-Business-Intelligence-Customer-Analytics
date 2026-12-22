-- PostgreSQL. From the project root: psql -d ecom -f sql/schema.sql
DROP TABLE IF EXISTS transactions;
CREATE TABLE transactions (
  order_id INT, customer_id INT, order_date DATE, country TEXT, category TEXT,
  product TEXT, quantity INT CHECK (quantity > 0),
  unit_price NUMERIC(10,2), unit_cost NUMERIC(10,2));
\copy transactions FROM 'data/transactions.csv' CSV HEADER
CREATE INDEX ON transactions (customer_id, order_date);
