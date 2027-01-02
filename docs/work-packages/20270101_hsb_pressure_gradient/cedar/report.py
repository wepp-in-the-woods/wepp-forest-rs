"""Build standalone offline interactive HTML report for Cedar Creek 2x2 (D6/HSB x rock-cpm)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]


def df_records(path: Path) -> list[dict]:
    df = pd.read_csv(path)
    return json.loads(df.to_json(orient="records", double_precision=8))


def build_bins(hills: pd.DataFrame) -> dict[str, list[dict]]:
    h = hills.copy()
    h["d_surf"] = h["surface_yr_hsb_cpm"] - h["surface_yr_d6_cpm"]
    h["d_lat"] = h["lateral_yr_hsb_cpm"] - h["lateral_yr_d6_cpm"]
    h["d_deep"] = h["deep_yr_hsb_cpm"] - h["deep_yr_d6_cpm"]
    h["d_sept"] = h["sept_soil_hsb_cpm"] - h["sept_soil_d6_cpm"]
    h["d_del94"] = (
        h["surf_1994_hsb_cpm"] + h["lat_1994_hsb_cpm"] + h["base_1994_hsb_cpm"]
    ) - (h["surf_1994_d6_cpm"] + h["lat_1994_d6_cpm"] + h["base_1994_d6_cpm"])
    h["d_del99"] = (
        h["surf_1999_hsb_cpm"] + h["lat_1999_hsb_cpm"] + h["base_1999_hsb_cpm"]
    ) - (h["surf_1999_d6_cpm"] + h["lat_1999_d6_cpm"] + h["base_1999_d6_cpm"])

    def summarize(group_col, labels):
        rows = []
        for idx, (_, g) in enumerate(h.groupby(group_col, observed=False)):
            if len(g) == 0:
                continue
            w = g["area"].to_numpy()
            rows.append(
                {
                    "bin": labels[idx],
                    "hills": int(len(g)),
                    "area_km2": round(float(w.sum() / 1e6), 2),
                    "d_surf": round(float(np.average(g["d_surf"], weights=w)), 1),
                    "d_lat": round(float(np.average(g["d_lat"], weights=w)), 1),
                    "d_deep": round(float(np.average(g["d_deep"], weights=w)), 1),
                    "d_sept": round(float(np.average(g["d_sept"], weights=w)), 1),
                    "d_del94": round(float(np.average(g["d_del94"], weights=w)), 1),
                    "d_del99": round(float(np.average(g["d_del99"], weights=w)), 1),
                }
            )
        return rows

    h["slope_bin"] = pd.cut(h["mean_slope"], [0, 0.15, 0.30, 0.45, 0.60, 2.0])
    h["k_bin"] = pd.cut(h["k_bed_mm_h"], [-1, 0.01, 0.05, 0.10, 0.25, 10.0])
    return {
        "slope": summarize("slope_bin", ["0–15%", "15–30%", "30–45%", "45–60%"]),
        "bedrock": summarize(
            "k_bin",
            ["≤ 0.01 mm/h", "0.01–0.05 mm/h", "0.05–0.10 mm/h", "0.10–0.25 mm/h"],
        ),
    }


def build_html() -> str:
    theme_css = (REPO / "tools/pages/theme.css").read_text(encoding="utf-8")
    reports_css = (REPO / "tools/pages/reports.css").read_text(encoding="utf-8")

    hills_df = pd.read_csv(HERE / "hills.csv")
    hills_compact = pd.DataFrame(
        {
            "hill": hills_df["hill"],
            "ofes": hills_df["ofes"],
            "area_ha": (hills_df["area"] / 1e4).round(2),
            "k_bed": hills_df["k_bed_mm_h"].round(5),
            "slope": (hills_df["mean_slope"] * 100.0).round(1),
            "cap_un": hills_df["cap_mm_d6"].round(0),
            "cap_cpm": hills_df["cap_mm_d6_cpm"].round(0),
            "d_surf": (hills_df["surface_yr_hsb_cpm"] - hills_df["surface_yr_d6_cpm"]).round(1),
            "d_lat": (hills_df["lateral_yr_hsb_cpm"] - hills_df["lateral_yr_d6_cpm"]).round(1),
            "d_deep": (hills_df["deep_yr_hsb_cpm"] - hills_df["deep_yr_d6_cpm"]).round(1),
            "d_cpm_surf": (hills_df["surface_yr_hsb_cpm"] - hills_df["surface_yr_d6"]).round(1),
            "d_cpm_et": (hills_df["et_yr_hsb_cpm"] - hills_df["et_yr_d6"]).round(1),
            "d_del99_cpm": (
                (hills_df["surf_1999_hsb_cpm"] + hills_df["lat_1999_hsb_cpm"] + hills_df["base_1999_hsb_cpm"])
                - (hills_df["surf_1999_d6"] + hills_df["lat_1999_d6"] + hills_df["base_1999_d6"])
            ).round(1),
        }
    )

    data = {
        "fit": df_records(HERE / "fit.csv"),
        "uncertainty": df_records(HERE / "uncertainty.csv"),
        "budget": df_records(HERE / "budget.csv"),
        "cycle": df_records(HERE / "cycle.csv"),
        "dry": df_records(HERE / "dry.csv"),
        "floods": df_records(HERE / "floods.csv"),
        "events": df_records(HERE / "events.csv"),
        "windows": df_records(HERE / "storm_windows.csv"),
        "closure": df_records(HERE / "closure.csv"),
        "hills": json.loads(hills_compact.to_json(orient="records")),
        "bins": build_bins(hills_df),
        "csv_downloads": {
            name: (HERE / f"{name}.csv").read_text(encoding="utf-8")
            for name in (
                "fit",
                "uncertainty",
                "budget",
                "cycle",
                "dry",
                "floods",
                "events",
                "storm_windows",
                "closure",
            )
        },
    }

    payload_json = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
        "</", "<\\/"
    )

    custom_css = """
