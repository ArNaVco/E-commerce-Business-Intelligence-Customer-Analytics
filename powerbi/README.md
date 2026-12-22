# Power BI report
1. Get data > Text/CSV: data/transactions.csv, output/customers.csv, products.csv, forecast.csv.
2. Model view: customers[customer_id] 1-to-many transactions[customer_id]; products[product] 1-to-many transactions[product].
3. Add a date table (New table): `Calendar = CALENDAR(DATE(2024,1,1), DATE(2026,6,30))`
   Relate Calendar[Date] to transactions[order_date], and mark it as the date table.
4. Add the measures from measures.dax one at a time.
5. Pages: Sales (cards, revenue line, category bar), Customers (segment bar, churn risk table),
   Products (ABC matrix). Slicers: Calendar[Date], country, category.
