"""Export the test-week forecasts and daily totals for the web page in docs/."""
import json
import zipfile
from pathlib import Path

import pandas as pd

from . import ledger, model, run

SOURCE = "data/raw/online_retail.zip"


def site_data(lines):
    bundle, report = run.run(lines)
    units, method = bundle["units"], bundle["chosen"]
    weeks = [pd.Timestamp(w) for w in report["test_weeks"]]
    first = weeks[0] - pd.Timedelta(days=28)
    shown = units.loc[first:weeks[-1] + pd.Timedelta(days=6)]
    daily = {str(w.date()): model.predict(bundle["model"], units, w - pd.Timedelta(days=1)) for w in weeks}
    return {"first_day": str(first.date()), "weeks": list(daily), "method": method, "band": bundle["band"],
            "sold": {i: shown[i].fillna(0).astype(int).tolist() for i in units.columns},
            "forecast": {w: {i: g.sort_values("day")[method].round(4).tolist() for i, g in t.groupby("item")}
                         for w, t in daily.items()},
            "test": report["test"], "coverage": report["band"]["test_coverage"]}


def names(path, items):
    """The most common description of each product."""
    with zipfile.ZipFile(path) as z, z.open("Online Retail.xlsx") as f:
        text = pd.read_excel(f, usecols=["StockCode", "Description"], dtype=str).dropna()
    code = text["StockCode"].str.strip().str.upper()
    return {i: text.loc[code == i, "Description"].str.strip().mode()[0].capitalize() for i in items}


if __name__ == "__main__":
    data = site_data(ledger.load(SOURCE))
    data["names"] = names(SOURCE, data["sold"])
    Path("docs/data.json").write_text(json.dumps(data, separators=(",", ":")))
    print("wrote docs/data.json", data["names"])
