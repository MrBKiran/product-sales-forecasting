"""An invented invoice ledger for tests and the demo."""
import numpy as np
import pandas as pd


def make(days=200, items=12, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for d in pd.date_range("2030-01-01", periods=days):
        if d.day_of_week == 5:
            continue
        for i in range(items):
            q = rng.poisson((5 + 3 * i) * (1.5 if d.day_of_week < 3 else 1))
            if q:
                rows.append([f"{len(rows)}", f"{10000 + i}", q, d + pd.Timedelta(hours=10), 2.5])
    rows += [["C1", "10001", -5, pd.Timestamp("2030-02-01"), 2.5], ["X", "POST", 1, pd.Timestamp("2030-02-01"), 9.0]]
    return pd.DataFrame(rows, columns=["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice"])
