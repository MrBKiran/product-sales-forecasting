"""Rolling weekly backtest: choose a method on four weeks, report it on the next four."""
import argparse
import json
import platform
from pathlib import Path

import pandas as pd

from . import features, ledger, model, panel

WEEKS = 4


def rolling(units, weeks, fit_before):
    """Weekly actual and predicted units per product. The model never sees days from `fit_before` on."""
    fitted = model.fit(features.training_table(units, fit_before))
    out = []
    for monday in weeks:
        daily = model.predict(fitted, units, monday - pd.Timedelta(days=1))
        week = daily.groupby("item")[model.METHODS + ["raw"]].sum()
        week["actual"] = units.loc[monday:monday + pd.Timedelta(days=6)].sum()
        out.append(week.assign(week=monday).reset_index())
    return pd.concat(out, ignore_index=True), fitted


def metrics(actual, predicted):
    total = actual.abs().sum()
    error = predicted - actual
    return {"weekly_mae": float(error.abs().mean()), "wape": float(error.abs().sum() / total) if total else None,
            "bias": float(error.mean())}


def table(weekly):
    return {m: metrics(weekly["actual"], weekly[m]) for m in model.METHODS}


def error_band(weekly, method, level=0.8):
    """Relative error not exceeded in `level` of past weeks, used as a rough range around a forecast."""
    return float(((weekly["actual"] - weekly[method]).abs() / weekly[method].clip(lower=1)).quantile(level))


def run(lines, report=None):
    sales, audit = ledger.clean(lines)
    weeks = panel.complete_weeks(sales["day"].min(), sales["day"].max())
    val_weeks, test_weeks = weeks[-2 * WEEKS:-WEEKS], weeks[-WEEKS:]
    items = panel.choose_items(sales, before=val_weeks[0])
    units = panel.daily(sales, items)
    val, _ = rolling(units, val_weeks, fit_before=val_weeks[0])
    chosen = min(model.METHODS, key=lambda m: metrics(val["actual"], val[m])["wape"])
    band = error_band(val, chosen)
    test, fitted = rolling(units, test_weeks, fit_before=test_weeks[0])
    inside = (test["actual"] - test[chosen]).abs() <= band * test[chosen].clip(lower=1)
    out = {"audit": audit, "items": items, "closed_days": len(panel.closed_days(sales)),
           "validation_weeks": [str(w.date()) for w in val_weeks], "test_weeks": [str(w.date()) for w in test_weeks],
           "validation": table(val), "chosen": chosen, "test": table(test),
           "test_by_item": {i: {**metrics(g["actual"], g[chosen]), "zero_sales_weeks": int((g["actual"] == 0).sum())}
                            for i, g in test.groupby("item")},
           "test_by_week": {str(w.date()): table(g) for w, g in test.groupby("week")},
           "band": {"relative_error": band, "target": 0.8, "test_coverage": float(inside.mean())},
           "clipped_weeks": int((test["raw"] < 0).sum()), "device": f"CPU, Python {platform.python_version()}"}
    if report:
        Path(report).parent.mkdir(parents=True, exist_ok=True)
        Path(report).write_text(json.dumps(out, indent=2))
    return {"units": units, "model": fitted, "chosen": chosen, "band": band}, out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/raw/online_retail.zip")
    a = ap.parse_args()
    if not Path(a.data).exists():
        raise SystemExit(f"{a.data} not found. Download it first (see README, 'Data').")
    _, r = run(ledger.load(a.data), "reports/metrics.json")
    print(json.dumps(r, indent=1))
