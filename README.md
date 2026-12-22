# E-commerce Business Intelligence and Customer Analytics
Uses **synthetic data**, so findings demonstrate the method, not a real business.

## Run (Python 3.9+, Node 18+)
    pip install -r requirements.txt
    python python/generate_data.py
    python python/analytics.py
    node dashboard/server.js        # http://localhost:3000

SQL (PostgreSQL): `createdb ecom && psql -d ecom -f sql/schema.sql && psql -d ecom -f sql/analysis.sql`
Power BI: see powerbi/README.md.

## Methods
- RFM quintiles with named segments, cross-checked with KMeans (cluster column).
- Churn = no order in 90 days. Logistic regression trained on pre-cutoff features only.
- Cohorts by first purchase month.
- ABC product classes by cumulative revenue.
- Ridge forecast (trend + month), compared with a last-value baseline.

## Limits to mention in interviews
Only one churn time window and one forecast holdout; 24 months is little data for seasonality.
