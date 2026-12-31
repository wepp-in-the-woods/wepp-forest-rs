const $ = (id) => document.getElementById(id);
let data,
  exportRows = [],
  exportName,
  panels = [];
const state = {
  view: location.hash === "#locations" ? "locations" : "profile",
  metric: "joint",
  focus: "all",
  window: "full",
  pair: "848-195",
  year: "2022",
  mode: "D",
  field: "swe",
};
const modes = ["obs", "S", "D", "F"],
  models = modes.slice(1),
  labels = { obs: "Observed", S: "RST", D: "H–P", F: "wepp_260430" },
  colors = {
    obs: "var(--obs)",
    S: "var(--amber)",
    D: "var(--rust)",
    F: "var(--native)",
  };
const code = (k) => (k === "F" ? k : (k === "S" ? "R" : "H") + state.mode);
const siteNames = {
  848: "Ward Creek",
  809: "Tahoe City Cross",
  724: "Rubicon",
  784: "Palisades Tahoe",
};
const rules = ["RST", "HP"],
  slot = (r) => (r === "RST" ? "S" : "D"),
  title = (r) => (r === "RST" ? "Legacy RST" : "Hourly Harder–Pomeroy");
const opt = (r) => data.optima.find((o) => o.rule === r);
const temp = (x) =>
  x == null ? "—" : (x > 0 ? "+" : "") + Number(x.toFixed(8)) + " °C";
function render() {
  panels = [];
  document.querySelectorAll("nav button").forEach((b) => {
    if (b.dataset.view === state.view) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
  ({ profile, locations, site, robust, checks })[state.view]();
  $("content").setAttribute("aria-busy", "false");
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || !data) return;
  if (b.dataset.view) {
    state.view = b.dataset.view;
    hiddenLines.clear();
    render();
  }
  if (b.dataset.line) {
    const k = b.dataset.line;
    if (hiddenLines.has(k)) hiddenLines.delete(k);
    else if (
      document.querySelectorAll('[data-line][aria-pressed="true"]').length > 1
    )
      hiddenLines.add(k);
    b.setAttribute("aria-pressed", !hiddenLines.has(k));
    panels.forEach((p) => p.draw());
  }
});
$("content").onchange = (e) => {
  const id = e.target.id;
  state[id] = e.target.value;
  hiddenLines.clear();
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
    render();
  } catch (e) {
    $("content").textContent =
      "Could not read the calibration data. " + e.message;
    throw e;
  }
});
