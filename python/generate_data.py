"""Creates synthetic transactions (2024-2025) in data/transactions.csv."""
from pathlib import Path
import numpy as np, pandas as pd

rng = np.random.default_rng(42)
root = Path(__file__).resolve().parent.parent
(root / "data").mkdir(exist_ok=True)
cats = {"Electronics": 90, "Home": 45, "Fashion": 35, "Beauty": 20, "Sports": 55}
start, end = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-12-31")
rows, order = [], 0
for c in range(1, 3001):
    d = start + pd.Timedelta(days=int(rng.integers(0, 700)))
    country = rng.choice(["India", "USA", "UK", "Germany"], p=[.45, .3, .15, .1])
    gap = rng.gamma(2, 25)                      # typical days between orders
    while d <= end:
        order += 1
        for _ in range(rng.integers(1, 4)):
            cat = rng.choice(list(cats))
            item = int(rng.integers(1, 9))
            price = round(cats[cat] * (0.6 + item * 0.12), 2)
            qty = int(rng.integers(1, 4))
            if d.month in (10, 11, 12): qty += int(rng.random() < .35)
            rows.append((order, c, d.date(), country, cat, f"{cat} {item:02d}",
                         qty, price, round(price * rng.uniform(.5, .75), 2)))
        if rng.random() < .18: break            # customer lapses
        d += pd.Timedelta(days=int(rng.exponential(gap)) + 1)
cols = "order_id customer_id order_date country category product quantity unit_price unit_cost".split()
pd.DataFrame(rows, columns=cols).to_csv(root / "data/transactions.csv", index=False)
print(len(rows), "rows written")
