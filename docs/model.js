// The same rules as src/sales/stock.py and the forecast range in app/streamlit_app.py
const Stock = (() => {
  function order(demand, onHand, incoming, safety) {
    if (![onHand, incoming, safety].every((v) => Number.isFinite(v) && v >= 0)) throw new Error("Stock figures must be zero or more");
    return Math.max(0, Math.ceil(Math.round((demand + safety - onHand - incoming) * 1e6) / 1e6));
  }
  function week(d, item, monday) {
    const forecast = d.forecast[monday][item], start = Math.round((Date.parse(monday) - Date.parse(d.first_day)) / 864e5);
    const demand = forecast.reduce((a, b) => a + b, 0), half = d.band * Math.max(demand, 1);
    return { forecast, demand, low: Math.max(0, demand - half), high: demand + half, start,
      sold: d.sold[item].slice(start, start + 7).reduce((a, b) => a + b, 0) };
  }
  return { order, week };
})();
if (typeof module !== "undefined") module.exports = Stock;
