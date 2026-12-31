const $ = (id) => document.getElementById(id);
let data,
  exportRows = [],
  exportName,
  panels = [];
const state = {
  trialMode: "D",
  trialPage: "linked",
  year: "2022",
  span: "full",
  eventStart: "2017-01-08",
  eventEnd: "2017-01-09",
  scope: "basin",
  trialPeriod: "all",
  trialYear: "2022",
  trialSample: "S13",
  trialStorm: "2017-01-08",
  trialStock: "swe",
  trialPool: "all",
  pair: "848-195",
  area: "all",
  quantity: "swe",
  close: "last",
  clock: "later",
};
const models = ["D", "S", "F"],
  modes = ["obs", ...models],
  colors = { obs: "var(--obs)", D: "var(--rust)", S: "var(--amber)", F: "var(--native)" },
  labels = { obs: "Observed", D: "Hourly H–P", S: "Legacy", F: "wepp_260430" };
function surveyControls() {
  return `  ${select("area", "Mapped area", [
    ["all", "All shared hillslopes"],
    ["below_2100", "Below 2,100 m"],
    ["2100_to_2300", "2,100 to below 2,300 m"],
    ["above_or_at_2300", "2,300 m and above"],
    ...["H195", "H149", "H210", "H417"].map((h) => [h, h]),
  ])}
  ${select("quantity", "Measure", [
    ["swe", "Snow water equivalent (mm)"],
    ["depth", "Snow depth (m)"],
    ["positive", "Area with positive SWE (%)"],
  ])}
  ${select("close", "Model close", [
    ["last", "Last flight day"],
    ["first", "First flight day"],
    ["prior", "Day before survey"],
  ])}
`;
}
function phaseLegend(available = modes) {
  const names = { ...labels, D: "Harder–Pomeroy", S: "Legacy −1.5 °C" };
  return `<div class="legend">${available.map((k) => `<button class="${k}" data-line="${k}" title="Toggle ${names[k]}" aria-pressed="${!hiddenLines.has(k)}"><i></i>${names[k]}</button>`).join("")}</div>`;
}
function render() {
  panels = [];
  document.querySelectorAll("nav [data-view]").forEach((button) => {
    if (button.dataset.view === state.trialPage) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  trial();
  $("content").setAttribute("aria-busy", "false");
}
document.addEventListener("click", (e) => {
  const el = e.target.closest("button");
  if (!el || !data) return;
  const link = el.dataset;
  if (link.line) {
    if (hiddenLines.has(link.line)) hiddenLines.delete(link.line);
    else if (document.querySelectorAll('[data-line][aria-pressed="true"]').length > 1)
      hiddenLines.add(link.line);
    document
      .querySelectorAll("[data-line]")
      .forEach((b) => b.setAttribute("aria-pressed", !hiddenLines.has(b.dataset.line)));
    panels.forEach((p) => p.draw());
    return;
  }
  if (link.view) {
    state.trialPage = link.view;
    hiddenLines.clear();
    render();
  }
});
$("content").onchange = (e) => {
  const id = e.target.id;
  if (id === "stormChoice") {
    if (e.target.value === "custom") {
      $("eventStart").focus();
      return;
    }
    [state.eventStart, state.eventEnd] = e.target.value.split("/");
  }
  state[id] = e.target.value;
  render();
  $(id).focus({ preventScroll: true });
};
document.addEventListener("DOMContentLoaded", async () => {
  if (location.protocol === "file:") {
    $("links").hidden = true;
    document.querySelectorAll(".study-trail,.study-context").forEach((el) => (el.hidden = true));
  }
  try {
    const compressed = Uint8Array.from(atob($("data").textContent), (c) => c.charCodeAt(0));
    const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream("deflate"));
    data = await new Response(stream).json();
    render();
  } catch (error) {
    $("content").textContent = "Could not open the report. " + error.message;
    throw error;
  }
});
