"""RFM + KMeans, trends, cohorts, churn model, product ABC, forecast."""
from pathlib import Path
import json
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

root = Path(__file__).resolve().parent.parent
out = root / "output"; out.mkdir(exist_ok=True)
df = pd.read_csv(root / "data/transactions.csv", parse_dates=["order_date"])
df["revenue"] = df.quantity * df.unit_price
df["profit"] = df.quantity * (df.unit_price - df.unit_cost)
as_of = df.order_date.max() + pd.Timedelta(days=1)

def features(d, ref):
    g = d.groupby("customer_id")
    return pd.DataFrame({
        "recency": (ref - g.order_date.max()).dt.days,
        "frequency": g.order_id.nunique(),
        "monetary": g.revenue.sum(),
        "tenure": (ref - g.order_date.min()).dt.days})

# RFM segmentation
rfm = features(df, as_of)
score = lambda s, labels: pd.qcut(s.rank(method="first"), 5, labels=labels).astype(int)
rfm["R"] = score(rfm.recency, [5, 4, 3, 2, 1])
rfm["F"] = score(rfm.frequency, [1, 2, 3, 4, 5])
rfm["M"] = score(rfm.monetary, [1, 2, 3, 4, 5])
rfm["segment"] = np.select(
    [(rfm.R >= 4) & (rfm.F >= 4), (rfm.R >= 3) & (rfm.F >= 3),
     (rfm.R >= 4), (rfm.R <= 2) & (rfm.F >= 3)],
    ["Champions", "Loyal", "New or promising", "At risk"], "Hibernating")
X = StandardScaler().fit_transform(np.log1p(rfm[["recency", "frequency", "monetary"]]))
rfm["cluster"] = KMeans(4, n_init=10, random_state=42).fit_predict(X)

# Churn: features before the cutoff, label from the 90 days after it (no leakage)
cutoff = as_of - pd.Timedelta(days=90)
past = features(df[df.order_date < cutoff], cutoff)
y = (~past.index.isin(df[df.order_date >= cutoff].customer_id)).astype(int)
Xtr, Xte, ytr, yte = train_test_split(past, y, test_size=.25, stratify=y, random_state=42)
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(Xtr, ytr)
auc = roc_auc_score(yte, model.predict_proba(Xte)[:, 1])
rfm["churn_risk"] = model.predict_proba(rfm[past.columns])[:, 1]

# Cohort retention
df["month"] = df.order_date.dt.to_period("M")
df["cohort"] = df.groupby("customer_id").month.transform("min")
df["age"] = (df.month - df.cohort).apply(lambda x: x.n)
counts = df.groupby(["cohort", "age"]).customer_id.nunique().unstack()
last = df.month.max()
for c in counts.index:
    for a in counts.columns:
        if a <= (last - c).n and pd.isna(counts.loc[c, a]): counts.loc[c, a] = 0
cohort = counts.div(counts[0], axis=0).mul(100).round(1)

# Product ABC (share of cumulative revenue)
prod = (df.groupby(["category", "product"])[["revenue", "profit", "quantity"]].sum()
        .sort_values("revenue", ascending=False).reset_index())
prior = (prod.revenue.cumsum() - prod.revenue) / prod.revenue.sum()
prod["abc"] = np.select([prior < .8, prior < .95], ["A", "B"], "C")
prod["margin_pct"] = (prod.profit / prod.revenue * 100).round(1)

# Forecast: trend + month dummies, checked on the last 6 months
monthly = df.groupby("month").revenue.sum()
def design(idx, months):
    m = pd.get_dummies(pd.Categorical(months, categories=range(1, 13))).astype(float)
    return np.column_stack([idx, m])
i = np.arange(len(monthly)); mo = monthly.index.month
fit = Ridge(alpha=1).fit(design(i[:-6], mo[:-6]), monthly[:-6])
pred = fit.predict(design(i[-6:], mo[-6:]))
mape = lambda p: float(np.mean(np.abs(monthly[-6:].values - p) / monthly[-6:].values) * 100)
full = Ridge(alpha=1).fit(design(i, mo), monthly)
future = pd.period_range(last + 1, periods=6, freq="M")
fc = full.predict(design(np.arange(len(i), len(i) + 6), future.month))

# Exports for Power BI and the dashboard
rfm.to_csv(out / "customers.csv")
prod.to_csv(out / "products.csv", index=False)
cohort.to_csv(out / "cohorts.csv")
forecast = pd.DataFrame({"month": future.astype(str), "forecast": fc.round(0)})
forecast.to_csv(out / "forecast.csv", index=False)
seg = rfm.groupby("segment").agg(customers=("R", "size"), revenue=("monetary", "sum"),
                                 risk=("churn_risk", "mean")).reset_index()
summary = {
    "segments": seg.to_dict("records"),
    "cohorts": [{"cohort": str(c), "values": [None if pd.isna(v) else v for v in r[:12]]}
                for c, r in zip(cohort.index, cohort.values.tolist())][:12],
    "forecast": forecast.to_dict("records"),
    "quality": {"churn_auc": round(float(auc), 3), "churn_rate": round(float(y.mean() * 100), 1),
                "forecast_mape": round(mape(pred), 1),
                "naive_mape": round(mape(monthly.iloc[-7]), 1)}}
(out / "summary.json").write_text(json.dumps(summary))
print(json.dumps(summary["quality"], indent=2))
