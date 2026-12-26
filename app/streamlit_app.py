import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sales import ledger, model, run, sample, stock  # noqa: E402

st.set_page_config(page_title="Next-week product sales", layout="wide")
st.title("How many units will sell next week, and how many to order?")


@st.cache_resource
def load():
    path = ROOT / "data" / "raw" / "online_retail.zip"
    demo = not path.exists()
    return *run.run(sample.make() if demo else ledger.load(path)), demo


bundle, report, demo = load()
units = bundle["units"]
if demo:
    st.warning("Dataset not found: showing an invented shop. See the README for the download.")
else:
    st.caption("UCI Online Retail, a UK gift shop, December 2010 to December 2011 (Daqing Chen, CC BY 4.0).")

left, right = st.columns(2)
item = left.selectbox("Product code", list(units.columns))
mondays = pd.date_range(report["validation_weeks"][0], report["test_weeks"][-1], freq="W-MON")
test_from = pd.Timestamp(report["test_weeks"][0])
choices = [m for m in mondays if m >= test_from]
monday = right.selectbox("Week starting", choices, index=len(choices) - 1, format_func=lambda d: f"{d:%d %b %Y}")
method = bundle["chosen"]

week = model.predict(bundle["model"], units, monday - pd.Timedelta(days=1))
week = week[week["item"] == item].set_index("day")
demand = float(week[method].sum())
half = bundle["band"] * max(demand, 1)
a, b, c = st.columns(3)
a.metric("Forecast for the week", f"{demand:.0f} units")
b.metric("Range from past errors", f"{max(0, demand - half):.0f} to {demand + half:.0f}")
c.metric("Actually sold", f"{units.loc[week.index, item].sum():.0f} units")
st.caption(f"Method: {method}, chosen on earlier weeks. Sales can understate demand when a product was out of stock.")
st.line_chart(pd.DataFrame({"sold": units[item].loc[monday - pd.Timedelta(days=28):week.index[-1]],
                            "forecast": week[method]}))

st.subheader("Order quantity")
st.caption("All stock figures are your assumptions. The dataset has none.")
s1, s2, s3 = st.columns(3)
on_hand = s1.number_input("On hand", 0, 1_000_000, 70)
incoming = s2.number_input("Arriving this week", 0, 1_000_000, 10)
safety = s3.number_input("Safety stock", 0, 1_000_000, 15)
st.metric("Order", f"{stock.order(demand, on_hand, incoming, safety)} units")
st.download_button("Download the daily forecast", week[[method]].round(1).to_csv(), f"forecast_{item}.csv")
st.subheader("Error on the four test weeks, all ten products")
st.dataframe(pd.DataFrame(report["test"]).T)
