"""Build standalone offline interactive HTML report for Cedar Creek HSB evaluation."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]


def df_records(path: Path, round_map: dict[str, int] | None = None) -> list[dict]:
    df = pd.read_csv(path)
    if round_map:
        for col, n in round_map.items():
            if col in df.columns:
                df[col] = df[col].round(n)
    return json.loads(df.to_json(orient="records", double_precision=8))


def build_bins(hills: pd.DataFrame) -> dict[str, list[dict]]:
    h = hills.copy()
    h["d_surf"] = h["surface_yr_hsb"] - h["surface_yr_d6"]
    h["d_lat"] = h["lateral_yr_hsb"] - h["lateral_yr_d6"]
    h["d_deep"] = h["deep_yr_hsb"] - h["deep_yr_d6"]
    h["d_sept"] = h["sept_soil_hsb"] - h["sept_soil_d6"]
    h["d_del94"] = (
        h["surf_1994_hsb"] + h["lat_1994_hsb"] + h["base_1994_hsb"]
    ) - (h["surf_1994_d6"] + h["lat_1994_d6"] + h["base_1994_d6"])
    h["d_del99"] = (
        h["surf_1999_hsb"] + h["lat_1999_hsb"] + h["base_1999_hsb"]
    ) - (h["surf_1999_d6"] + h["lat_1999_d6"] + h["base_1999_d6"])

    def summarize(group_col, labels=None):
        rows = []
        for idx, (k, g) in enumerate(h.groupby(group_col, observed=False)):
            if len(g) == 0:
                continue
            w = g["area"].to_numpy()
            rows.append(
                {
                    "bin": labels[idx] if labels else str(k),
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
        "slope": summarize(
            "slope_bin", ["0–15%", "15–30%", "30–45%", "45–60%"]
        ),
        "bedrock": summarize(
            "k_bin",
            ["≤ 0.01 mm/h", "0.01–0.05 mm/h", "0.05–0.10 mm/h", "0.10–0.25 mm/h"],
        ),
        "ofes": summarize("ofes", ["1 OFE", "2 OFEs", "3 OFEs", "4 OFEs", "5 OFEs"]),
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
            "d_surf": (hills_df["surface_yr_hsb"] - hills_df["surface_yr_d6"]).round(1),
            "d_lat": (hills_df["lateral_yr_hsb"] - hills_df["lateral_yr_d6"]).round(1),
            "d_deep": (hills_df["deep_yr_hsb"] - hills_df["deep_yr_d6"]).round(1),
            "d_sept": (hills_df["sept_soil_hsb"] - hills_df["sept_soil_d6"]).round(1),
            "d_del94": (
                (hills_df["surf_1994_hsb"] + hills_df["lat_1994_hsb"] + hills_df["base_1994_hsb"])
                - (hills_df["surf_1994_d6"] + hills_df["lat_1994_d6"] + hills_df["base_1994_d6"])
            ).round(1),
            "d_del99": (
                (hills_df["surf_1999_hsb"] + hills_df["lat_1999_hsb"] + hills_df["base_1999_hsb"])
                - (hills_df["surf_1999_d6"] + hills_df["lat_1999_d6"] + hills_df["base_1999_d6"])
            ).round(1),
            "surf_d6": hills_df["surface_yr_d6"].round(1),
            "surf_hsb": hills_df["surface_yr_hsb"].round(1),
            "lat_d6": hills_df["lateral_yr_d6"].round(1),
            "lat_hsb": hills_df["lateral_yr_hsb"].round(1),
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
        "profile_meta": {
            "depth_mm": 1588.6,
            "porosity_cap_mm": 1014.7,
            "fc_store_mm": 236.6,
            "wp_store_mm": 93.5,
            "drainable_mm": 778.1,
            "layers": 7425,
            "rock_mean_pct": 56.9,
            "rock_median_pct": 67.5,
            "rock_p90_pct": 71.1,
            "rock_gt50_pct": 66.3,
        },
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
.hero {
  background: white;
  border: 1px solid var(--rule);
  border-radius: 10px;
  padding: 20px 24px;
  margin-bottom: 18px;
}
.hero h1 { margin: 0 0 8px; }
.hero .subtitle { color: var(--muted); margin: 0 0 14px; font-size: 14.5px; }
.verdict {
  background: #fdf6ef;
  border-left: 4px solid var(--amber);
  padding: 12px 16px;
  border-radius: 6px;
  margin-top: 12px;
  font-size: 14px;
}
.verdict strong { color: var(--ink); }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
  gap: 12px;
  margin-bottom: 18px;
}
.kpi {
  background: white;
  border: 1px solid var(--rule);
  border-radius: 8px;
  padding: 13px 15px;
}
.kpi .label { font-size: 11.5px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); font-weight: 600; }
.kpi .val { font-size: 21px; font-weight: 700; margin: 4px 0 3px; color: var(--ink); }
.kpi .sub { font-size: 12px; color: var(--muted); }
.kpi.teal .val { color: var(--rust); }
.kpi.amber .val { color: var(--amber); }
.card {
  background: white;
  border: 1px solid var(--rule);
  border-radius: 10px;
  padding: 18px 22px;
  margin-bottom: 18px;
}
.card h2 { margin: 0 0 6px; }
.card .lead { color: var(--muted); margin: 0 0 14px; font-size: 13.5px; }
.controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  margin-bottom: 12px;
}
.pill-group { display: flex; flex-wrap: wrap; gap: 6px; }
.pill {
  padding: 5px 10px;
  font-size: 12.5px;
  border-radius: 999px;
  border: 1px solid #9fb3b7;
  background: white;
}
.pill.active {
  background: var(--pine);
  border-color: var(--pine);
  color: white;
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 12.5px;
  color: var(--muted);
  margin-bottom: 8px;
  align-items: center;
}
.swatch { display: inline-flex; align-items: center; gap: 6px; }
.swatch i { display: inline-block; width: 18px; height: 3px; border-radius: 2px; }
.swatch i.dashed { background: none !important; border-top: 2.5px dashed var(--amber); height: 0; }
.swatch i.dotted { background: none !important; border-top: 2.5px dotted var(--native); height: 0; }
.svg-wrap { position: relative; width: 100%; overflow-x: auto; }
.svg-wrap svg { width: 100%; height: auto; display: block; }
.tooltip {
  position: absolute;
  pointer-events: none;
  background: rgba(18, 47, 57, 0.96);
  color: white;
  padding: 8px 11px;
  border-radius: 6px;
  font-size: 12px;
  line-height: 1.45;
  box-shadow: 0 4px 16px rgba(0,0,0,0.22);
  display: none;
  z-index: 20;
  max-width: 280px;
}
.storm-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
  gap: 10px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--rule);
}
.mini { background: #f7fafa; border: 1px solid #e1eaec; border-radius: 6px; padding: 9px 11px; }
.mini .k { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .03em; }
.mini .v { font-size: 15.5px; font-weight: 700; margin-top: 2px; }
.mini .d { font-size: 11.5px; color: var(--muted); margin-top: 1px; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 860px) { .grid-2 { grid-template-columns: 1fr; } }
table { width: 100%; border-collapse: collapse; font-size: 12.8px; margin-top: 8px; }
th, td { padding: 6px 8px; border-bottom: 1px solid #e3ecee; text-align: right; white-space: nowrap; }
th:first-child, td:first-child { text-align: left; }
thead th { background: #f4f8f8; font-weight: 650; color: var(--ink); border-bottom: 2px solid var(--rule); }
tbody tr:hover { background: #f2f9f7; }
tbody tr.clickable { cursor: pointer; }
tbody tr.selected { background: #e6f4f0; font-weight: 600; }
.neg { color: #a83219; }
.pos { color: #006755; }
.callout {
  background: #f0f7f6;
  border-left: 4px solid var(--pine);
  padding: 12px 15px;
  border-radius: 6px;
  margin-top: 12px;
  font-size: 13.5px;
}
.callout.warn { background: #fdf6ef; border-left-color: var(--amber); }
.downloads { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
.table-scroll { overflow-x: auto; max-height: 440px; }
"""

    js_code = r"""
const DATA = JSON.parse(document.getElementById("study-data").textContent);

const COL = {
  obs: "#172f39",
  d6: "#ab4606",
  hsb: "#00745d",
  half: "#3e54a9",
  both: "#6e40aa",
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

// =========================================================================
// 1. AUTUMN FLOOD EXPLORER (All 23 Oct-Nov storms)
// =========================================================================
const autumnEvents = DATA.events
  .filter(e => e.model === "d6" && e.is_autumn === 1)
  .map(e => {
    const h = DATA.events.find(x => x.model === "hsb" && x.date === e.date);
    const c = DATA.events.find(x => x.model === "d7b_half" && x.date === e.date);
    const g = DATA.events.find(x => x.model === "d7b_both" && x.date === e.date);
    return { d6: e, hsb: h, half: c, both: g };
  })
  .sort((a, b) => b.d6.obs - a.d6.obs);

let selectedEvent = "1994-10-27";
let lowerMode = "soil"; // soil | tsw | flux
let showD7b = false;

function initStormControls() {
  const sel = document.getElementById("storm-select");
  autumnEvents.forEach(ev => {
    const opt = document.createElement("option");
    opt.value = ev.d6.date;
    opt.textContent = `${ev.d6.date} · Obs ${fmt(ev.d6.obs, 1)} m³/s (D6 ${fmt(ev.d6.best, 1)}, HSB ${fmt(ev.hsb.best, 1)})`;
    sel.appendChild(opt);
  });
  sel.value = selectedEvent;
  sel.addEventListener("change", () => { selectedEvent = sel.value; renderStormExplorer(); renderAutumnTable(); });

  const featured = ["1994-10-27", "1999-11-25", "1995-11-11", "1995-11-28", "1985-11-07", "1984-11-03", "1991-11-05", "2000-10-01"];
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
  document.getElementById("toggle-d7b").addEventListener("change", (e) => {
    showD7b = e.target.checked;
    renderStormExplorer();
  });
}

function renderStormExplorer() {
  document.querySelectorAll("#storm-pills .pill").forEach(b => b.classList.toggle("active", b.dataset.date === selectedEvent));
  const rows = DATA.windows.filter(w => w.event === selectedEvent).sort((a, b) => a.offset - b.offset);
  const ev = autumnEvents.find(x => x.d6.date === selectedEvent);
  const wrap = document.getElementById("storm-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 960, H = 430;
  const ml = 62, mr = 58, mt = 24, midGap = 38, mb = 36;
  const topH = 200, botH = 132;
  const topY0 = mt, topY1 = mt + topH;
  const botY0 = topY1 + midGap, botY1 = botY0 + botH;
  const plotW = W - ml - mr;

  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const xPos = i => ml + (i / (rows.length - 1)) * plotW;

  // Highlight 7-day scoring window (offsets -3..+3)
  svg.appendChild(svgEl("rect", {
    x: xPos(4), y: topY0, width: xPos(10) - xPos(4), height: topH,
    fill: "#f0f7f6", opacity: 0.75
  }));
  svg.appendChild(svgEl("rect", {
    x: xPos(4), y: botY0, width: xPos(10) - xPos(4), height: botH,
    fill: "#f0f7f6", opacity: 0.75
  }));

  // Top panel: Discharge + inverted liquid bars
  let maxQ = Math.max(
    ...rows.map(r => Math.max(r.obs, r.d6_q, r.hsb_q, showD7b ? Math.max(r.d7b_half_q, r.d7b_both_q) : 0))
  ) * 1.12;
  maxQ = Math.max(maxQ, 5);
  const maxLiq = Math.max(10, ...rows.map(r => r.liquid)) * 1.25;
  const yQ = v => topY1 - (v / maxQ) * topH;
  const yL = v => topY0 + (v / maxLiq) * (topH * 0.42);

  // Horizontal grid lines (top)
  for (let k = 0; k <= 4; k++) {
    const val = (maxQ * k) / 4;
    const y = yQ(val);
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: y + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(val, 1)));
  }
  svg.appendChild(svgEl("text", { x: 14, y: topY0 + topH / 2, transform: `rotate(-90 14 ${topY0 + topH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11.5, "font-weight": 600 }, "Discharge (m³/s)"));
  svg.appendChild(svgEl("text", { x: W - 12, y: topY0 + 44, transform: `rotate(90 ${W - 12} ${topY0 + 44})`, "text-anchor": "middle", fill: "#3d7a98", "font-size": 10.5 }, "Liquid (mm/d)"));
  svg.appendChild(svgEl("text", { x: xPos(7), y: topY0 - 7, "text-anchor": "middle", fill: COL.muted, "font-size": 11 }, "7-day storm scoring window (t−3 to t+3)"));

  // Inverted liquid bars
  const barW = Math.max(12, plotW / rows.length * 0.55);
  rows.forEach((r, i) => {
    const h = yL(r.liquid) - topY0;
    if (h > 0.5) {
      svg.appendChild(svgEl("rect", {
        x: xPos(i) - barW / 2, y: topY0, width: barW, height: h,
        fill: COL.rain, opacity: 0.35, rx: 1.5
      }));
    }
  });
  for (const frac of [0, 0.5, 1]) {
    const v = maxLiq * frac;
    svg.appendChild(svgEl("text", { x: W - mr + 6, y: topY0 + frac * topH * 0.42 + 4, fill: "#3d7a98", "font-size": 10 }, fmt(v, 0)));
  }

  const drawLine = (pts, color, width, dash = null) => {
    const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
    const attrs = { d, fill: "none", stroke: color, "stroke-width": width, "stroke-linejoin": "round", "stroke-linecap": "round" };
    if (dash) attrs["stroke-dasharray"] = dash;
    svg.appendChild(svgEl("path", attrs));
  };

  if (showD7b) {
    drawLine(rows.map((r, i) => [xPos(i), yQ(r.d7b_half_q)]), COL.half, 1.8, "3,3");
    drawLine(rows.map((r, i) => [xPos(i), yQ(r.d7b_both_q)]), COL.both, 1.8, "2,4");
  }
  drawLine(rows.map((r, i) => [xPos(i), yQ(r.obs)]), COL.obs, 2.6);
  drawLine(rows.map((r, i) => [xPos(i), yQ(r.d6_q)]), COL.d6, 2.4, "6,3");
  drawLine(rows.map((r, i) => [xPos(i), yQ(r.hsb_q)]), COL.hsb, 2.5);

  // Peak center vertical marker
  svg.appendChild(svgEl("line", { x1: xPos(7), x2: xPos(7), y1: topY0, y2: botY1, stroke: "#9fb3b7", "stroke-dasharray": "3,3" }));

  // Bottom panel
  if (lowerMode === "soil" || lowerMode === "tsw") {
    const kD6 = lowerMode === "soil" ? "d6_soil" : "d6_toe_tsw";
    const kHsb = lowerMode === "soil" ? "hsb_soil" : "hsb_toe_tsw";
    const vals = rows.flatMap(r => [r[kD6], r[kHsb]]);
    let lo = Math.min(...vals), hi = Math.max(...vals);
    const pad = Math.max((hi - lo) * 0.14, lowerMode === "soil" ? 15 : 1.5);
    lo = Math.max(0, lo - pad); hi = hi + pad;
    const yB = v => botY1 - ((v - lo) / (hi - lo)) * botH;
    for (let k = 0; k <= 3; k++) {
      const v = lo + ((hi - lo) * k) / 3;
      const y = yB(v);
      svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: COL.grid }));
      svg.appendChild(svgEl("text", { x: ml - 8, y: y + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, lowerMode === "soil" ? 0 : 1)));
    }
    svg.appendChild(svgEl("text", { x: 14, y: botY0 + botH / 2, transform: `rotate(-90 14 ${botY0 + botH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, lowerMode === "soil" ? "Profile Soil (mm)" : "Toe Top-100mm TSW (mm)"));
    drawLine(rows.map((r, i) => [xPos(i), yB(r[kD6])]), COL.d6, 2.3, "6,3");
    drawLine(rows.map((r, i) => [xPos(i), yB(r[kHsb])]), COL.hsb, 2.5);
  } else {
    // Flux breakdown: D6 surface/lateral vs HSB surface/lateral
    const maxF = Math.max(5, ...rows.map(r => Math.max(r.d6_surf, r.hsb_surf, r.d6_lat, r.hsb_lat))) * 1.15;
    const yB = v => botY1 - (v / maxF) * botH;
    for (let k = 0; k <= 3; k++) {
      const v = (maxF * k) / 3;
      const y = yB(v);
      svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: COL.grid }));
      svg.appendChild(svgEl("text", { x: ml - 8, y: y + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, 1)));
    }
    svg.appendChild(svgEl("text", { x: 14, y: botY0 + botH / 2, transform: `rotate(-90 14 ${botY0 + botH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, "Surf & Lat (mm/d)"));
    drawLine(rows.map((r, i) => [xPos(i), yB(r.d6_surf)]), COL.d6, 2.2, "6,3");
    drawLine(rows.map((r, i) => [xPos(i), yB(r.hsb_surf)]), COL.hsb, 2.4);
    drawLine(rows.map((r, i) => [xPos(i), yB(r.d6_lat)]), "#d9822b", 1.7, "2,3");
    drawLine(rows.map((r, i) => [xPos(i), yB(r.hsb_lat)]), "#1a9e84", 1.8, "2,3");
    svg.appendChild(svgEl("text", { x: ml + 8, y: botY0 + 13, fill: COL.muted, "font-size": 10.5 }, "Solid/dashed = Surface runoff (D6 amber, HSB teal) · Dotted = Lateral subsurface flow"));
  }

  // X-axis dates
  rows.forEach((r, i) => {
    if (i % 2 === 0 || i === 7) {
      svg.appendChild(svgEl("text", { x: xPos(i), y: botY1 + 18, "text-anchor": "middle", fill: i === 7 ? COL.ink : COL.muted, "font-size": 10.5, "font-weight": i === 7 ? 700 : 400 }, r.date.slice(5)));
    }
  });

  // Hover crosshair + hit zones
  const hoverLine = svgEl("line", { x1: 0, x2: 0, y1: topY0, y2: botY1, stroke: COL.ink, "stroke-width": 1, opacity: 0 });
  svg.appendChild(hoverLine);
  rows.forEach((r, i) => {
    const bw = plotW / rows.length;
    const hit = svgEl("rect", { x: xPos(i) - bw / 2, y: topY0, width: bw, height: botY1 - topY0, fill: "transparent" });
    hit.addEventListener("mousemove", (e) => {
      hoverLine.setAttribute("x1", xPos(i));
      hoverLine.setAttribute("x2", xPos(i));
      hoverLine.setAttribute("opacity", 0.45);
      tip.style.display = "block";
      tip.innerHTML =
        `<b>${r.date}</b> (t${r.offset >= 0 ? "+" : ""}${r.offset}d)<br>` +
        `Obs: <b>${fmt(r.obs, 2)}</b> · D6: <b>${fmt(r.d6_q, 2)}</b> · HSB: <b>${fmt(r.hsb_q, 2)}</b> m³/s<br>` +
        `Liquid: ${fmt(r.liquid, 1)} mm/d · SWE: ${fmt(r.swe, 1)} mm<br>` +
        `Soil: D6 ${fmt(r.d6_soil, 1)} / HSB ${fmt(r.hsb_soil, 1)} mm (${fmtSign(r.hsb_soil - r.d6_soil, 1)})<br>` +
        `Toe TSW: D6 ${fmt(r.d6_toe_tsw, 2)} / HSB ${fmt(r.hsb_toe_tsw, 2)} mm<br>` +
        `Surf: ${fmt(r.d6_surf, 1)}→${fmt(r.hsb_surf, 1)} · Lat: ${fmt(r.d6_lat, 1)}→${fmt(r.hsb_lat, 1)} mm`;
      const rect = wrap.getBoundingClientRect();
      const left = Math.min(rect.width - 275, Math.max(8, e.clientX - rect.left + 14));
      tip.style.left = left + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 20) + "px";
    });
    hit.addEventListener("mouseleave", () => { hoverLine.setAttribute("opacity", 0); tip.style.display = "none"; });
    svg.appendChild(hit);
  });

  wrap.appendChild(svg);

  // Update storm water-balance cards
  const d = ev.d6, h = ev.hsb;
  const absPctD6 = d.week_liquid > 0 ? 100 * d.soil_change / d.week_liquid : 0;
  const absPctHsb = h.week_liquid > 0 ? 100 * h.soil_change / h.week_liquid : 0;
  document.getElementById("storm-cards").innerHTML = `
    <div class="mini"><div class="k">Observed vs Modeled Peak</div><div class="v">${fmt(d.obs, 2)} m³/s</div><div class="d">D6 ${fmt(d.best, 2)} → HSB ${fmt(h.best, 2)} (${fmtSign(h.best - d.best, 2)})</div></div>
    <div class="mini"><div class="k">7-Day Runoff Volume</div><div class="v">${fmt(d.week_obs_mm, 1)} mm obs</div><div class="d">D6 ${fmt(d.week_sim_mm, 1)} → HSB ${fmt(h.week_sim_mm, 1)} mm (${fmtSign(h.week_sim_mm - d.week_sim_mm, 1)})</div></div>
    <div class="mini"><div class="k">Opening Soil (t−4d)</div><div class="v">${fmt(d.opening_soil, 1)} → ${fmt(h.opening_soil, 1)} mm</div><div class="d">HSB ${fmtSign(h.opening_soil - d.opening_soil, 1)} mm · Toe TSW ${fmt(d.opening_toe_tsw, 1)}→${fmt(h.opening_toe_tsw, 1)}</div></div>
    <div class="mini"><div class="k">Storm Liquid & Uptake</div><div class="v">${fmt(d.week_liquid, 1)} mm liquid</div><div class="d">Soil absorbed: D6 ${fmt(d.soil_change, 1)} (${fmt(absPctD6, 0)}%) · HSB ${fmt(h.soil_change, 1)} (${fmt(absPctHsb, 0)}%)</div></div>
    <div class="mini"><div class="k">Surface Return (7 d)</div><div class="v">${fmt(d.week_surface, 1)} → ${fmt(h.week_surface, 1)} mm</div><div class="d">Change: ${fmtSign(h.week_surface - d.week_surface, 2)} mm</div></div>
    <div class="mini"><div class="k">Lateral & Deep (7 d)</div><div class="v">Lat ${fmt(d.week_lateral, 1)}→${fmt(h.week_lateral, 1)} mm</div><div class="d">ΔLat ${fmtSign(h.week_lateral - d.week_lateral, 2)} · ΔDeep ${fmtSign(h.week_deep - d.week_deep, 2)} mm</div></div>
  `;
}

// =========================================================================
// 2. AUTUMN REGIME TRANSITION SCATTER + 23-EVENT TABLE
// =========================================================================
function renderAutumnRegime() {
  const wrap = document.getElementById("regime-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 560, H = 310, ml = 56, mr = 20, mt = 18, mb = 44;
  const pW = W - ml - mr, pH = H - mt - mb;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });

  const xMin = 280, xMax = 1000;
  const yMin = -14, yMax = 11;
  const xP = v => ml + ((v - xMin) / (xMax - xMin)) * pW;
  const yP = v => mt + pH - ((v - yMin) / (yMax - yMin)) * pH;

  // Shaded dry-autumn vs wet-autumn regime
  svg.appendChild(svgEl("rect", { x: ml, y: mt, width: xP(675) - ml, height: pH, fill: "#fdf6ef", opacity: 0.75 }));
  svg.appendChild(svgEl("text", { x: ml + 8, y: mt + 15, fill: COL.amber, "font-size": 10.5, "font-weight": 600 }, "Dry early autumn (ΔLat ≤ 0, ΔSurf < 0)"));
  svg.appendChild(svgEl("text", { x: xP(685), y: mt + 15, fill: COL.hsb, "font-size": 10.5, "font-weight": 600 }, "Wet late autumn (Surf → Lat)"));

  for (const yv of [-12, -8, -4, 0, 4, 8]) {
    const y = yP(yv);
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: yv === 0 ? COL.axis : COL.grid, "stroke-width": yv === 0 ? 1.4 : 1 }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: y + 4, "text-anchor": "end", fill: COL.muted, "font-size": 10.5 }, fmtSign(yv, 0)));
  }
  for (const xv of [300, 450, 600, 750, 900]) {
    const x = xP(xv);
    svg.appendChild(svgEl("line", { x1: x, x2: x, y1: mt, y2: mt + pH, stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x, y: mt + pH + 16, "text-anchor": "middle", fill: COL.muted, "font-size": 10.5 }, xv));
  }
  svg.appendChild(svgEl("text", { x: ml + pW / 2, y: H - 6, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, "Opening D6 Soil Water at t−4 days (mm)"));
  svg.appendChild(svgEl("text", { x: 14, y: mt + pH / 2, transform: `rotate(-90 14 ${mt + pH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, "7-Day Flux Shift HSB − D6 (mm)"));

  autumnEvents.forEach(ev => {
    const x = xP(ev.d6.opening_soil);
    const dSurf = ev.hsb.week_surface - ev.d6.week_surface;
    const dLat = ev.hsb.week_lateral - ev.d6.week_lateral;
    svg.appendChild(svgEl("line", { x1: x, x2: x, y1: yP(dSurf), y2: yP(dLat), stroke: "#b7c9cc", "stroke-width": 1.3 }));

    for (const [val, color, label] of [[dSurf, COL.d6, "ΔSurface"], [dLat, COL.hsb, "ΔLateral"]]) {
      const c = svgEl("circle", { cx: x, cy: yP(val), r: ev.d6.date === "1994-10-27" || ev.d6.date === "1999-11-25" ? 5.5 : 4, fill: color, stroke: "white", "stroke-width": 1.2, style: "cursor:pointer" });
      c.addEventListener("mousemove", e => {
        tip.style.display = "block";
        tip.innerHTML = `<b>${ev.d6.date}</b> (Obs ${fmt(ev.d6.obs, 1)} m³/s)<br>Opening soil: ${fmt(ev.d6.opening_soil, 1)} mm (HSB ${fmtSign(ev.hsb.opening_soil - ev.d6.opening_soil, 1)})<br>ΔSurface: <b>${fmtSign(dSurf, 2)} mm</b><br>ΔLateral: <b>${fmtSign(dLat, 2)} mm</b><br>ΔPeak: <b>${fmtSign(ev.hsb.best - ev.d6.best, 2)} m³/s</b>`;
        const rect = wrap.getBoundingClientRect();
        tip.style.left = Math.min(rect.width - 230, Math.max(8, e.clientX - rect.left + 12)) + "px";
        tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
      });
      c.addEventListener("mouseleave", () => { tip.style.display = "none"; });
      c.addEventListener("click", () => {
        selectedEvent = ev.d6.date;
        document.getElementById("storm-select").value = selectedEvent;
        renderStormExplorer();
        renderAutumnTable();
      });
      svg.appendChild(c);
    }
    if (ev.d6.date === "1994-10-27" || ev.d6.date === "1999-11-25" || ev.d6.date === "1995-11-28") {
      svg.appendChild(svgEl("text", { x: x + 6, y: yP(dSurf) + 4, fill: COL.ink, "font-size": 9.8, "font-weight": 600 }, ev.d6.date.slice(0, 7)));
    }
  });
  wrap.appendChild(svg);
}

function renderAutumnTable() {
  const tbody = document.querySelector("#autumn-table tbody");
  tbody.innerHTML = "";
  autumnEvents.forEach(ev => {
    const d = ev.d6, h = ev.hsb;
    const tr = document.createElement("tr");
    tr.className = "clickable" + (d.date === selectedEvent ? " selected" : "");
    tr.innerHTML = `
      <td>${d.date}</td>
      <td>${fmt(d.obs, 2)}</td>
      <td>${fmt(d.best, 2)}</td>
      <td>${fmt(h.best, 2)}</td>
      <td class="${h.best < d.best ? "neg" : "pos"}">${fmtSign(h.best - d.best, 2)}</td>
      <td>${fmt(d.week_obs_mm, 1)}</td>
      <td>${fmt(d.week_sim_mm, 1)}</td>
      <td>${fmt(h.week_sim_mm, 1)}</td>
      <td>${fmt(d.week_liquid, 1)}</td>
      <td>${fmt(d.opening_soil, 0)}</td>
      <td class="neg">${fmtSign(h.opening_soil - d.opening_soil, 1)}</td>
      <td class="neg">${fmtSign(h.week_surface - d.week_surface, 2)}</td>
      <td class="${h.week_lateral >= d.week_lateral ? "pos" : "neg"}">${fmtSign(h.week_lateral - d.week_lateral, 2)}</td>
    `;
    tr.addEventListener("click", () => {
      selectedEvent = d.date;
      document.getElementById("storm-select").value = selectedEvent;
      renderStormExplorer();
      renderAutumnTable();
      document.getElementById("storm-explorer").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    tbody.appendChild(tr);
  });
}

// =========================================================================
// 3. 100 FIXED GAUGE PEAKS SCATTER + SUMMARY TABLE
// =========================================================================
let peakModel = "hsb";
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
  // 1:1 and 1:2 lines
  svg.appendChild(svgEl("line", { x1: xP(0), y1: yP(0), x2: xP(maxV), y2: yP(maxV), stroke: COL.axis, "stroke-dasharray": "4,3" }));
  svg.appendChild(svgEl("line", { x1: xP(0), y1: yP(0), x2: xP(maxV), y2: yP(maxV / 2), stroke: "#d09e86", "stroke-dasharray": "2,4" }));
  svg.appendChild(svgEl("text", { x: xP(38), y: yP(39), fill: COL.muted, "font-size": 10 }, "1:1"));
  svg.appendChild(svgEl("text", { x: xP(38), y: yP(17.5), fill: "#a85c3a", "font-size": 10 }, "50% missed"));
  svg.appendChild(svgEl("text", { x: ml + pW / 2, y: H - 6, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, "Observed Daily Peak (m³/s)"));
  svg.appendChild(svgEl("text", { x: 14, y: mt + pH / 2, transform: `rotate(-90 14 ${mt + pH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, `Simulated ±1d Peak (${peakModel.toUpperCase()}, m³/s)`));

  const sColor = { "Oct–Nov": "#ab4606", "Dec–Mar": "#00745d", "Apr–Jul": "#3e54a9" };
  const rows = DATA.events.filter(e => e.model === peakModel);
  const ctrl = Object.fromEntries(DATA.events.filter(e => e.model === "d6").map(e => [e.date, e]));

  rows.forEach(r => {
    const c = svgEl("circle", {
      cx: xP(r.obs), cy: yP(r.best), r: r.season_group === "Oct–Nov" ? 4.8 : 3.6,
      fill: sColor[r.season_group], opacity: r.season_group === "Oct–Nov" ? 0.92 : 0.62,
      stroke: "white", "stroke-width": 1
    });
    c.addEventListener("mousemove", e => {
      const d = ctrl[r.date];
      tip.style.display = "block";
      tip.innerHTML = `<b>${r.date}</b> (${r.season_group})<br>Obs: <b>${fmt(r.obs, 2)} m³/s</b><br>D6 ±1d: ${fmt(d.best, 2)} · ${peakModel.toUpperCase()} ±1d: <b>${fmt(r.best, 2)} m³/s</b><br>7d Vol: ${fmt(r.week_sim_mm, 1)} vs ${fmt(r.week_obs_mm, 1)} mm obs`;
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 240, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    c.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    svg.appendChild(c);
  });
  wrap.appendChild(svg);
}

// =========================================================================
// 4. MONTHLY CYCLE & SEASONAL WATER BALANCE
// =========================================================================
let cycleMode = "q"; // q | soil | toe_tsw | flux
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
  const obs = byM("obs"), d6 = byM("d6"), hsb = byM("hsb"), half = byM("d7b_half");
  const xP = i => ml + (i / 11) * pW;

  let lo = 0, hi = 3.5, yLabel = "Mean Discharge (m³/s)";
  let series = [];
  if (cycleMode === "q") {
    lo = 0; hi = 3.4; yLabel = "Mean Discharge (m³/s)";
    series = [
      { name: "Observed", col: COL.obs, w: 2.6, dash: null, vals: months.map((_, i) => obs[i + 1].q) },
      { name: "D6 control", col: COL.d6, w: 2.4, dash: "6,3", vals: months.map((_, i) => d6[i + 1].q) },
      { name: "HSB", col: COL.hsb, w: 2.5, dash: null, vals: months.map((_, i) => hsb[i + 1].q) },
      { name: "D7b C (×0.125)", col: COL.half, w: 1.7, dash: "3,3", vals: months.map((_, i) => half[i + 1].q) },
    ];
  } else if (cycleMode === "soil") {
    lo = 400; hi = 960; yLabel = "Mean Profile Soil Water (mm)";
    series = [
      { name: "D6 control", col: COL.d6, w: 2.4, dash: "6,3", vals: months.map((_, i) => d6[i + 1].soil) },
      { name: "HSB", col: COL.hsb, w: 2.5, dash: null, vals: months.map((_, i) => hsb[i + 1].soil) },
    ];
  } else if (cycleMode === "toe_tsw") {
    lo = 20; hi = 43; yLabel = "Mean Toe Top-100mm TSW (mm)";
    series = [
      { name: "D6 control", col: COL.d6, w: 2.4, dash: "6,3", vals: months.map((_, i) => d6[i + 1].toe_tsw) },
      { name: "HSB", col: COL.hsb, w: 2.5, dash: null, vals: months.map((_, i) => hsb[i + 1].toe_tsw) },
    ];
  } else {
    lo = -30; hi = 25; yLabel = "Monthly Shift HSB − D6 (mm/mo)";
    series = [
      { name: "ΔSurface", col: COL.d6, w: 2.4, dash: null, vals: months.map((_, i) => hsb[i + 1].surface - d6[i + 1].surface) },
      { name: "ΔLateral", col: COL.hsb, w: 2.4, dash: null, vals: months.map((_, i) => hsb[i + 1].lateral - d6[i + 1].lateral) },
      { name: "ΔDeep", col: COL.half, w: 2.2, dash: "4,3", vals: months.map((_, i) => hsb[i + 1].deep - d6[i + 1].deep) },
    ];
  }
  const yP = v => mt + pH - ((v - lo) / (hi - lo)) * pH;

  // Shade Oct-Nov
  svg.appendChild(svgEl("rect", { x: xP(8.6), y: mt, width: xP(10.4) - xP(8.6), height: pH, fill: "#fdf6ef", opacity: 0.7 }));
  svg.appendChild(svgEl("text", { x: xP(9.5), y: mt + 13, "text-anchor": "middle", fill: COL.amber, "font-size": 10.5, "font-weight": 600 }, "Oct–Nov"));

  for (let k = 0; k <= 4; k++) {
    const v = lo + ((hi - lo) * k) / 4;
    const y = yP(v);
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: Math.abs(v) < 1e-6 ? COL.axis : COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: y + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, hi > 100 ? 0 : 1)));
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

// =========================================================================
// 5. 864-HILLSLOPE SPATIAL SCATTER
// =========================================================================
function renderHillsScatter() {
  const xKey = document.getElementById("hill-x").value;
  const yKey = document.getElementById("hill-y").value;
  const labels = {
    slope: "Mean Hillslope Slope (%)",
    k_bed: "Mapped Bedrock K (mm/h)",
    ofes: "Number of OFEs",
    area_ha: "Hillslope Area (ha)",
    d_surf: "ΔAnnual Surface Runoff (HSB − D6, mm/yr)",
    d_lat: "ΔAnnual Lateral Flow (HSB − D6, mm/yr)",
    d_deep: "ΔAnnual Deep Percolation (HSB − D6, mm/yr)",
    d_sept: "ΔSeptember Soil Water (HSB − D6, mm)",
    d_del94: "ΔOct 1994 Week Delivery (HSB − D6, mm)",
    d_del99: "ΔNov 1999 Week Delivery (HSB − D6, mm)",
  };
  const wrap = document.getElementById("hills-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 560, H = 310, ml = 58, mr = 18, mt = 16, mb = 44;
  const pW = W - ml - mr, pH = H - mt - mb;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });

  const xs = DATA.hills.map(h => h[xKey]);
  const ys = DATA.hills.map(h => h[yKey]);
  let xLo = Math.min(...xs), xHi = Math.max(...xs);
  let yLo = Math.min(...ys), yHi = Math.max(...ys);
  const xPad = (xHi - xLo) * 0.05 || 0.5;
  const yPad = (yHi - yLo) * 0.08 || 1;
  xLo -= xPad; xHi += xPad; yLo -= yPad; yHi += yPad;
  const xP = v => ml + ((v - xLo) / (xHi - xLo)) * pW;
  const yP = v => mt + pH - ((v - yLo) / (yHi - yLo)) * pH;

  for (let k = 0; k <= 4; k++) {
    const yv = yLo + ((yHi - yLo) * k) / 4;
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yP(yv), y2: yP(yv), stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: yP(yv) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 10.5 }, fmt(yv, Math.abs(yHi - yLo) < 20 ? 1 : 0)));
    const xv = xLo + ((xHi - xLo) * k) / 4;
    svg.appendChild(svgEl("line", { x1: xP(xv), x2: xP(xv), y1: mt, y2: mt + pH, stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: xP(xv), y: mt + pH + 16, "text-anchor": "middle", fill: COL.muted, "font-size": 10.5 }, fmt(xv, xKey === "k_bed" ? 2 : 0)));
  }
  if (yLo < 0 && yHi > 0) {
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yP(0), y2: yP(0), stroke: COL.axis, "stroke-dasharray": "4,3" }));
  }
  svg.appendChild(svgEl("text", { x: ml + pW / 2, y: H - 6, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, labels[xKey]));
  svg.appendChild(svgEl("text", { x: 14, y: mt + pH / 2, transform: `rotate(-90 14 ${mt + pH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, labels[yKey]));

  const kCol = k => k <= 0.01 ? "#172f39" : k <= 0.05 ? "#3e54a9" : k <= 0.10 ? "#00745d" : "#ab4606";
  DATA.hills.forEach(h => {
    const c = svgEl("circle", {
      cx: xP(h[xKey]), cy: yP(h[yKey]), r: Math.max(2.3, Math.min(5.5, Math.sqrt(h.area_ha) * 1.35)),
      fill: kCol(h.k_bed), opacity: 0.62
    });
    c.addEventListener("mousemove", e => {
      tip.style.display = "block";
      tip.innerHTML =
        `<b>Hill ${h.hill}</b> (${h.ofes} OFE · ${h.area_ha} ha)<br>` +
        `Slope: ${h.slope}% · Bedrock K: ${h.k_bed} mm/h<br>` +
        `ΔSurf: <b>${fmtSign(h.d_surf, 1)}</b> · ΔLat: <b>${fmtSign(h.d_lat, 1)}</b> · ΔDeep: <b>${fmtSign(h.d_deep, 1)}</b> mm/yr<br>` +
        `ΔSep Soil: ${fmtSign(h.d_sept, 1)} mm · ΔOct94: ${fmtSign(h.d_del94, 1)} · ΔNov99: ${fmtSign(h.d_del99, 1)} mm`;
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 250, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    c.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    svg.appendChild(c);
  });
  wrap.appendChild(svg);
}

// =========================================================================
// 6. POPULATE STATIC TABLES & DOWNLOADS
// =========================================================================
function populateTables() {
  // Fit table
  const mLabels = {
    d6: "Matched D6 control (198559ce)",
    hsb: "Candidate HSB semi-implicit",
    d7b_map: "Archived D7b A (map, ae3db413)",
    d7b_half: "Archived D7b C (K ×0.125)",
    d7b_both: "Archived D7b G (K ×0.125, A=25)",
  };
  const fitBody = document.querySelector("#fit-table tbody");
  const primary = DATA.fit.filter(r => r.step === "daily" && r.mask === "all" && r.period === "1982–2003");
  primary.forEach(r => {
    const tr = document.createElement("tr");
    if (r.model === "hsb") tr.style.background = "#eff8f6";
    tr.innerHTML = `<td><b>${mLabels[r.model]}</b></td><td>${fmt(r.nse, 4)}</td><td>${fmt(r.kge, 4)}</td><td><b>${fmt(r.joint, 4)}</b></td><td>${fmt(r.r, 4)}</td><td>${fmt(r.alpha, 4)}</td><td>${fmtSign(r.bias_pct, 2)}%</td><td>${fmt(r.rmse, 3)}</td>`;
    fitBody.appendChild(tr);
  });

  // Flood groups table
  const flBody = document.querySelector("#floods-table tbody");
  for (const grp of ["All 100 floods", "Oct–Nov (autumn)", "October only", "November only", "Dec–Mar (winter)", "Apr–Jul (spring)"]) {
    const d = DATA.floods.find(r => r.group === grp && r.model === "d6");
    const h = DATA.floods.find(r => r.group === grp && r.model === "hsb");
    const tr = document.createElement("tr");
    if (grp.startsWith("Oct")) tr.style.background = "#fdf6ef";
    tr.innerHTML = `<td><b>${grp}</b></td><td>${d.n}</td><td>${fmtSign(d.best_pct, 1)}%</td><td>${fmtSign(h.best_pct, 1)}%</td><td>${fmtSign(d.week_pct, 1)}%</td><td>${fmtSign(h.week_pct, 1)}%</td><td>${fmtSign(d.tail_pct, 1)}%</td><td>${fmtSign(h.tail_pct, 1)}%</td><td>${d.missed} → ${h.missed}</td>`;
    flBody.appendChild(tr);
  }

  // Budget table
  const bBody = document.querySelector("#budget-table tbody");
  for (const season of ["Annual", "Nov–Mar", "Apr–Jul", "Aug–Oct"]) {
    const o = DATA.budget.find(r => r.season === season && r.model === "obs");
    const d = DATA.budget.find(r => r.season === season && r.model === "d6");
    const h = DATA.budget.find(r => r.season === season && r.model === "hsb");
    bBody.innerHTML += `
      <tr>
        <td><b>${season}</b></td>
        <td>${fmt(o.outlet_mm, 1)}</td>
        <td>${fmt(d.outlet_mm, 1)} → ${fmt(h.outlet_mm, 1)}</td>
        <td>${fmt(d.et, 1)} → ${fmt(h.et, 1)}</td>
        <td>${fmt(d.surface, 1)} → ${fmt(h.surface, 1)} (<span class="neg">${fmtSign(h.surface - d.surface, 1)}</span>)</td>
        <td>${fmt(d.lateral, 1)} → ${fmt(h.lateral, 1)} (<span class="${h.lateral >= d.lateral ? "pos" : "neg"}">${fmtSign(h.lateral - d.lateral, 1)}</span>)</td>
        <td>${fmt(d.deep, 1)} → ${fmt(h.deep, 1)} (<span class="pos">${fmtSign(h.deep - d.deep, 1)}</span>)</td>
        <td>${fmt(d.soil, 1)} → ${fmt(h.soil, 1)}</td>
        <td>${fmt(d.toe_tsw, 2)} → ${fmt(h.toe_tsw, 2)}</td>
      </tr>`;
  }

  // Spatial bins tables
  const renderBinTable = (id, rows) => {
    const tb = document.querySelector(`#${id} tbody`);
    rows.forEach(r => {
      tb.innerHTML += `<tr><td><b>${r.bin}</b></td><td>${r.hills}</td><td>${fmt(r.area_km2, 2)}</td><td class="neg">${fmtSign(r.d_surf, 1)}</td><td class="pos">${fmtSign(r.d_lat, 1)}</td><td class="pos">${fmtSign(r.d_deep, 1)}</td><td class="${r.d_sept < 0 ? "neg" : "pos"}">${fmtSign(r.d_sept, 1)}</td><td>${fmtSign(r.d_del94, 1)}</td><td>${fmtSign(r.d_del99, 1)}</td></tr>`;
    });
  };
  renderBinTable("slope-bins-table", DATA.bins.slope);
  renderBinTable("k-bins-table", DATA.bins.bedrock);

  // Closure table
  const clBody = document.querySelector("#closure-table tbody");
  const d6c = DATA.closure.find(r => r.model === "d6");
  const hsbc = DATA.closure.find(r => r.model === "hsb");
  const rows = [
    ["Hillslopes / OFEs / Days", `${d6c.hills} / ${d6c.ofes} / ${d6c.days}`, `${hsbc.hills} / ${hsbc.ofes} / ${hsbc.days}`],
    ["Max 5-ledger daily balance peak (m³)", d6c.max_balance_m3.toExponential(3), hsbc.max_balance_m3.toExponential(3)],
    ["Max soil-ledger daily peak (m³)", d6c.max_soil_peak_m3.toExponential(3), hsbc.max_soil_peak_m3.toExponential(3)],
    ["Max hill groundwater recurrence error (m³)", d6c.max_hill_gw_m3.toExponential(2), hsbc.max_hill_gw_m3.toExponential(2)],
    ["Cumulative 24-yr channel solver residual (m³)", fmtSign(d6c.sum_solver_m3, 2), fmtSign(hsbc.sum_solver_m3, 2)],
    ["Hillslope CPU total (864 hills, 24 yr)", `${fmt(d6c.hill_cpu_s, 1)} s`, `${fmt(hsbc.hill_cpu_s, 1)} s (+${fmt(100 * (hsbc.hill_cpu_s / d6c.hill_cpu_s - 1), 1)}%)`],
    ["Watershed routing CPU (371 reaches, 9 threads)", `${fmt(d6c.route_cpu_s, 1)} s (${fmt(d6c.route_wall_s, 1)} s wall)`, `${fmt(hsbc.route_cpu_s, 1)} s (${fmt(hsbc.route_wall_s, 1)} s wall, ${fmtSign(100 * (hsbc.route_cpu_s / d6c.route_cpu_s - 1), 1)}%)`],
    ["End-to-end total CPU (hills + watershed)", `${fmt(d6c.hill_cpu_s + d6c.route_cpu_s, 1)} s`, `${fmt(hsbc.hill_cpu_s + hsbc.route_cpu_s, 1)} s (+${fmt(100 * ((hsbc.hill_cpu_s + hsbc.route_cpu_s) / (d6c.hill_cpu_s + d6c.route_cpu_s) - 1), 1)}%)`],
    ["Peak RSS (hillslope / watershed)", `${(d6c.hill_peak_kib / 1024).toFixed(0)} MiB / ${(d6c.route_peak_kib / 1024).toFixed(0)} MiB`, `${(hsbc.hill_peak_kib / 1024).toFixed(0)} MiB / ${(hsbc.route_peak_kib / 1024).toFixed(0)} MiB`],
  ];
  rows.forEach(([k, a, b]) => {
    clBody.innerHTML += `<tr><td>${k}</td><td>${a}</td><td><b>${b}</b></td></tr>`;
  });

  // Download buttons
  const dl = document.getElementById("downloads");
  Object.entries(DATA.csv_downloads).forEach(([name, content]) => {
    const btn = document.createElement("button");
    btn.textContent = `Download ${name}.csv`;
    btn.addEventListener("click", () => {
      const blob = new Blob([content], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `cedar-hsb-${name}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    });
    dl.appendChild(btn);
  });
}

// Init
initStormControls();
renderStormExplorer();
renderAutumnRegime();
renderAutumnTable();
renderPeaksScatter();
renderMonthlyCycle();
renderHillsScatter();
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
document.getElementById("hill-x").addEventListener("change", renderHillsScatter);
document.getElementById("hill-y").addEventListener("change", renderHillsScatter);
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="wepp-study" content="Cedar Creek HSB Pressure-Gradient Watershed & Autumn Flood Evaluation">
<title>Cedar Creek · HSB Semi-Implicit Prototype & Autumn Flood Analysis</title>
<style>
{theme_css}
{reports_css}
{custom_css}
</style>
</head>
<body>
<nav class="study-trail" aria-label="Breadcrumb">
  <a href="../package.md">HSB Pressure-Gradient Prototype</a>
  <a href="README.md">Cedar Study Notes</a>
  <a href="../hsb-pressure-gradient.html">Hillslope Prototype Report</a>
  <a href="../../README.md">Work Packages</a>
</nav>
<div class="study-context">
  <b>Cedar Creek (USGS 14139700)</b> · 864 equal-width (rectangular) hillslopes, 1,904 OFEs, 371 reaches, 19.258 km² · Anisotropy 10/1 · Mapped bedrock K ×0.25 · <code>bfcoeff = 0.12/d</code> · 24 yr (1980–2003, 7,942 scored days) · Both runs on <b>Apple M4</b> (10 cores, 9 workers) · <code>wepp-forest-rs</code> <code>feature/hsb-pressure-gradient-prototype</code> (off <code>198559ce</code>) · D7b Control A deck (<code>bf91df74…</code>)
</div>

<main>
  <section class="hero">
    <h1>Cedar Creek HSB Prototype: Watershed Routing &amp; Autumn Flood Analysis</h1>
    <p class="subtitle">
      Full 24-year coupled watershed evaluation of opt-in <code>subsurface_solver = "hsb_semi_implicit"</code> (1D semi-implicit Hillslope-Storage Boussinesq + vertical hydrostatic overburden) versus matched production <code>d6</code> across all 864 hillslopes and 371 channel reaches, with focused diagnosis of the 23 October–November autumn flood events.
    </p>
    <div class="verdict">
      <strong>Decision &amp; Core Finding:</strong> Retain <code>subsurface_solver = "d6"</code> as the production default and keep <code>hsb_semi_implicit</code> opt-in. The HSB solver passed <strong>864/864 hillslopes and 371-reach routing with exact mass conservation</strong> (max 5-ledger daily peak <code>4.71 × 10⁻¹⁰ m³</code>, +17.8% end-to-end CPU) and physically eliminated <strong>113.6 mm/yr (−10.7%)</strong> of forced saturation-excess surface return flow in favor of lateral (+62.8 mm/yr) and deep (+50.9 mm/yr) drainage. However, <strong>positive pressure-gradient drainage does not resolve Cedar's autumn flood deficit</strong>: every single one of the 23 October–November peaks declined slightly under HSB (aggregate ±1d peak bias <code>−48.3% → −51.4%</code>; 27 Oct 1994 <code>1.66 → 1.00 m³/s</code> vs <code>22.12 m³/s</code> observed; 25 Nov 1999 <code>12.88 → 11.74 m³/s</code> vs <code>42.76 m³/s</code> observed). Both solvers absorb 89–91% of the October 1994 storm into a <strong>778 mm drainable soil pore bucket</strong> inflated by Cedar's 67.5% median coarse rock content (<code>por</code> omitting <code>cpm</code>), identifying <strong>effective storage capacity</strong>—not missing lateral pressure gradients—as the primary bottleneck on autumn floods.
    </div>
  </section>

  <div class="kpi-grid">
    <div class="kpi amber">
      <div class="label">Daily Skill (7,942 d)</div>
      <div class="val">0.6506 <span style="font-size:13px;font-weight:500">(−0.0076)</span></div>
      <div class="sub">NSE 0.5658→0.5627 · KGE 0.7507→0.7385 · 95% CI [−0.0124, −0.0021]</div>
    </div>
    <div class="kpi amber">
      <div class="label">23 Oct–Nov Autumn Peaks</div>
      <div class="val">−51.4% <span style="font-size:13px;font-weight:500">(D6 −48.3%)</span></div>
      <div class="sub">23/23 autumn peaks lower · Missed (&lt;50%): 12 → 14 · 7d vol −44.5%→−46.2%</div>
    </div>
    <div class="kpi amber">
      <div class="label">27 Oct 1994 / 25 Nov 1999</div>
      <div class="val">1.00 / 11.74 m³/s</div>
      <div class="sub">Obs 22.12 / 42.76 · D6 1.66 / 12.88 · Soil absorbed 279 / 215 mm</div>
    </div>
    <div class="kpi teal">
      <div class="label">Surface → Subsurface Shift</div>
      <div class="val">−113.6 mm/yr</div>
      <div class="sub">Surface 1,059→946 · Lateral +62.8 · Deep +50.9 · ET unchanged (−0.05)</div>
    </div>
    <div class="kpi">
      <div class="label">Modeled Drainable Bucket</div>
      <div class="val">778.1 mm</div>
      <div class="sub">PorosityCap 1,015 vs FC 237 mm · 66.3% of 7,425 layers &gt;50% rock</div>
    </div>
    <div class="kpi teal">
      <div class="label">Watershed Closure &amp; Cost</div>
      <div class="val">4.71×10⁻¹⁰ m³</div>
      <div class="sub">864/864 hills closed · +25.6% hill CPU · −9.3% route CPU (+17.8% total)</div>
    </div>
  </div>

  <!-- CONFIGURATION & EXPERIMENTAL SETUP -->
  <section class="card" id="configuration">
    <h2>Experiment Configuration &amp; Hardware Provenance</h2>
    <p class="lead">
      Single-factor controlled experiment holding all forcing, geometry, soil, snow, and channel inputs fixed at D7b Control A and changing only <code>subsurface_solver</code> (<code>"d6"</code> vs <code>"hsb_semi_implicit"</code>) on the identical release binary and host.
    </p>
    <div class="table-scroll">
      <table>
        <thead><tr><th>Parameter / Component</th><th>Specification</th></tr></thead>
        <tbody>
          <tr><td><b>Input deck &amp; digest</b></td><td>D7b Cedar Control A (<code>map/runs</code> rsynced from <code>forest:/workdir/scratch/forest-d7b-83519a07/map/runs</code>; SHA-256 <code>bf91df743cbaf4584337ebdd82bd842e27b040ab2c5308b2250a64815c35b24e</code>)</td></tr>
          <tr><td><b>Watershed &amp; record</b></td><td>864 hillslopes, 1,904 OFEs, 371 reaches, 19.258 km² modeled hillslope area (USGS 14139700 gauge 20.54 km²); 24 years (1980–2003, 8,766 days); 1980–1981 spin-up excluded; 7,942 scored gauge days (1982-01-01 to 2003-09-29, 304 estimated); complete calendar years 1982–2002 for budgets &amp; monthly cycles</td></tr>
          <tr><td><b>Hillslope geometry</b></td><td><b>Equal-width (rectangular) hillslopes</b> (<code>97.5</code> <code>.slp</code> format, single scalar width per hillslope; <b>not</b> <code>stage4b</code> WBT variable-width <code>G2</code> terrain)</td></tr>
          <tr><td><b>Anisotropy &amp; bedrock K</b></td><td>Layer anisotropy <b>10.0</b> (4,330 upper/applicable layers) / <b>1.0</b> (3,095 isotropic/deeper layers) across 7,425 soil layers; mapped bedrock <code>kslast</code> × <b>0.25</b>; groundwater recession <code>bfcoeff = 0.12 / day</code> (<code>gwcoeff.txt</code>)</td></tr>
          <tr><td><b>Hydrology, snow &amp; ET</b></td><td><code>distributed_hydrology = true</code>, <code>water_balance = "hourly"</code>, <code>precipitation_phase = "harder_pomeroy_hourly"</code> (offset 0.0 °C, <code>rst = -2.0</code>), <code>snowpack_model = "single_layer_hourly"</code> (<code>newsnw = 100</code>, albedo 0.5), frost enabled (<code>frost.txt</code>), <code>Kcb = 0.80</code> (<code>pmetpara.txt</code>), gridMET precipitation ×1.00</td></tr>
          <tr><td><b>Treatment contrast</b></td><td>Matched control: default <code>subsurface_solver = "d6"</code>; Candidate: <code>subsurface_solver = "hsb_semi_implicit"</code> added to <code>p1.run.toml</code>–<code>p864.run.toml</code>; identical <code>pw0.run.toml</code> channel routing</td></tr>
          <tr><td><b>Binary &amp; host</b></td><td><code>wepp-forest-rs</code> release build from branch <code>feature/hsb-pressure-gradient-prototype</code> (off <code>198559ce</code>); both <b>Matched D6 Control</b> and <b>Candidate HSB</b> run locally on <b>Apple M4</b> (10 cores, 9 workers; <code>--threads 1</code> per hillslope, <code>--threads 9 --pass-memory-mib 4096</code> for watershed routing). Archived D7b context rows (<code>d7b_map</code>, <code>d7b_half</code>, <code>d7b_both</code>) are from Linux <code>forest</code> (<code>ae3db413</code>) and are excluded from the Apple M4 timing ratio.</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 1: AUTUMN FLOOD EXPLORER -->
  <section class="card" id="storm-explorer">
    <h2>1. Interactive Autumn Flood Explorer (All 23 October–November Events)</h2>
    <p class="lead">
      Inspect 15-day daily hydrographs, rain/melt forcing, profile soil storage, toe top-100 mm water (<code>TSW</code>), and surface/lateral flux partitioning for any of Cedar's 23 fixed October–November gauge flood windows. Click any pill, dropdown entry, or table row below to switch events.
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
        <input type="checkbox" id="toggle-d7b"> Show D7b calibration refs (C ×0.125, G ×0.125/A=25)
      </label>
    </div>
    <div class="legend">
      <span class="swatch"><i style="background:#172f39"></i>USGS 14139700 Observed</span>
      <span class="swatch"><i class="dashed"></i>Matched D6 control</span>
      <span class="swatch"><i style="background:#00745d"></i>HSB semi-implicit</span>
      <span class="swatch"><i style="background:#6ca6c1;height:10px;opacity:.5"></i>Liquid rain+melt (mm/d)</span>
      <span class="swatch"><i class="dotted"></i>D7b C / G (optional)</span>
    </div>
    <div class="svg-wrap" id="storm-chart"></div>
    <div class="storm-summary" id="storm-cards"></div>
  </section>

  <!-- SECTION 2: AUTUMN REGIME TRANSITION & 23-EVENT TABLE -->
  <section class="card">
    <h2>2. Why All 23 Autumn Peaks Decline: Two Antecedent Regimes</h2>
    <p class="lead">
      Plotting each autumn storm's 7-day surface and lateral shift (<code>HSB − D6</code>) against opening D6 soil storage (left) separates two distinct physical regimes. Clicking any dot or table row jumps to that storm above.
    </p>
    <div class="grid-2">
      <div>
        <div class="legend">
          <span class="swatch"><i style="background:#ab4606;width:10px;height:10px;border-radius:50%"></i>ΔSurface runoff (mm)</span>
          <span class="swatch"><i style="background:#00745d;width:10px;height:10px;border-radius:50%"></i>ΔLateral subsurface flow (mm)</span>
        </div>
        <div class="svg-wrap" id="regime-chart"></div>
      </div>
      <div style="display:flex;flex-direction:column;justify-content:center;gap:10px">
        <div class="callout warn" style="margin-top:0">
          <b>Dry early autumn (opening soil &lt; 670 mm · 9 events):</b> HSB's vertical overburden drains an extra <code>+50.9 mm/yr</code> through permeable mapped bedrock over summer, entering October storms <strong>10–14 mm drier</strong> (<code>347 → 335 mm</code> before 27 Oct 1994). Both surface return (<code>−0.7</code> to <code>−2.8 mm</code>) and lateral flow (<code>−0.1</code> to <code>−1.6 mm</code>) fall as the drier soil absorbs an extra 1–4 mm of storm liquid.
        </div>
        <div class="callout" style="margin-top:0">
          <b>Wet late autumn (opening soil &gt; 695 mm · 14 events):</b> Once the profile approaches saturation (e.g., 25 Nov 1999 at <code>708 mm</code>, 11 Nov 1995 at <code>854 mm</code>, 28 Nov 1995 at <code>972 mm</code>), HSB's toe seepage face (<code>h = 0</code>) routes storm water laterally (<code>+0.3</code> to <code>+9.2 mm</code>) instead of forcing rapid overland return flow (<code>−3.0</code> to <code>−12.6 mm</code>). Total 7-day volume nearly converges on already-saturated storms (<code>388.1 → 387.0 mm</code> on 28 Nov 1995), while peak sharpness softens slightly.
        </div>
      </div>
    </div>
    <div class="table-scroll" style="margin-top:14px">
      <table id="autumn-table">
        <thead>
          <tr>
            <th>Peak Date</th><th>Obs (m³/s)</th><th>D6 ±1d</th><th>HSB ±1d</th><th>ΔPeak</th>
            <th>Obs 7d (mm)</th><th>D6 7d</th><th>HSB 7d</th><th>Liquid (mm)</th>
            <th>Open Soil</th><th>ΔOpen</th><th>ΔSurf</th><th>ΔLat</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 3: 100 FIXED PEAKS & OVERALL DAILY FIT -->
  <section class="card">
    <h2>3. Full Record Daily Skill (7,942 Days) &amp; 100 Fixed Gauge Peaks</h2>
    <p class="lead">
      Matched <code>d6</code> on <code>198559ce</code> reproduces archived D7b Control A (<code>ae3db413</code>) within <code>0.0001</code> NSE and <code>0.00003</code> KGE. Across the 7,942-day gauge record (1982–2003-09-29), HSB preserves total volume bias (<code>+2.05%</code> vs <code>+2.03%</code>) but reduces peak variability (<code>α: 0.9145 → 0.8940</code>), lowering KGE by <code>−0.0122</code> and NSE by <code>−0.0031</code> (95% bootstrap CI on NSE: <code>−0.0082</code> to <code>+0.0019</code>).
    </p>
    <div class="table-scroll">
      <table id="fit-table">
        <thead>
          <tr><th>Model (1982–2003 daily, all 7,942 d)</th><th>NSE</th><th>KGE</th><th>Joint</th><th>r</th><th>α (std ratio)</th><th>Vol bias</th><th>RMSE (m³/s)</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
    <div class="grid-2" style="margin-top:16px">
      <div>
        <div class="controls" style="margin-bottom:6px">
          <span style="font-size:12.5px;color:var(--muted)"><b>100-Peak Scatter:</b></span>
          <button class="pill active" data-peak-model="hsb">HSB</button>
          <button class="pill" data-peak-model="d6">D6 control</button>
          <button class="pill" data-peak-model="d7b_half">D7b C (×0.125)</button>
        </div>
        <div class="legend">
          <span class="swatch"><i style="background:#ab4606;width:9px;height:9px;border-radius:50%"></i>Oct–Nov (23)</span>
          <span class="swatch"><i style="background:#00745d;width:9px;height:9px;border-radius:50%"></i>Dec–Mar (69)</span>
          <span class="swatch"><i style="background:#3e54a9;width:9px;height:9px;border-radius:50%"></i>Apr–Jul (8)</span>
        </div>
        <div class="svg-wrap" id="peaks-chart"></div>
      </div>
      <div>
        <h3 style="margin:0 0 6px;font-size:14.5px">Seasonal Flood Bias Breakdown (100 Fixed Gauge Centers)</h3>
        <div class="table-scroll">
          <table id="floods-table">
            <thead>
              <tr><th>Group</th><th>n</th><th>D6 ±1d</th><th>HSB ±1d</th><th>D6 7d</th><th>HSB 7d</th><th>D6 Tail</th><th>HSB Tail</th><th>Missed</th></tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
        <p style="font-size:12.5px;color:var(--muted);margin-top:8px">
          3-day recession bias (<code>Tail</code>) improves marginally (+0.3 pp across all 100 floods, +1.1 pp in spring) because redirected lateral and deep drainage sustains post-peak baseflow, while ±1d peak magnitude softens by −2.9 to −3.5 pp across seasons. Excluding 304 estimated gauge days preserves the exact ranking (D6 Joint <code>0.6538</code> vs HSB <code>0.6458</code>).
        </p>
      </div>
    </div>
  </section>

  <!-- SECTION 4: MONTHLY CYCLE & SEASONAL WATER BUDGET -->
  <section class="card">
    <h2>4. Monthly Cycle, Upper-Horizon Toe Drawdown &amp; Seasonal Budget (1982–2002)</h2>
    <p class="lead">
      Switch between monthly discharge, full-profile soil water, toe top-100 mm <code>TSW</code>, and monthly flux shifts. Notice the physical signature HSB was built for: during wet winter/spring months (Jan–Apr), HSB draws down toe top-100 mm water by <strong>−2.1 to −2.3 mm</strong> while converting 113.6 mm/yr of forced surface return into subsurface flow—with zero change in annual ET (<code>688.66 → 688.61 mm/yr</code>).
    </p>
    <div class="controls">
      <div class="pill-group">
        <button class="pill active" data-cycle="q">Monthly Discharge (m³/s)</button>
        <button class="pill" data-cycle="soil">Profile Soil Water (mm)</button>
        <button class="pill" data-cycle="toe_tsw">Toe Top-100mm TSW (mm)</button>
        <button class="pill" data-cycle="flux">Monthly Flux Shift (HSB − D6)</button>
      </div>
    </div>
    <div class="svg-wrap" id="cycle-chart"></div>
    <div class="table-scroll" style="margin-top:12px">
      <table id="budget-table">
        <thead>
          <tr><th>Season (1982–2002)</th><th>Obs Q (mm)</th><th>Sim Q (D6→HSB)</th><th>ET</th><th>Surface (mm/yr)</th><th>Lateral (mm/yr)</th><th>Deep Perc</th><th>Soil (mm)</th><th>Toe TSW</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
    <p style="font-size:12.5px;color:var(--muted);margin-top:8px">
      <b>Low-flow check (284 dry Aug–Sep weeks):</b> Observed median end-of-week discharge is <code>0.272 m³/s</code> (88.6% retained). D6 gives <code>0.499 m³/s</code> (93.2%) and HSB gives <code>0.506 m³/s</code> (92.9%)—a slight +0.007 m³/s increase driven by the +50.9 mm/yr extra groundwater recharge.
    </p>
  </section>

  <!-- SECTION 5: 864-HILLSLOPE SPATIAL DIAGNOSIS & STORAGE BOTTLENECK -->
  <section class="card">
    <h2>5. Spatial Attribution Across All 864 Hillslopes &amp; The 778 mm Storage Bottleneck</h2>
    <p class="lead">
      Disaggregating all 864 hillslopes cleanly separates HSB's two mechanisms: <strong>gentle low-Péclet slopes (0–15%)</strong> drive the largest surface-to-lateral transfer (<code>−284.7 mm/yr</code> surface → <code>+205.7 mm/yr</code> lateral), while <strong>high-permeability bedrock hills (K = 0.10–0.25 mm/h)</strong> drive overburden deep percolation (<code>+92.4 mm/yr</code>) and September drying (<code>−38.0 mm</code>). On near-impermeable bedrock (<code>K ≤ 0.01 mm/h</code>, 92 hills), HSB converts surface to lateral flow 1:1 without drying the profile (<code>ΔSep = +2.9 mm</code>, <code>ΔNov99 = +1.5 mm</code>).
    </p>
    <div class="grid-2">
      <div>
        <div class="controls">
          <label for="hill-x"><b>X:</b></label>
          <select id="hill-x">
            <option value="slope">Mean Slope (%)</option>
            <option value="k_bed">Bedrock K (mm/h)</option>
            <option value="ofes">OFE Count</option>
            <option value="area_ha">Area (ha)</option>
          </select>
          <label for="hill-y"><b>Y:</b></label>
          <select id="hill-y">
            <option value="d_surf">ΔSurface (mm/yr)</option>
            <option value="d_lat">ΔLateral (mm/yr)</option>
            <option value="d_deep">ΔDeep Perc (mm/yr)</option>
            <option value="d_sept">ΔSep Soil (mm)</option>
            <option value="d_del94">ΔOct 1994 Deliv (mm)</option>
            <option value="d_del99">ΔNov 1999 Deliv (mm)</option>
          </select>
        </div>
        <div class="legend">
          <span class="swatch"><i style="background:#172f39;width:9px;height:9px;border-radius:50%"></i>K ≤ 0.01</span>
          <span class="swatch"><i style="background:#3e54a9;width:9px;height:9px;border-radius:50%"></i>0.01–0.05</span>
          <span class="swatch"><i style="background:#00745d;width:9px;height:9px;border-radius:50%"></i>0.05–0.10</span>
          <span class="swatch"><i style="background:#ab4606;width:9px;height:9px;border-radius:50%"></i>0.10–0.25 mm/h</span>
        </div>
        <div class="svg-wrap" id="hills-chart"></div>
      </div>
      <div>
        <h3 style="margin:0 0 4px;font-size:13.5px">Area-Weighted Response by Slope Class</h3>
        <table id="slope-bins-table">
          <thead><tr><th>Slope</th><th>Hills</th><th>km²</th><th>ΔSurf</th><th>ΔLat</th><th>ΔDeep</th><th>ΔSep</th><th>ΔOct94</th><th>ΔNov99</th></tr></thead>
          <tbody></tbody>
        </table>
        <h3 style="margin:12px 0 4px;font-size:13.5px">Area-Weighted Response by Mapped Bedrock K</h3>
        <table id="k-bins-table">
          <thead><tr><th>Bedrock K</th><th>Hills</th><th>km²</th><th>ΔSurf</th><th>ΔLat</th><th>ΔDeep</th><th>ΔSep</th><th>ΔOct94</th><th>ΔNov99</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
    <div class="callout warn">
      <strong>Why Both D6 and HSB Miss October 1994 by an Order of Magnitude:</strong> Across Cedar's 1,904 OFEs (7,425 soil layers), the area-weighted <code>ProfileDepth</code> is <strong>1,588.6 mm</strong>, <code>FCStore</code> is <strong>236.6 mm</strong> (14.9%), and <code>WPStore</code> is <strong>93.5 mm</strong> (5.9%), yet <code>ProfilePorosityCap</code> is <strong>1,014.7 mm</strong> (63.9%)—creating <strong>778.1 mm of drainable pore space above field capacity</strong>. Two-thirds (66.3%) of Cedar's soil layers contain &gt;50% coarse rock fragments (mean 56.9%, median 67.5%, p90 71.1%; e.g. Zygore gravelly loam reaches 67–71% rock below 330 mm), which <code>soil.rs</code> applies to <code>fc</code> and <code>wp</code> via <code>cpm</code> while omitting it on <code>por</code>. Entering 27 October 1994 at 347 mm (D6) or 335 mm (HSB), the profile holds <strong>668–680 mm of empty pore space</strong>—swallowing 274–279 mm of the 308 mm storm regardless of lateral drainage physics. Testing HSB <em>paired with</em> rock-corrected drainable porosity (and/or without overburden amplification on bedrock) is the logical next mechanistic experiment.
    </div>
  </section>

  <!-- SECTION 6: CLOSURE, COMPUTE COST & DOWNLOADS -->
  <section class="card">
    <h2>6. Five-Ledger Mass Conservation, Runtime &amp; Downloadable Evidence</h2>
    <p class="lead">
      Both complete 24-year runs (864 hillslopes × 8,766 days = 7.57 million hill-days + 371-reach channel routing) closed every daily <code>audit::Ledger</code> bound (<code>surface</code>, <code>soil</code>, <code>link</code>, <code>lateral</code>, <code>hill</code>), groundwater recurrence, and watershed channel balance back-to-back on the same <b>Apple M4</b> (10 cores, 9 parallel workers). For historical reference, the archived Linux <code>forest</code> D7b Control A run (<code>ae3db413</code>, prior to stage 4c hillslope optimizations) required <b>32,849.3 s</b> hillslope CPU + <b>1,699.9 s</b> routing CPU (<b>34,549.2 s</b> total CPU — 10.4× more hillslope CPU than Apple M4 D6 on <code>198559ce</code>).
    </p>
    <table id="closure-table">
      <thead><tr><th>Diagnostic (Apple M4 · 9 workers)</th><th>Matched D6 Control (Apple M4)</th><th>Candidate HSB Semi-Implicit (Apple M4)</th></tr></thead>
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
