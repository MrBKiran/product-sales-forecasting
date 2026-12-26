"""Inputs for each forecast day, using only days up to and including the origin."""
import pandas as pd

HORIZON = 7
COLUMNS = ["item", "horizon", "weekday", "lag_7", "lag_14", "mean_28", "std_28", "zero_share_28"]


def build(units, origin):
    """Rows for the seven days after `origin` (the last known day), for every product."""
    origin = pd.Timestamp(origin)
    past = units.loc[:origin]  # everything below reads from here, so later days cannot leak in
    recent = past.iloc[-28:]
    rows = []
    for h in range(1, HORIZON + 1):
        day = origin + pd.Timedelta(days=h)
        rows.append(pd.DataFrame({
            "item": units.columns, "day": day, "origin": origin, "horizon": h, "weekday": day.day_of_week,
            "lag_7": past.reindex([day - pd.Timedelta(days=7)]).iloc[0].to_numpy(),
            "lag_14": past.reindex([day - pd.Timedelta(days=14)]).iloc[0].to_numpy(),
            "mean_28": recent.mean().to_numpy(), "std_28": recent.std().to_numpy(),
            "zero_share_28": (recent == 0).mean().to_numpy(),
            "same_weekday_mean": past[past.index.day_of_week == day.day_of_week].iloc[-4:].mean().to_numpy()}))
    return pd.concat(rows, ignore_index=True)


def training_table(units, before):
    """Features and known targets for every origin whose seven target days end before `before`."""
    last = pd.Timestamp(before) - pd.Timedelta(days=HORIZON + 1)
    table = pd.concat([build(units, o) for o in units.index[28:] if o <= last], ignore_index=True)
    actual = units.stack().rename("units")
    actual.index.names = ["day", "item"]
    table = table.join(actual, on=["day", "item"])
    return table.dropna(subset=["units"])
