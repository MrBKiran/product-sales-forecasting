loadData().then((d) => {
  const n = (v) => Math.round(v).toLocaleString("en-US");
  const date = (iso, more) => new Date(iso + "T00:00Z").toLocaleDateString("en-GB", { timeZone: "UTC", day: "numeric", month: "short", ...more });
  const plus = (iso, days) => new Date(Date.parse(iso) + days * 864e5).toISOString().slice(0, 10);
  const pick = (options, value) => {
    const s = el("select", { onchange: () => render() }, options.map(([v, t]) => el("option", { value: v }, t)));
    s.value = value;
    return s;
  };
  const number = (value) => el("input", { type: "number", min: 0, step: 1, value, oninput: () => render() });
  const item = pick(Object.keys(d.sold).map((i) => [i, d.names ? `${d.names[i]} (${i})` : i]), Object.keys(d.sold)[0]);
  const week = pick(d.weeks.map((w) => [w, "Week of " + date(w, { year: "numeric" })]), d.weeks.at(-1));
  const onHand = number(70), incoming = number(10), safety = number(15);
  $(".controls").append(el("label", {}, "Product", item), el("label", {}, "Week to forecast", week), el("h3", {}, "Your stock"),
    el("label", {}, "On hand", onHand), el("label", {}, "Arriving this week", incoming), el("label", {}, "Safety stock", safety),
    el("p", { class: "small muted" }, "The data has no stock levels, so these are your assumptions."));

  function render() {
    const r = Stock.week(d, item.value, week.value), from = r.start - 28;
    let order, problem;
    // valueAsNumber is NaN for an emptied field, so it is reported instead of read as 0
    try { order = Stock.order(r.demand, onHand.valueAsNumber, incoming.valueAsNumber, safety.valueAsNumber); } catch (e) { problem = e.message; }
    const sold = d.sold[item.value].slice(from, r.start + 7);
    $("#result").replaceChildren(
      problem ? el("p", { class: "error" }, problem) : el("div", {}, el("p", { class: "muted" }, "Order"), el("div", { class: "figure" }, n(order) + " units")),
      el("p", { style: "margin-top:12px" }, `The forecast is ${n(r.demand)} units for the week. Judging by past errors, expect anything from ${n(r.low)} to ${n(r.high)}. The shop really sold ${n(r.sold)}.`),
      el("h3", {}, "Units sold per day, and the forecast week"),
      lineChart({ labels: sold.map((_, i) => date(plus(d.first_day, from + i))), unit: "units", tickEvery: 7,
        label: `Daily units sold for four weeks, then forecast ${n(r.demand)} against ${n(r.sold)} sold`,
        series: [{ name: "sold", color: "var(--s1)", values: sold },
          { name: "forecast", color: "var(--accent)", dash: "6 4", values: sold.map((_, i) => (i < 28 ? null : r.forecast[i - 28])) }] }),
      el("p", {}, el("button", { type: "button", onclick: () => download(`forecast_${item.value}_${week.value}.csv`,
        toCSV(r.forecast.map((v, i) => ({ day: plus(week.value, i), forecast_units: Number(v.toFixed(1)), sold: sold[28 + i] })))) }, "Download this week")));
  }

  const row = (m) => [m === d.method ? el("strong", {}, m + " (used here)") : m, Math.round(d.test[m].wape * 100) + "%", n(d.test[m].weekly_mae) + " units"];
  $("#evidence").append(el("h2", {}, "How well it works"),
    el("p", {}, "Tested on four weeks in November 2011 that played no part in choosing the method. Error is the total miss divided by total sales."),
    table(["Method", "Error", "Average miss per product and week"], Object.keys(d.test).map(row)),
    el("p", { style: "margin-top:12px" }, `The simple average beat the machine learning model. The error is still large, because many buyers are wholesalers and a single order can swing a week. The range was meant to hold 80% of weeks and held ${Math.round(d.coverage * 100)}%.`),
    el("p", {}, "Sales can understate demand when a product was out of stock."));
  render();
});
