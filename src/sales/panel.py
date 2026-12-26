"""One row per calendar day, one column per product."""
import pandas as pd


def daily(sales, items=None):
    """Units per product per day.

    0 means the product did not sell. Days before a product's first sale are missing, not 0,
    because it may not have been on offer yet.
    """
    wide = sales.pivot_table(index="day", columns="StockCode", values="Quantity", aggfunc="sum")
    if items is not None:
        wide = wide.reindex(columns=items)
    wide = wide.reindex(pd.date_range(sales["day"].min(), sales["day"].max(), name="day")).astype(float)
    return wide.fillna(0).where(wide.notna().cummax())


def closed_days(sales):
    """Days on which nothing at all was invoiced: the shop was closed or the data has a gap."""
    every = pd.date_range(sales["day"].min(), sales["day"].max())
    return every.difference(pd.DatetimeIndex(sales["day"].unique()))


def complete_weeks(first, last):
    """Mondays of all Monday-to-Sunday weeks fully inside the data."""
    return [m for m in pd.date_range(first, last, freq="W-MON") if m + pd.Timedelta(days=6) <= last]


def choose_items(sales, before, n=10):
    """Products sold in the most weeks, then by units, looking only at days before `before`."""
    past = sales[sales["day"] < before]
    weeks = past["day"].dt.to_period("W-SUN")
    rank = pd.DataFrame({"weeks": weeks.groupby(past["StockCode"]).nunique(),
                         "units": past.groupby("StockCode")["Quantity"].sum()})
    return rank.reset_index().sort_values(["weeks", "units", "StockCode"], ascending=[False, False, True])[
        "StockCode"].head(n).tolist()