main { max-width: 1220px; margin: 0 auto; padding: 18px 24px 48px; }
.hero { background: white; border: 1px solid var(--rule); border-radius: 10px; padding: 20px 24px; margin-bottom: 18px; }
.hero h1 { margin: 0 0 8px; }
.hero .subtitle { color: var(--muted); margin: 0 0 14px; font-size: 14.5px; }
.verdict { background: #eff8f6; border-left: 4px solid var(--rust); padding: 12px 16px; border-radius: 6px; margin-top: 12px; font-size: 14px; }
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 12px; margin-bottom: 18px; }
.kpi { background: white; border: 1px solid var(--rule); border-radius: 8px; padding: 13px 15px; }
.kpi .label { font-size: 11.5px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); font-weight: 600; }
.kpi .val { font-size: 20.5px; font-weight: 700; margin: 4px 0 3px; color: var(--ink); }
.kpi .sub { font-size: 12px; color: var(--muted); }
.kpi.teal .val { color: var(--rust); }
.kpi.amber .val { color: var(--amber); }
.card { background: white; border: 1px solid var(--rule); border-radius: 10px; padding: 18px 22px; margin-bottom: 18px; }
.card h2 { margin: 0 0 6px; }
.card .lead { color: var(--muted); margin: 0 0 14px; font-size: 13.5px; }
.controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin-bottom: 12px; }
.pill-group { display: flex; flex-wrap: wrap; gap: 6px; }
.pill { padding: 5px 10px; font-size: 12.5px; border-radius: 999px; border: 1px solid #9fb3b7; background: white; }
.pill.active { background: var(--pine); border-color: var(--pine); color: white; }
.legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: 12.5px; color: var(--muted); margin-bottom: 8px; align-items: center; }
.swatch { display: inline-flex; align-items: center; gap: 6px; }
.swatch i { display: inline-block; width: 18px; height: 3px; border-radius: 2px; }
.swatch i.dashed { background: none !important; border-top: 2.5px dashed var(--amber); height: 0; }
.swatch i.dashed-indigo { background: none !important; border-top: 2.5px dashed #3e54a9; height: 0; }
.swatch i.dotted { background: none !important; border-top: 2.5px dotted #6e40aa; height: 0; }
.svg-wrap { position: relative; width: 100%; overflow-x: auto; }
.svg-wrap svg { width: 100%; height: auto; display: block; }
.tooltip { position: absolute; pointer-events: none; background: rgba(18, 47, 57, 0.96); color: white; padding: 8px 11px; border-radius: 6px; font-size: 12px; line-height: 1.45; box-shadow: 0 4px 16px rgba(0,0,0,0.22); display: none; z-index: 20; max-width: 300px; }
.storm-summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 10px; margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--rule); }
.mini { background: #f7fafa; border: 1px solid #e1eaec; border-radius: 6px; padding: 9px 11px; }
.mini .k { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .03em; }
.mini .v { font-size: 15.5px; font-weight: 700; margin-top: 2px; }
.mini .d { font-size: 11.5px; color: var(--muted); margin-top: 1px; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 860px) { .grid-2 { grid-template-columns: 1fr; } }
table { width: 100%; border-collapse: collapse; font-size: 12.6px; margin-top: 8px; }
th, td { padding: 6px 8px; border-bottom: 1px solid #e3ecee; text-align: right; white-space: nowrap; }
th:first-child, td:first-child { text-align: left; }
thead th { background: #f4f8f8; font-weight: 650; color: var(--ink); border-bottom: 2px solid var(--rule); }
tbody tr:hover { background: #f2f9f7; }
tbody tr.clickable { cursor: pointer; }
tbody tr.selected { background: #e6f4f0; font-weight: 600; }
.neg { color: #a83219; }
.pos { color: #006755; }
.callout { background: #f0f7f6; border-left: 4px solid var(--pine); padding: 12px 15px; border-radius: 6px; margin-top: 12px; font-size: 13.5px; }
.callout.warn { background: #fdf6ef; border-left-color: var(--amber); }
.downloads { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.table-scroll { overflow-x: auto; max-height: 440px; }
"""

    js_code = r"""
const DATA = JSON.parse(document.getElementById("study-data").textContent);

const COL = {
  obs: "#172f39",
  d6: "#ab4606",
  hsb: "#7c8d94",
  d6_cpm: "#3e54a9",
  hsb_cpm: "#00745d",
  rain: "#6ca6c1",
  grid: "#e3ecee",
  axis: "#8ba1a6",
  muted: "#49636b"
};

const fmt = (v, d = 2) => (v == null || Number.isNaN(v)) ? "—" : Number(v).toFixed(d);
const fmtSign = (v, d = 2) => (v == null || Number.isNaN(v)) ? "—" : (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d);

function svgEl(tag, attrs = {}, text = null) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (text !== null) el.textContent = text;
  return el;
}

const autumnEvents = DATA.events
  .filter(e => e.model === "d6" && e.is_autumn === 1)
  .map(e => ({
    date: e.date,
    d6: e,
    hsb: DATA.events.find(x => x.model === "hsb" && x.date === e.date),
    d6_cpm: DATA.events.find(x => x.model === "d6_cpm" && x.date === e.date),
    hsb_cpm: DATA.events.find(x => x.model === "hsb_cpm" && x.date === e.date),
  }))
  .sort((a, b) => b.d6.obs - a.d6.obs);

let selectedEvent = "1999-11-25";
let lowerMode = "soil"; // soil | tsw | flux
let showUnscaledHsb = false;

function initStormControls() {
  const sel = document.getElementById("storm-select");
  autumnEvents.forEach(ev => {
    const opt = document.createElement("option");
    opt.value = ev.date;
    opt.textContent = `${ev.date} · Obs ${fmt(ev.d6.obs, 1)} | D6 ${fmt(ev.d6.best, 1)} | D6+cpm ${fmt(ev.d6_cpm.best, 1)} | HSB+cpm ${fmt(ev.hsb_cpm.best, 1)} m³/s`;
    sel.appendChild(opt);
  });
  sel.value = selectedEvent;
  sel.addEventListener("change", () => { selectedEvent = sel.value; renderStormExplorer(); renderAutumnTable(); });

  const featured = ["1999-11-25", "1994-10-27", "1995-11-11", "1985-11-07", "1996-11-19", "1997-10-30", "1991-11-25", "1984-11-03"];
  const pills = document.getElementById("storm-pills");
  featured.forEach(d => {
    const btn = document.createElement("button");
    btn.className = "pill";
    btn.dataset.date = d;
    btn.textContent = d;
    btn.addEventListener("click", () => {
      selectedEvent = d;
      sel.value = d;
      renderStormExplorer();
      renderAutumnTable();
    });
    pills.appendChild(btn);
  });

  document.querySelectorAll("[data-lower]").forEach(btn => {
    btn.addEventListener("click", () => {
      lowerMode = btn.dataset.lower;
      document.querySelectorAll("[data-lower]").forEach(b => b.classList.toggle("active", b.dataset.lower === lowerMode));
      renderStormExplorer();
    });
  });
  document.getElementById("toggle-unscaled").addEventListener("change", e => {
    showUnscaledHsb = e.target.checked;
    renderStormExplorer();
  });
}

function renderStormExplorer() {
  document.querySelectorAll("#storm-pills .pill").forEach(b => b.classList.toggle("active", b.dataset.date === selectedEvent));
  const rows = DATA.windows.filter(w => w.event === selectedEvent).sort((a, b) => a.offset - b.offset);
  const ev = autumnEvents.find(x => x.date === selectedEvent);
  const wrap = document.getElementById("storm-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 960, H = 430, ml = 62, mr = 58, mt = 24, midGap = 38, mb = 36;
  const topH = 200, botH = 132;
  const topY0 = mt, topY1 = mt + topH;
  const botY0 = topY1 + midGap, botY1 = botY0 + botH;
  const plotW = W - ml - mr;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const xPos = i => ml + (i / (rows.length - 1)) * plotW;

  svg.appendChild(svgEl("rect", { x: xPos(4), y: topY0, width: xPos(10) - xPos(4), height: topH, fill: "#f0f7f6", opacity: 0.75 }));
  svg.appendChild(svgEl("rect", { x: xPos(4), y: botY0, width: xPos(10) - xPos(4), height: botH, fill: "#f0f7f6", opacity: 0.75 }));

  const maxQ = Math.max(5, ...rows.map(r => Math.max(r.obs, r.d6_q, r.hsb_q, r.d6_cpm_q, r.hsb_cpm_q))) * 1.12;
  const maxLiq = Math.max(10, ...rows.map(r => r.liquid)) * 1.25;
  const yQ = v => topY1 - (v / maxQ) * topH;
  const yL = v => topY0 + (v / maxLiq) * (topH * 0.42);

  for (let k = 0; k <= 4; k++) {
    const val = (maxQ * k) / 4;
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yQ(val), y2: yQ(val), stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: yQ(val) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(val, 1)));
  }
  svg.appendChild(svgEl("text", { x: 14, y: topY0 + topH / 2, transform: `rotate(-90 14 ${topY0 + topH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11.5, "font-weight": 600 }, "Discharge (m³/s)"));
  svg.appendChild(svgEl("text", { x: W - 12, y: topY0 + 44, transform: `rotate(90 ${W - 12} ${topY0 + 44})`, "text-anchor": "middle", fill: "#3d7a98", "font-size": 10.5 }, "Liquid (mm/d)"));

  const barW = Math.max(12, plotW / rows.length * 0.55);
  rows.forEach((r, i) => {
    const h = yL(r.liquid) - topY0;
    if (h > 0.5) svg.appendChild(svgEl("rect", { x: xPos(i) - barW / 2, y: topY0, width: barW, height: h, fill: COL.rain, opacity: 0.35, rx: 1.5 }));
  });

  const drawLine = (pts, color, width, dash = null) => {
    const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
    const attrs = { d, fill: "none", stroke: color, "stroke-width": width, "stroke-linejoin": "round" };
    if (dash) attrs["stroke-dasharray"] = dash;
    svg.appendChild(svgEl("path", attrs));
  };

  if (showUnscaledHsb) drawLine(rows.map((r, i) => [xPos(i), yQ(r.hsb_q)]), COL.hsb, 1.8, "2,3");
  drawLine(rows.map((r, i) => [xPos(i), yQ(r.obs)]), COL.obs, 2.7);
  drawLine(rows.map((r, i) => [xPos(i), yQ(r.d6_q)]), COL.d6, 2.2, "6,3");
  drawLine(rows.map((r, i) => [xPos(i), yQ(r.d6_cpm_q)]), COL.d6_cpm, 2.2, "5,3");
  drawLine(rows.map((r, i) => [xPos(i), yQ(r.hsb_cpm_q)]), COL.hsb_cpm, 2.6);

  svg.appendChild(svgEl("line", { x1: xPos(7), x2: xPos(7), y1: topY0, y2: botY1, stroke: "#9fb3b7", "stroke-dasharray": "3,3" }));

  if (lowerMode === "soil" || lowerMode === "tsw") {
    const suf = lowerMode === "soil" ? "_soil" : "_toe_tsw";
    const vals = rows.flatMap(r => [r["d6" + suf], r["d6_cpm" + suf], r["hsb_cpm" + suf]]);
    let lo = Math.max(0, Math.min(...vals) - (lowerMode === "soil" ? 15 : 1.5));
    let hi = Math.max(...vals) + (lowerMode === "soil" ? 15 : 1.5);
    const yB = v => botY1 - ((v - lo) / (hi - lo)) * botH;
    for (let k = 0; k <= 3; k++) {
      const v = lo + ((hi - lo) * k) / 3;
      svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yB(v), y2: yB(v), stroke: COL.grid }));
      svg.appendChild(svgEl("text", { x: ml - 8, y: yB(v) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, lowerMode === "soil" ? 0 : 1)));
    }
    svg.appendChild(svgEl("text", { x: 14, y: botY0 + botH / 2, transform: `rotate(-90 14 ${botY0 + botH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, lowerMode === "soil" ? "Profile Soil (mm)" : "Toe Top-100mm TSW (mm)"));
    drawLine(rows.map((r, i) => [xPos(i), yB(r["d6" + suf])]), COL.d6, 2.1, "6,3");
    drawLine(rows.map((r, i) => [xPos(i), yB(r["d6_cpm" + suf])]), COL.d6_cpm, 2.1, "5,3");
    drawLine(rows.map((r, i) => [xPos(i), yB(r["hsb_cpm" + suf])]), COL.hsb_cpm, 2.5);
  } else {
    const maxF = Math.max(5, ...rows.map(r => Math.max(r.d6_surf, r.d6_cpm_surf, r.hsb_cpm_surf, r.d6_cpm_lat, r.hsb_cpm_lat))) * 1.15;
    const yB = v => botY1 - (v / maxF) * botH;
    for (let k = 0; k <= 3; k++) {
      const v = (maxF * k) / 3;
      svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yB(v), y2: yB(v), stroke: COL.grid }));
      svg.appendChild(svgEl("text", { x: ml - 8, y: yB(v) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, 1)));
    }
    svg.appendChild(svgEl("text", { x: 14, y: botY0 + botH / 2, transform: `rotate(-90 14 ${botY0 + botH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, "Surf & Lat (mm/d)"));
    drawLine(rows.map((r, i) => [xPos(i), yB(r.d6_surf)]), COL.d6, 2.0, "6,3");
    drawLine(rows.map((r, i) => [xPos(i), yB(r.d6_cpm_surf)]), COL.d6_cpm, 2.1, "5,3");
    drawLine(rows.map((r, i) => [xPos(i), yB(r.hsb_cpm_surf)]), COL.hsb_cpm, 2.5);
    drawLine(rows.map((r, i) => [xPos(i), yB(r.hsb_cpm_lat)]), "#1a9e84", 1.8, "2,3");
    svg.appendChild(svgEl("text", { x: ml + 8, y: botY0 + 13, fill: COL.muted, "font-size": 10.5 }, "Surface: D6 (amber), D6+cpm (indigo), HSB+cpm (teal) · Dotted teal = HSB+cpm Lateral"));
  }

  rows.forEach((r, i) => {
    if (i % 2 === 0 || i === 7) svg.appendChild(svgEl("text", { x: xPos(i), y: botY1 + 18, "text-anchor": "middle", fill: i === 7 ? COL.ink : COL.muted, "font-size": 10.5, "font-weight": i === 7 ? 700 : 400 }, r.date.slice(5)));
  });

  const hoverLine = svgEl("line", { x1: 0, x2: 0, y1: topY0, y2: botY1, stroke: COL.ink, opacity: 0 });
  svg.appendChild(hoverLine);
  rows.forEach((r, i) => {
    const bw = plotW / rows.length;
    const hit = svgEl("rect", { x: xPos(i) - bw / 2, y: topY0, width: bw, height: botY1 - topY0, fill: "transparent" });
    hit.addEventListener("mousemove", e => {
      hoverLine.setAttribute("x1", xPos(i)); hoverLine.setAttribute("x2", xPos(i)); hoverLine.setAttribute("opacity", 0.45);
      tip.style.display = "block";
      tip.innerHTML =
        `<b>${r.date}</b> (t${r.offset >= 0 ? "+" : ""}${r.offset}d) · Liquid ${fmt(r.liquid, 1)} mm/d<br>` +
        `Obs: <b>${fmt(r.obs, 2)}</b> m³/s<br>` +
        `D6: ${fmt(r.d6_q, 2)} · HSB: ${fmt(r.hsb_q, 2)} m³/s<br>` +
        `D6+cpm: <b>${fmt(r.d6_cpm_q, 2)}</b> · HSB+cpm: <b>${fmt(r.hsb_cpm_q, 2)}</b> m³/s<br>` +
        `Soil (mm): D6 ${fmt(r.d6_soil, 0)} | D6+cpm ${fmt(r.d6_cpm_soil, 0)} | HSB+cpm ${fmt(r.hsb_cpm_soil, 0)}<br>` +
        `Surf/Lat (HSB+cpm): ${fmt(r.hsb_cpm_surf, 1)} / ${fmt(r.hsb_cpm_lat, 1)} mm/d`;
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 295, Math.max(8, e.clientX - rect.left + 14)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 20) + "px";
    });
    hit.addEventListener("mouseleave", () => { hoverLine.setAttribute("opacity", 0); tip.style.display = "none"; });
    svg.appendChild(hit);
  });
  wrap.appendChild(svg);

  const d = ev.d6, dc = ev.d6_cpm, hc = ev.hsb_cpm;
  document.getElementById("storm-cards").innerHTML = `
    <div class="mini"><div class="k">Observed vs ±1d Peak</div><div class="v">${fmt(d.obs, 2)} m³/s obs</div><div class="d">D6 ${fmt(d.best, 2)} → D6+cpm ${fmt(dc.best, 2)} → <b>HSB+cpm ${fmt(hc.best, 2)}</b></div></div>
    <div class="mini"><div class="k">7-Day Runoff Volume</div><div class="v">${fmt(d.week_obs_mm, 1)} mm obs</div><div class="d">D6 ${fmt(d.week_sim_mm, 1)} → D6+cpm ${fmt(dc.week_sim_mm, 1)} → <b>HSB+cpm ${fmt(hc.week_sim_mm, 1)}</b></div></div>
    <div class="mini"><div class="k">Opening Soil (t−4d)</div><div class="v">${fmt(d.opening_soil, 0)} → ${fmt(hc.opening_soil, 0)} mm</div><div class="d">Cap 1,015 → 578 mm (cpm)</div></div>
    <div class="mini"><div class="k">Storm Liquid &amp; Soil Uptake</div><div class="v">${fmt(d.week_liquid, 1)} mm liquid</div><div class="d">Soil gain: D6 ${fmt(d.soil_change, 1)} → HSB+cpm <b>${fmt(hc.soil_change, 1)} mm</b></div></div>
    <div class="mini"><div class="k">Surface Return (7 d)</div><div class="v">${fmt(dc.week_surface, 1)} → ${fmt(hc.week_surface, 1)} mm</div><div class="d">D6 unscaled: ${fmt(d.week_surface, 1)} mm · HSB−D6 (cpm): ${fmtSign(hc.week_surface - dc.week_surface, 1)}</div></div>
    <div class="mini"><div class="k">Lateral Subsurface (7 d)</div><div class="v">${fmt(dc.week_lateral, 1)} → ${fmt(hc.week_lateral, 1)} mm</div><div class="d">D6 unscaled: ${fmt(d.week_lateral, 1)} mm · HSB−D6 (cpm): ${fmtSign(hc.week_lateral - dc.week_lateral, 1)}</div></div>
  `;
}

function renderAutumnTable() {
  const tbody = document.querySelector("#autumn-table tbody");
  tbody.innerHTML = "";
  autumnEvents.forEach(ev => {
    const d = ev.d6, h = ev.hsb, dc = ev.d6_cpm, hc = ev.hsb_cpm;
    const tr = document.createElement("tr");
    tr.className = "clickable" + (ev.date === selectedEvent ? " selected" : "");
    tr.innerHTML = `
      <td>${ev.date}</td>
      <td><b>${fmt(d.obs, 2)}</b></td>
      <td>${fmt(d.best, 2)}</td>
      <td>${fmt(h.best, 2)}</td>
      <td style="color:${COL.d6_cpm}">${fmt(dc.best, 2)}</td>
      <td style="color:${COL.hsb_cpm}"><b>${fmt(hc.best, 2)}</b></td>
      <td>${fmt(d.week_obs_mm, 1)}</td>
      <td>${fmt(d.week_sim_mm, 1)}</td>
      <td><b>${fmt(hc.week_sim_mm, 1)}</b></td>
      <td>${fmt(d.week_liquid, 1)}</td>
      <td>${fmt(d.soil_change, 0)} → <b>${fmt(hc.soil_change, 0)}</b></td>
    `;
    tr.addEventListener("click", () => {
      selectedEvent = ev.date;
      document.getElementById("storm-select").value = selectedEvent;
      renderStormExplorer();
      renderAutumnTable();
      document.getElementById("storm-explorer").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    tbody.appendChild(tr);
  });
}

let peakModel = "hsb_cpm";
function renderPeaksScatter() {
  const wrap = document.getElementById("peaks-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 540, H = 310, ml = 54, mr = 20, mt = 16, mb = 44;
  const pW = W - ml - mr, pH = H - mt - mb;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const maxV = 45;
  const xP = v => ml + (v / maxV) * pW;
  const yP = v => mt + pH - (v / maxV) * pH;

  for (const t of [0, 10, 20, 30, 40]) {
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yP(t), y2: yP(t), stroke: COL.grid }));
    svg.appendChild(svgEl("line", { x1: xP(t), x2: xP(t), y1: mt, y2: mt + pH, stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: yP(t) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 10.5 }, t));
    svg.appendChild(svgEl("text", { x: xP(t), y: mt + pH + 16, "text-anchor": "middle", fill: COL.muted, "font-size": 10.5 }, t));
  }
  svg.appendChild(svgEl("line", { x1: xP(0), y1: yP(0), x2: xP(maxV), y2: yP(maxV), stroke: COL.axis, "stroke-dasharray": "4,3" }));
  svg.appendChild(svgEl("line", { x1: xP(0), y1: yP(0), x2: xP(maxV), y2: yP(maxV / 2), stroke: "#d09e86", "stroke-dasharray": "2,4" }));
  svg.appendChild(svgEl("text", { x: ml + pW / 2, y: H - 6, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, "Observed Daily Peak (m³/s)"));
  svg.appendChild(svgEl("text", { x: 14, y: mt + pH / 2, transform: `rotate(-90 14 ${mt + pH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, `Simulated ±1d Peak (${peakModel}, m³/s)`));

  const sColor = { "Oct–Nov": "#ab4606", "Dec–Mar": "#00745d", "Apr–Jul": "#3e54a9" };
  const rows = DATA.events.filter(e => e.model === peakModel);
  const ctrl = Object.fromEntries(DATA.events.filter(e => e.model === "d6").map(e => [e.date, e]));
  rows.forEach(r => {
    const c = svgEl("circle", { cx: xP(r.obs), cy: yP(r.best), r: r.season_group === "Oct–Nov" ? 4.8 : 3.6, fill: sColor[r.season_group], opacity: r.season_group === "Oct–Nov" ? 0.92 : 0.62, stroke: "white", "stroke-width": 1 });
    c.addEventListener("mousemove", e => {
      const d = ctrl[r.date];
      tip.style.display = "block";
      tip.innerHTML = `<b>${r.date}</b> (${r.season_group})<br>Obs: <b>${fmt(r.obs, 2)}</b> m³/s<br>D6: ${fmt(d.best, 2)} → ${peakModel}: <b>${fmt(r.best, 2)}</b> m³/s<br>7d Vol: ${fmt(r.week_sim_mm, 1)} vs ${fmt(r.week_obs_mm, 1)} mm obs`;
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 240, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    c.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    svg.appendChild(c);
  });
  wrap.appendChild(svg);
}

let cycleMode = "q";
function renderMonthlyCycle() {
  const wrap = document.getElementById("cycle-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 940, H = 285, ml = 60, mr = 24, mt = 18, mb = 36;
  const pW = W - ml - mr, pH = H - mt - mb;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const byM = m => Object.fromEntries(DATA.cycle.filter(r => r.model === m).map(r => [r.month, r]));
  const obs = byM("obs"), d6 = byM("d6"), dc = byM("d6_cpm"), hc = byM("hsb_cpm");
  const xP = i => ml + (i / 11) * pW;

  let lo = 0, hi = 3.5, yLabel = "Mean Discharge (m³/s)", series = [];
  if (cycleMode === "q") {
    lo = 0; hi = 3.5; yLabel = "Mean Discharge (m³/s)";
    series = [
      { name: "Observed", col: COL.obs, w: 2.7, dash: null, vals: months.map((_, i) => obs[i + 1].q) },
      { name: "D6 (unscaled)", col: COL.d6, w: 2.1, dash: "6,3", vals: months.map((_, i) => d6[i + 1].q) },
      { name: "D6 + cpm", col: COL.d6_cpm, w: 2.1, dash: "5,3", vals: months.map((_, i) => dc[i + 1].q) },
      { name: "HSB + cpm", col: COL.hsb_cpm, w: 2.6, dash: null, vals: months.map((_, i) => hc[i + 1].q) },
    ];
  } else if (cycleMode === "soil") {
    lo = 180; hi = 960; yLabel = "Mean Profile Soil Water (mm)";
    series = [
      { name: "D6 (cap 1,015)", col: COL.d6, w: 2.2, dash: "6,3", vals: months.map((_, i) => d6[i + 1].soil) },
      { name: "D6 + cpm (cap 578)", col: COL.d6_cpm, w: 2.2, dash: "5,3", vals: months.map((_, i) => dc[i + 1].soil) },
      { name: "HSB + cpm (cap 578)", col: COL.hsb_cpm, w: 2.5, dash: null, vals: months.map((_, i) => hc[i + 1].soil) },
    ];
  } else {
    lo = -30; hi = 30; yLabel = "Monthly HSB+cpm − D6+cpm (mm/mo)";
    series = [
      { name: "ΔSurface", col: COL.d6, w: 2.4, dash: null, vals: months.map((_, i) => hc[i + 1].surface - dc[i + 1].surface) },
      { name: "ΔLateral", col: COL.hsb_cpm, w: 2.4, dash: null, vals: months.map((_, i) => hc[i + 1].lateral - dc[i + 1].lateral) },
      { name: "ΔDeep", col: COL.d6_cpm, w: 2.2, dash: "4,3", vals: months.map((_, i) => hc[i + 1].deep - dc[i + 1].deep) },
    ];
  }
  const yP = v => mt + pH - ((v - lo) / (hi - lo)) * pH;
  svg.appendChild(svgEl("rect", { x: xP(8.6), y: mt, width: xP(10.4) - xP(8.6), height: pH, fill: "#fdf6ef", opacity: 0.7 }));
  for (let k = 0; k <= 4; k++) {
    const v = lo + ((hi - lo) * k) / 4;
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yP(v), y2: yP(v), stroke: Math.abs(v) < 1e-6 ? COL.axis : COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: yP(v) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, hi > 100 ? 0 : 1)));
  }
  svg.appendChild(svgEl("text", { x: 14, y: mt + pH / 2, transform: `rotate(-90 14 ${mt + pH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, yLabel));
  series.forEach(s => {
    const d = s.vals.map((v, i) => `${i === 0 ? "M" : "L"}${xP(i).toFixed(1)},${yP(v).toFixed(1)}`).join(" ");
    const attrs = { d, fill: "none", stroke: s.col, "stroke-width": s.w };
    if (s.dash) attrs["stroke-dasharray"] = s.dash;
    svg.appendChild(svgEl("path", attrs));
    s.vals.forEach((v, i) => svg.appendChild(svgEl("circle", { cx: xP(i), cy: yP(v), r: 3, fill: s.col })));
  });
  months.forEach((m, i) => {
    svg.appendChild(svgEl("text", { x: xP(i), y: mt + pH + 18, "text-anchor": "middle", fill: COL.muted, "font-size": 11 }, m));
    const hit = svgEl("rect", { x: xP(i) - pW / 24, y: mt, width: pW / 12, height: pH, fill: "transparent" });
    hit.addEventListener("mousemove", e => {
      tip.style.display = "block";
      tip.innerHTML = `<b>${m} (1982–2002 mean)</b><br>` + series.map(s => `${s.name}: <b>${fmt(s.vals[i], hi > 100 ? 1 : 2)}</b>`).join("<br>");
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 210, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    hit.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    svg.appendChild(hit);
  });
  wrap.appendChild(svg);
}

function populateTables() {
  const mLabels = {
    d6: "D6 control (unscaled, Apple M4)",
    hsb: "HSB semi-implicit (unscaled, Apple M4)",
    d6_cpm: "D6 + rock porosity cpm (Apple M4)",
    hsb_cpm: "HSB + rock porosity cpm (Apple M4)",
    d7b_map: "Archived D7b A (map, forest)",
    d7b_half: "Archived D7b C (K ×0.125, forest)",
    d7b_both: "Archived D7b G (K ×0.125, A=25, forest)",
  };
  const fitBody = document.querySelector("#fit-table tbody");
  DATA.fit.filter(r => r.step === "daily" && r.mask === "all" && r.period === "1982–2003").forEach(r => {
    const tr = document.createElement("tr");
    if (r.model === "hsb_cpm") tr.style.background = "#e6f4f0";
    if (r.model === "d6_cpm") tr.style.background = "#f1f4fb";
    tr.innerHTML = `<td><b>${mLabels[r.model]}</b></td><td>${fmt(r.nse, 4)}</td><td>${fmt(r.kge, 4)}</td><td><b>${fmt(r.joint, 4)}</b></td><td>${fmt(r.r, 4)}</td><td>${fmt(r.alpha, 4)}</td><td>${fmtSign(r.bias_pct, 2)}%</td><td>${fmt(r.rmse, 3)}</td>`;
    fitBody.appendChild(tr);
  });

  const uncBody = document.querySelector("#unc-table tbody");
  DATA.uncertainty.filter(r => r.period === "1982–2003").forEach(r => {
    const tr = document.createElement("tr");
    if (r.candidate === "hsb_cpm" && r.control === "d6_cpm") tr.style.background = "#e6f4f0";
    tr.innerHTML = `<td><b>${r.candidate} − ${r.control}</b></td><td class="${r.joint_delta >= 0 ? "pos" : "neg"}"><b>${fmtSign(r.joint_delta, 4)}</b></td><td>[${fmtSign(r.joint_lo, 4)}, ${fmtSign(r.joint_hi, 4)}]</td><td>${fmtSign(r.nse_delta, 4)}</td><td>${fmtSign(r.kge_delta, 4)}</td><td>${fmtSign(r.bias_pct_delta, 2)} pp</td>`;
    uncBody.appendChild(tr);
  });

  const flBody = document.querySelector("#floods-table tbody");
  for (const grp of ["All 100 floods", "Oct–Nov (autumn)", "October only", "November only", "Dec–Mar (winter)", "Apr–Jul (spring)"]) {
    const g = m => DATA.floods.find(r => r.group === grp && r.model === m);
    const d = g("d6"), dc = g("d6_cpm"), hc = g("hsb_cpm");
    const tr = document.createElement("tr");
    if (grp.startsWith("Oct") || grp.startsWith("Nov")) tr.style.background = "#fdf6ef";
    tr.innerHTML = `<td><b>${grp}</b></td><td>${d.n}</td><td>${fmtSign(d.best_pct, 1)}%</td><td>${fmtSign(dc.best_pct, 1)}%</td><td><b>${fmtSign(hc.best_pct, 1)}%</b></td><td>${fmtSign(d.week_pct, 1)}% → <b>${fmtSign(hc.week_pct, 1)}%</b></td><td>${fmtSign(d.tail_pct, 1)}% → <b>${fmtSign(hc.tail_pct, 1)}%</b></td><td>${d.missed} → ${hc.missed}</td>`;
    flBody.appendChild(tr);
  }

  const bBody = document.querySelector("#budget-table tbody");
  for (const m of ["d6", "hsb", "d6_cpm", "hsb_cpm"]) {
    const r = DATA.budget.find(x => x.season === "Annual" && x.model === m);
    const dr = DATA.dry.find(x => x.model === m);
    bBody.innerHTML += `<tr><td><b>${mLabels[m]}</b></td><td>${fmt(r.cap, 1)}</td><td>${fmt(r.et, 1)}</td><td>${fmt(r.surface, 1)}</td><td>${fmt(r.lateral, 1)}</td><td>${fmt(r.deep, 1)} (${fmt(r.base_pct, 1)}%)</td><td>${fmt(r.sept_soil, 1)}</td><td>${fmt(dr.end_m3s, 3)}</td></tr>`;
  }

  const renderBinTable = (id, rows) => {
    const tb = document.querySelector(`#${id} tbody`);
    rows.forEach(r => {
      tb.innerHTML += `<tr><td><b>${r.bin}</b></td><td>${r.hills}</td><td>${fmt(r.area_km2, 2)}</td><td class="neg">${fmtSign(r.d_surf, 1)}</td><td class="pos">${fmtSign(r.d_lat, 1)}</td><td class="pos">${fmtSign(r.d_deep, 1)}</td><td>${fmtSign(r.d_sept, 1)}</td><td>${fmtSign(r.d_del99, 1)}</td></tr>`;
    });
  };
  renderBinTable("slope-bins-table", DATA.bins.slope);
  renderBinTable("k-bins-table", DATA.bins.bedrock);

  const clBody = document.querySelector("#closure-table tbody");
  DATA.closure.forEach(c => {
    clBody.innerHTML += `<tr><td><b>${c.model}</b></td><td>${fmt(c.porosity_cap_mm, 1)} mm</td><td>${c.max_balance_m3.toExponential(3)}</td><td>${fmtSign(c.sum_solver_m3, 2)}</td><td>${fmt(c.hill_cpu_s, 1)} s</td><td>${fmt(c.route_cpu_s, 1)} s (${fmt(c.route_wall_s, 1)} s)</td><td><b>${fmt(c.hill_cpu_s + c.route_cpu_s, 1)} s</b></td></tr>`;
  });

  const dl = document.getElementById("downloads");
  Object.entries(DATA.csv_downloads).forEach(([name, content]) => {
    const btn = document.createElement("button");
    btn.textContent = `Download ${name}.csv`;
    btn.addEventListener("click", () => {
      const blob = new Blob([content], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `cedar-hsb-2x2-${name}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    });
    dl.appendChild(btn);
  });
}

initStormControls();
renderStormExplorer();
renderAutumnTable();
renderPeaksScatter();
renderMonthlyCycle();
populateTables();

document.querySelectorAll("[data-peak-model]").forEach(btn => {
  btn.addEventListener("click", () => {
    peakModel = btn.dataset.peakModel;
    document.querySelectorAll("[data-peak-model]").forEach(b => b.classList.toggle("active", b.dataset.peakModel === peakModel));
    renderPeaksScatter();
  });
});
document.querySelectorAll("[data-cycle]").forEach(btn => {
  btn.addEventListener("click", () => {
    cycleMode = btn.dataset.cycle;
    document.querySelectorAll("[data-cycle]").forEach(b => b.classList.toggle("active", b.dataset.cycle === cycleMode));
    renderMonthlyCycle();
  });
});
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="wepp-study" content="Cedar Creek 2x2 Evaluation: HSB Pressure Gradient x Rock-Fragment Porosity">
<title>Cedar Creek 2×2 · HSB Semi-Implicit × Rock-Fragment Porosity</title>
<style>
{theme_css}
{reports_css}
{custom_css}
</style>
</head>
<body>
<nav class="study-trail" aria-label="Breadcrumb">
  <a href="../package.md">HSB Pressure-Gradient Prototype</a>
  <a href="README.md">Cedar 2×2 Notes</a>
  <a href="../blackwood/blackwood-g2-hsb.html">Blackwood G2 Report</a>
  <a href="../hsb-pressure-gradient.html">Hillslope Prototype</a>
  <a href="../../README.md">Work Packages</a>
</nav>
<div class="study-context">
  <b>Cedar Creek (USGS 14139700) · 2×2 Factorial</b> · 864 equal-width (rectangular) hillslopes, 1,904 OFEs, 371 reaches, 19.258 km² · Anisotropy 10/1 · Bedrock K ×0.25 · <code>bfcoeff = 0.12/d</code> · 24 yr (1980–2003, 7,942 scored days) · All 4 arms on <b>Apple M4</b> (10 cores, 9 workers) · <code>wepp-forest-rs</code> <code>feature/hsb-pressure-gradient-prototype</code>
</div>

<main>
  <section class="hero">
    <h1>Cedar Creek 2×2 Evaluation: HSB Semi-Implicit × Rock-Fragment Porosity (<code>cpm</code>)</h1>
    <p class="subtitle">
      Complete 24-year coupled watershed 2×2 factorial (<code>d6</code>, <code>hsb</code>, <code>d6_cpm</code>, <code>hsb_cpm</code>) testing opt-in <code>subsurface_solver = "hsb_semi_implicit"</code> paired with <code>rock_fragment_porosity = true</code> (now adopted as default; scaling <code>ul</code> and reported pore capacity by fine-earth fraction <code>cpm</code>, cutting Cedar's pore bucket from 1,014.7 to 578.0 mm).
    </p>
    <div class="verdict">
      <strong>Core Discovery — Positive Synergy Between Rock-Corrected Porosity &amp; HSB:</strong> Without rock-fragment porosity correction, HSB softened Cedar's already under-variable hydrograph (<code>ΔJoint = −0.0076</code>). Once <code>rock_fragment_porosity = true</code> removes Cedar's inflated 437 mm rock-pore artifact (<code>1,014.7 → 578.0 mm</code>), correlation jumps <code>0.7667 → 0.8110</code> and <strong><code>hsb_cpm</code> outperforms every other arm on both NSE (<code>0.5808</code>) and KGE (<code>0.7897</code>, Joint <code>0.6852</code>)</strong>—with a statistically significant HSB gain over <code>d6_cpm</code> (<code>ΔJoint = +0.0071</code>, 95% CI <code>[+0.0035, +0.0107]</code>)! Across all 100 fixed floods, aggregate ±1d peak bias improves from <code>−18.3%</code> to <strong><code>+0.4%</code></strong>; across the 23 Oct–Nov autumn floods, peak bias shrinks from <code>−48.3%</code> to <strong><code>−12.4%</code></strong> (25 Nov 1999: <code>12.88 → 34.22 m³/s</code> vs <code>42.76</code> obs). Two honest tradeoffs remain: dry-week low flows drop below observed (<code>0.499 → 0.184</code> vs <code>0.272 m³/s</code>), ET falls <code>−38.2 mm/yr</code> (volume bias <code>+2.03% → +3.04%</code>), and dry-opening 27 Oct 1994 still absorbs 271 mm into 376 mm of empty capacity (<code>1.35</code> vs <code>22.12 m³/s</code>).
    </div>
  </section>

  <div class="kpi-grid">
    <div class="kpi teal">
      <div class="label">Best Daily Skill (7,942 d)</div>
      <div class="val">0.6852 <span style="font-size:13px;font-weight:500">(+0.0270)</span></div>
      <div class="sub">HSB+cpm: NSE 0.5808 · KGE 0.7897 · r 0.8110 (vs D6 0.6582)</div>
    </div>
    <div class="kpi teal">
      <div class="label">HSB Gain With cpm</div>
      <div class="val">+0.0071 <span style="font-size:13px;font-weight:500">(95% CI &gt; 0)</span></div>
      <div class="sub">HSB+cpm − D6+cpm: [+0.0035, +0.0107] · NSE +0.0082 · KGE +0.0060</div>
    </div>
    <div class="kpi teal">
      <div class="label">23 Oct–Nov Autumn Peaks</div>
      <div class="val">−12.4% <span style="font-size:13px;font-weight:500">(D6 −48.3%)</span></div>
      <div class="sub">Nov only: −39.3% → +6.2% (1/15 missed) · All 100 peaks: +0.39%</div>
    </div>
    <div class="kpi teal">
      <div class="label">25 Nov 1999 Peak</div>
      <div class="val">34.22 m³/s <span style="font-size:13px;font-weight:500">(Obs 42.8)</span></div>
      <div class="sub">D6 12.88 → HSB+cpm 34.22 · 7d vol 137.8 → 299.4 mm (obs 375.3)</div>
    </div>
    <div class="kpi amber">
      <div class="label">Tradeoffs (Dry Q &amp; Oct 94)</div>
      <div class="val">0.184 / 1.35 m³/s</div>
      <div class="sub">Dry 284w: 0.499→0.184 (obs 0.272) · ET −38 mm/yr · Oct 94 still 1.35</div>
    </div>
    <div class="kpi teal">
      <div class="label">All 4 Arms Closed</div>
      <div class="val">≤ 5.00×10⁻¹⁰ m³</div>
      <div class="sub">4 × 864 hills closed · PorosityCap 1,014.7 → 578.0 mm</div>
    </div>
  </div>

  <section class="card" id="configuration">
    <h2>Experiment Configuration &amp; Hardware Provenance</h2>
    <p class="lead">
      2×2 controlled factorial on D7b Cedar Control A (<code>map/runs</code>, SHA-256 <code>bf91df74…</code>): equal-width (rectangular) 864 hillslopes, 1,904 OFEs, 371 reaches, 19.258 km², anisotropy 10.0 / 1.0, bedrock K ×0.25, <code>bfcoeff = 0.12/d</code>, Kcb 0.80, hourly Harder–Pomeroy + single-layer snowpack + frost. All 4 matched arms ran locally on <b>Apple M4</b> (10 cores, 9 workers) on the identical release binary (<code>feature/hsb-pressure-gradient-prototype</code>). Archived Linux <code>forest</code> D7b Control A (<code>ae3db413</code>) required 32,849 s hill + 1,700 s route CPU.
    </p>
  </section>

  <!-- SECTION 1: AUTUMN FLOOD EXPLORER -->
  <section class="card" id="storm-explorer">
    <h2>1. Interactive Autumn Flood Explorer (All 23 October–November Events)</h2>
    <p class="lead">
      Compare <code>d6</code> (unscaled), <code>d6_cpm</code>, and <code>hsb_cpm</code> against USGS 14139700 across all 23 October–November events. Notice how <code>rock_fragment_porosity = true</code> closes most of the deficit on wet November storms (25 Nov 1999, 11 Nov 1995, 7 Nov 1985, 19 Nov 1996, 30 Oct 1997), while dry-opening 27 Oct 1994 still retains 376 mm of empty pore space.
    </p>
    <div class="controls">
      <label for="storm-select"><b>Event:</b></label>
      <select id="storm-select"></select>
      <div class="pill-group" id="storm-pills"></div>
    </div>
    <div class="controls">
      <span style="font-size:12.5px;color:var(--muted)"><b>Lower panel:</b></span>
      <div class="pill-group">
        <button class="pill active" data-lower="soil">Profile Soil Water (mm)</button>
        <button class="pill" data-lower="tsw">Toe Top-100mm TSW (mm)</button>
        <button class="pill" data-lower="flux">Daily Surface &amp; Lateral (mm/d)</button>
      </div>
      <label style="margin-left:auto;font-size:12.5px;color:var(--muted);display:flex;align-items:center;gap:5px;cursor:pointer">
        <input type="checkbox" id="toggle-unscaled"> Also show unscaled HSB
      </label>
    </div>
    <div class="legend">
      <span class="swatch"><i style="background:#172f39"></i>USGS Observed</span>
      <span class="swatch"><i class="dashed"></i>D6 (unscaled)</span>
      <span class="swatch"><i class="dashed-indigo"></i>D6 + cpm</span>
      <span class="swatch"><i style="background:#00745d"></i>HSB + cpm</span>
      <span class="swatch"><i style="background:#6ca6c1;height:10px;opacity:.5"></i>Liquid (mm/d)</span>
    </div>
    <div class="svg-wrap" id="storm-chart"></div>
    <div class="storm-summary" id="storm-cards"></div>
  </section>

  <!-- SECTION 2: ALL 23 AUTUMN FLOODS TABLE -->
  <section class="card">
    <h2>2. All 23 October–November Autumn Floods (2×2 Comparison)</h2>
    <p class="lead">Click any row to inspect that event above. November floods move from −39.3% peak bias to +6.2% (only 1 of 15 missed), while dry early-October floods (1994-10-27, 2000-10-01, 1991-11-05) still point to preferential/shallow bypass.</p>
    <div class="table-scroll">
      <table id="autumn-table">
        <thead>
          <tr><th>Peak Date</th><th>Obs (m³/s)</th><th>D6</th><th>HSB</th><th>D6+cpm</th><th>HSB+cpm</th><th>Obs 7d</th><th>D6 7d</th><th>HSB+cpm 7d</th><th>Liquid</th><th>Soil Gain (D6→HSB+cpm)</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 3: 2x2 DAILY SKILL, BOOTSTRAP & 100 PEAKS -->
  <section class="card">
    <h2>3. 2×2 Daily Skill (7,942 Days), Paired Bootstrap &amp; 100 Fixed Peaks</h2>
    <div class="table-scroll">
      <table id="fit-table">
        <thead><tr><th>Model (1982–2003 daily, all 7,942 d)</th><th>NSE</th><th>KGE</th><th>Joint</th><th>r</th><th>α</th><th>Vol bias</th><th>RMSE (m³/s)</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
    <h3 style="margin:14px 0 6px;font-size:14px">Paired-Year Bootstrap Contrasts (10,000 resamples, 1982–2003)</h3>
    <table id="unc-table">
      <thead><tr><th>Contrast</th><th>ΔJoint</th><th>95% CI (Joint)</th><th>ΔNSE</th><th>ΔKGE</th><th>ΔVol Bias</th></tr></thead>
      <tbody></tbody>
    </table>
    <div class="grid-2" style="margin-top:16px">
      <div>
        <div class="controls" style="margin-bottom:6px">
          <span style="font-size:12.5px;color:var(--muted)"><b>100-Peak Scatter:</b></span>
          <button class="pill active" data-peak-model="hsb_cpm">HSB+cpm</button>
          <button class="pill" data-peak-model="d6_cpm">D6+cpm</button>
          <button class="pill" data-peak-model="d6">D6 unscaled</button>
        </div>
        <div class="legend">
          <span class="swatch"><i style="background:#ab4606;width:9px;height:9px;border-radius:50%"></i>Oct–Nov (23)</span>
          <span class="swatch"><i style="background:#00745d;width:9px;height:9px;border-radius:50%"></i>Dec–Mar (69)</span>
          <span class="swatch"><i style="background:#3e54a9;width:9px;height:9px;border-radius:50%"></i>Apr–Jul (8)</span>
        </div>
        <div class="svg-wrap" id="peaks-chart"></div>
      </div>
      <div>
        <h3 style="margin:0 0 6px;font-size:14px">Seasonal Flood Summary (100 Fixed Centers)</h3>
        <div class="table-scroll">
          <table id="floods-table">
            <thead><tr><th>Group</th><th>n</th><th>D6 ±1d</th><th>D6+cpm</th><th>HSB+cpm</th><th>7d Vol (D6→HSB+cpm)</th><th>3d Tail</th><th>Missed</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- SECTION 4: MONTHLY CYCLE & ANNUAL WATER BUDGET -->
  <section class="card">
    <h2>4. Monthly Cycle, Annual Water Budget &amp; Dry-Week Low Flows (1982–2002)</h2>
    <div class="controls">
      <div class="pill-group">
        <button class="pill active" data-cycle="q">Monthly Discharge (m³/s)</button>
        <button class="pill" data-cycle="soil">Profile Soil Water (mm)</button>
        <button class="pill" data-cycle="flux">HSB+cpm − D6+cpm Shift (mm/mo)</button>
      </div>
    </div>
    <div class="svg-wrap" id="cycle-chart"></div>
    <div class="table-scroll" style="margin-top:12px">
      <table id="budget-table">
        <thead><tr><th>Model (1982–2002 annual)</th><th>Cap (mm)</th><th>ET</th><th>Surface</th><th>Lateral</th><th>Deep (% base)</th><th>Sep Soil</th><th>Dry 284w Q (obs 0.272)</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 5: SPATIAL HSB EFFECT UNDER CPM & CLOSURE -->
  <section class="card">
    <h2>5. Spatial HSB Effect Under Rock-Corrected Porosity (<code>hsb_cpm − d6_cpm</code>) &amp; Closure</h2>
    <div class="grid-2">
      <div>
        <h3 style="margin:0 0 4px;font-size:13.5px">By Slope Class (mm/yr; Nov99 mm)</h3>
        <table id="slope-bins-table">
          <thead><tr><th>Slope</th><th>Hills</th><th>km²</th><th>ΔSurf</th><th>ΔLat</th><th>ΔDeep</th><th>ΔSep</th><th>ΔNov99</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
      <div>
        <h3 style="margin:0 0 4px;font-size:13.5px">By Mapped Bedrock K (mm/yr; Nov99 mm)</h3>
        <table id="k-bins-table">
          <thead><tr><th>Bedrock K</th><th>Hills</th><th>km²</th><th>ΔSurf</th><th>ΔLat</th><th>ΔDeep</th><th>ΔSep</th><th>ΔNov99</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
    <h3 style="margin:16px 0 4px;font-size:14px">Five-Ledger Closure &amp; Compute Cost (All 4 Matched Apple M4 Arms)</h3>
    <table id="closure-table">
      <thead><tr><th>Arm (864 hills, 371 reaches, 24 yr)</th><th>PorosityCap</th><th>Max 5-Ledger Peak (m³)</th><th>Channel Res (m³)</th><th>Hill CPU</th><th>Route CPU (Wall)</th><th>Total CPU</th></tr></thead>
      <tbody></tbody>
    </table>
    <div class="downloads" id="downloads"></div>
  </section>
</main>

<script id="study-data" type="application/json">{payload_json}</script>
<script>
{js_code}
</script>
</body>
</html>
"""


def main() -> None:
    out = HERE / "cedar-hsb.html"
    html = build_html()
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out} ({len(html):,} bytes)", flush=True)


if __name__ == "__main__":
    main()
