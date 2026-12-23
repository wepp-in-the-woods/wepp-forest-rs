const $ = (id) => document.getElementById(id);
let data,
  exportRows = [],
  exportName,
  panels = [];
const state = {
  view: "flow",
  mode: "D",
  period: "all",
  year: "2022",
  span: "full",
  pair: "848-195",
  field: "swe",
  area: "all",
  measure: "swe",
  close: "end",
  pool: "all",
  rank: "1",
  start: "2017-01-08",
  end: "2017-01-09",
  scope: "basin",
  season: "annual",
};
const modes = ["obs", "S", "D", "F"],
  models = modes.slice(1);
const colors = {
  obs: "var(--obs)",
  S: "var(--amber)",
  D: "var(--rust)",
  F: "var(--native)",
};
const labels = {
  obs: "Observed",
  S: "Fitted RST",
  D: "Fitted H–P",
  F: "wepp_260430",
};
const code = (k) =>
  ({ obs: "obs", S: "R" + state.mode, D: "H" + state.mode, F: "F" })[k];
const values = (fn) => Object.fromEntries(modes.map((k) => [k, fn(code(k))]));
const marker = (k) => `<span class="${k}">${labels[k]}</span>`;
const legend = (keys = modes) =>
  `<div class="legend">${keys.map((k) => `<button class="${k}" data-line="${k}" aria-pressed="${!hiddenLines.has(k)}"><i></i>${labels[k]}</button>`).join("")}</div>`;
const labelMode = () => (state.mode === "D" ? "distributed" : "standard");
const controls = (extras = "") =>
  `<div class="tools control">${select("mode", "Rust hydrology", [
    ["D", "Distributed · primary"],
    ["S", "Standard · paired"],
  ])}${extras}</div>`;
const timeline = (i) => ({
  label: data.date[i],
  tick: data.date[i].endsWith("-01")
    ? months[+data.date[i].slice(5, 7) - 1]
    : null,
});
const hydro = (i) => ({
  ...timeline(i),
  ...values((m) => data.flow[m][i]),
  estimated: data.flow.estimated[i],
  warning: data.flow.F_flag[i],
});
const dates = (start, end) =>
  range(data.date.indexOf(start), data.date.indexOf(end));
const flowRows = (rows) =>
  rows.map(({ label, obs, S, D, F, estimated, warning }) => ({
    period: label,
    mode: labelMode(),
    usgs_m3_s: obs,
    rst_m3_s: S,
    hp_m3_s: D,
    wepp_260430_m3_s: F,
    estimated,
    fortran_warning: warning,
  }));
const total = (a, b, k) => sum(data.flow[k].slice(a, b + 1));
const flowMm = (a, b, k) => (total(a, b, k) * 86400) / data.m3PerMm;
const rowOf = (table, model, period) =>
  data[table].find(
    (r) => r.model === model && (!period || r.period === period),
  );
const views = { flow, linked, survey, storms, phase, balance, site, locations };
function render() {
  panels = [];
  document.querySelectorAll("nav button").forEach((b) => {
    if (b.dataset.view === state.view) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
  views[state.view]();
  $("content").setAttribute("aria-busy", "false");
}
function navigate(view) {
  state.view = view;
  hiddenLines.clear();
  if (view === "linked") hiddenLines.add("F");
  render();
}
function openInterval(a, b) {
  state.start = a;
  state.end = b;
  state.scope = "basin";
  navigate("phase");
  $("start").focus();
}
function overlay(id, rows, unit, i, opts = {}) {
  // Recompute scale using visible series only. Exports always keep every model.
  const visible = rows.map((row) => ({
    ...row,
    ...Object.fromEntries([...hiddenLines].map((k) => [k, null])),
  }));
  plot(id, visible, unit, i, opts);
  // A print or full-page capture can briefly collapse the SVG during resize.
  const panel = panels.at(-1),
    draw = panel.draw;
  panel.draw = () => {
    if ($(id).clientWidth) draw();
  };
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || !data) return;
  const { line, view } = b.dataset;
  if (view) {
    navigate(view);
  } else if (line) {
    if (hiddenLines.has(line)) hiddenLines.delete(line);
    else if (
      document.querySelectorAll("[data-line][aria-pressed=true]").length > 1
    )
      hiddenLines.add(line);
    const focus = panels[0]?.index;
    if (state.view === "site") {
      b.setAttribute("aria-pressed", !hiddenLines.has(line));
      panels.forEach((p) => p.draw());
    } else {
      render();
      panels.forEach((p) => p.inspect(focus));
      document
        .querySelector('[data-line="' + line + '"]')
        .focus({ preventScroll: true });
    }
  }
});
$("content").onchange = (e) => {
  const { id, value } = e.target;
  if (id === "interval") {
    if (!value) {
      $("start").focus();
      return;
    }
    [state.start, state.end] = value.split("/");
  } else state[id] = value;
  if (id === "pool") state.rank = "1";
  if (state.view === "site" || id === "period") hiddenLines.clear();
  render();
  $(id).focus({ preventScroll: true });
};
document.addEventListener("DOMContentLoaded", async () => {
  if (location.protocol === "file:") $("links").hidden = true;
  try {
    const bytes = Uint8Array.from(atob($("data").textContent), (c) =>
      c.charCodeAt(0),
    );
    data = await new Response(
      new Blob([bytes])
        .stream()
        .pipeThrough(new DecompressionStream("deflate")),
    ).json();
    const view = location.hash.slice(1);
    navigate(Object.hasOwn(views, view) ? view : "flow");
  } catch (e) {
    $("content").textContent = "Could not open watershed histories.";
    throw e;
  }
});
