"""Read the invoice lines and keep genuine merchandise sales, counting everything left out."""
import zipfile
from pathlib import Path

import pandas as pd

COLUMNS = ["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice"]


def load(path):
    """Read the UCI zip once, then reuse a Parquet cache."""
    path = Path(path)
    cache = path.with_name("online_retail.parquet")
    if cache.exists():
        return pd.read_parquet(cache)
    with zipfile.ZipFile(path) as z, z.open("Online Retail.xlsx") as f:
        df = pd.read_excel(f, usecols=COLUMNS, dtype={"InvoiceNo": str, "StockCode": str})
    df.to_parquet(cache)
    return df


def clean(df):
    """Return (sales lines, audit). Merchandise codes are five digits plus optional letters."""
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = df[COLUMNS].copy()
    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
    df["day"] = pd.to_datetime(df["InvoiceDate"]).dt.normalize()
    cancelled = df["InvoiceNo"].astype(str).str.startswith("C")
    not_goods = ~df["StockCode"].str.fullmatch(r"\d{5}[A-Z]*")
    bad = (df["Quantity"] <= 0) | (df["UnitPrice"] <= 0)
    keep = ~(cancelled | not_goods | bad)
    audit = {"lines": len(df), "kept": int(keep.sum()), "cancellation_lines": int(cancelled.sum()),
             "non_merchandise_lines": int((not_goods & ~cancelled).sum()),
             "nonpositive_quantity_or_price_lines": int((bad & ~cancelled & ~not_goods).sum())}
    return df.loc[keep, ["StockCode", "day", "Quantity"]], audit
