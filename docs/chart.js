// Line chart with direct labels, an optional band and a hover readout.
function lineChart({ labels, series, band, unit, label, tickEvery }) {
  const W = 720, H = 300, L = 8, R = 8, T = 34, B = 262;
  const all = series.flatMap((s) => s.values).concat(band ? band.high : []).filter((v) => v !== null);
  const top = Math.max(...all, 1) * 1.06;
  const x = (i) => L + (i / (labels.length - 1)) * (W - L - R), y = (v) => B - (Math.max(v, 0) / top) * (B - T);
  const svg = sv("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": label });
  for (const f of [0, 0.5, 1]) {
    const v = top / 1.06 * f;
    svg.append(sv("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "var(--line)" }),
      sv("text", { x: L, y: y(v) - 5 }, `${Math.round(v).toLocaleString("en-US")}${f === 1 ? " " + unit : ""}`));
  }
  if (band) svg.append(sv("path", { fill: "var(--accent)", opacity: 0.15,
    d: "M" + band.high.map((v, i) => `${x(i)} ${y(v)}`).join("L") + "L" + band.low.map((v, i) => `${x(i)} ${y(v)}`).reverse().join("L") + "Z" }));
  for (const s of series) {
    const d = s.values.map((v, i) => (v === null ? "" : `${i === 0 || s.values[i - 1] === null ? "M" : "L"}${x(i)} ${y(v)}`)).join("");
    svg.append(sv("path", { d, fill: "none", stroke: s.color, "stroke-width": 2.5, "stroke-linejoin": "round", "stroke-dasharray": s.dash || null }));
  }
  labels.forEach((t, i) => {
    if (i % tickEvery === 0) svg.append(sv("text", { x: x(i), y: B + 22, "text-anchor": i === 0 ? "start" : i > labels.length - 3 ? "end" : "middle" }, t));
    const step = (W - L - R) / (labels.length - 1);
    svg.append(tooltip(sv("rect", { x: x(i) - step / 2, y: T, width: step, height: B - T, fill: "transparent" }),
      t + series.filter((s) => s.values[i] !== null).map((s) => `\n${s.name}: ${Math.round(s.values[i]).toLocaleString("en-US")} ${unit}`).join("")));
  });
  const key = el("div", { class: "row small", style: "gap:18px;margin-bottom:4px" }, series.map((s) => el("span", {},
    el("span", { style: `display:inline-block;width:22px;margin-right:6px;vertical-align:middle;border-top:3px ${s.dash ? "dashed" : "solid"} ${s.color}` }), s.name)),
    band ? el("span", {}, el("span", { style: "display:inline-block;width:22px;height:12px;margin-right:6px;vertical-align:middle;background:var(--accent);opacity:.25" }), band.name) : null);
  return el("div", {}, key, svg);
}
