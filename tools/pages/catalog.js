// Keep searches shareable. The unfiltered catalog also works without JavaScript.
const form = document.querySelector("#filters");
const sections = Array.from(document.querySelectorAll("#archive > section"));
const statusTerms = {
  active: /active|in progress/i,
  complete: /complete|closed/i,
};
const initial = new URLSearchParams(location.search);
for (const field of form.elements) {
  if (!field.name || !initial.has(field.name)) continue;
  if (field.type === "checkbox") field.checked = initial.get(field.name) === "1";
  else field.value = initial.get(field.name);
}
function filter() {
  const params = new URLSearchParams(new FormData(form));
  for (const key of [...params.keys()]) if (!params.get(key)) params.delete(key);
  const { q = "", date, topic, status, reports } = Object.fromEntries(params);
  const words = q.trim().toLowerCase().split(/\s+/);
  let count = 0;
  for (const block of sections) {
    let shown = 0;
    for (const row of block.querySelectorAll("li")) {
      const search = (row.textContent + " " + row.dataset.search).toLowerCase();
      const state = row.querySelector(".state").textContent;
      row.hidden = (date && block.dataset.date !== date)
        || (topic && !row.dataset.topics.split("|").includes(topic))
        || (status && !(statusTerms[status]?.test(state) ?? state.toLowerCase().includes(status)))
        || (reports && !row.querySelector(".badge"))
        || !words.every(word => search.includes(word));
      if (!row.hidden) shown++;
    }
    block.hidden = !shown;
    count += shown;
  }
  document.querySelector("#count").textContent = count
    ? count + (count === 1 ? " work package" : " work packages")
    : "No matching packages. Clear a filter or try a different search.";
  history.replaceState(null, "", location.pathname + (params.size ? "?" + params : ""));
}
form.hidden = false;
form.addEventListener("input", filter);
form.addEventListener("reset", () => requestAnimationFrame(filter));
filter();
