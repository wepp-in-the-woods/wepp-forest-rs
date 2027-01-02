"""Build standalone offline interactive HTML report for Blackwood Creek G2 2x2 factorial (D6/HSB x unscaled/rock-cpm)."""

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


def build_bins(hills: pd.DataFrame) -> dict[str, dict[str, list[dict]]]:
    def compute(a_suf: str, b_suf: str) -> dict[str, list[dict]]:
        h = hills.copy()
        h["d_surf"] = h[f"surface_yr_{a_suf}"] - h[f"surface_yr_{b_suf}"]
        h["d_lat"] = h[f"lateral_yr_{a_suf}"] - h[f"lateral_yr_{b_suf}"]
        h["d_bot"] = h[f"bottom_yr_{a_suf}"] - h[f"bottom_yr_{b_suf}"]
        h["d_et"] = h[f"et_yr_{a_suf}"] - h[f"et_yr_{b_suf}"]
        h["d_tsw"] = h[f"mean_toe_tsw_{a_suf}"] - h[f"mean_toe_tsw_{b_suf}"]
        h["d_sed"] = h[f"sed_t_46yr_{a_suf}"] - h[f"sed_t_46yr_{b_suf}"]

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
                        "d_bot": round(float(np.average(g["d_bot"], weights=w)), 1),
                        "d_et": round(float(np.average(g["d_et"], weights=w)), 1),
                        "d_tsw": round(float(np.average(g["d_tsw"], weights=w)), 2),
                        "d_sed_t": round(float(g["d_sed"].sum()), 1),
                    }
                )
            return rows

        h["k_bin"] = pd.cut(h["k_bed_mean"], [-1, 0.05, 0.5, 1.5, 10.0])
        h["w_bin"] = pd.cut(h["width_ratio"], [0.0, 0.4, 0.7, 0.999, 1.01])
        return {
            "bedrock": summarize(
                "k_bin",
                ["≤ 0.05 mm/h", "0.05–0.50 mm/h", "0.50–1.50 mm/h", "> 1.50 mm/h"],
            ),
            "convergence": summarize(
                "w_bin",
                [
                    "Strong (W_toe/max ≤ 0.4)",
                    "Moderate (0.4–0.7)",
                    "Mild (0.7–1.0)",
                    "Uniform / Widening (1.0)",
                ],
            ),
        }

    return {
        "hsb_cpm_vs_d6_cpm": compute("hsb_cpm", "d6_cpm"),
        "hsb_vs_d6": compute("hsb", "d6"),
        "d6_cpm_vs_d6": compute("d6_cpm", "d6"),
        "hsb_cpm_vs_d6": compute("hsb_cpm", "d6"),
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
            "length_m": hills_df["length_m"].round(0),
            "w_ratio": hills_df["width_ratio"].round(3),
            "slope": (hills_df["mean_slope"] * 100.0).round(1),
            "k_bed": hills_df["k_bed_mean"].round(4),
            "rock_pct": (hills_df["rock_area_mean"] * 100.0).round(1),
            "rock_mass": hills_df["rock_mass_mean"].round(1),
            "cap_base": hills_df["cap_mm"].round(1),
            "cap_cpm": hills_df["cap_mm_d6_cpm"].round(1),
            # Contrasts
            "hc_dc_surf": (hills_df["surface_yr_hsb_cpm"] - hills_df["surface_yr_d6_cpm"]).round(1),
            "hc_dc_lat": (hills_df["lateral_yr_hsb_cpm"] - hills_df["lateral_yr_d6_cpm"]).round(1),
            "hc_dc_bot": (hills_df["bottom_yr_hsb_cpm"] - hills_df["bottom_yr_d6_cpm"]).round(1),
            "hc_dc_et": (hills_df["et_yr_hsb_cpm"] - hills_df["et_yr_d6_cpm"]).round(1),
            "hc_dc_sed": (hills_df["sed_t_46yr_hsb_cpm"] - hills_df["sed_t_46yr_d6_cpm"]).round(1),
            "h_d_surf": (hills_df["surface_yr_hsb"] - hills_df["surface_yr_d6"]).round(1),
            "h_d_lat": (hills_df["lateral_yr_hsb"] - hills_df["lateral_yr_d6"]).round(1),
            "h_d_bot": (hills_df["bottom_yr_hsb"] - hills_df["bottom_yr_d6"]).round(1),
            "h_d_et": (hills_df["et_yr_hsb"] - hills_df["et_yr_d6"]).round(1),
            "h_d_sed": (hills_df["sed_t_46yr_hsb"] - hills_df["sed_t_46yr_d6"]).round(1),
            "dc_d_surf": (hills_df["surface_yr_d6_cpm"] - hills_df["surface_yr_d6"]).round(1),
            "dc_d_lat": (hills_df["lateral_yr_d6_cpm"] - hills_df["lateral_yr_d6"]).round(1),
            "dc_d_bot": (hills_df["bottom_yr_d6_cpm"] - hills_df["bottom_yr_d6"]).round(1),
            "dc_d_et": (hills_df["et_yr_d6_cpm"] - hills_df["et_yr_d6"]).round(1),
            "dc_d_sed": (hills_df["sed_t_46yr_d6_cpm"] - hills_df["sed_t_46yr_d6"]).round(1),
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
        "subdaily": df_records(HERE / "subdaily.csv"),
        "storms_30m": df_records(HERE / "storms_30m.csv"),
        "windows": df_records(HERE / "storm_windows.csv"),
        "sediment": df_records(HERE / "sediment.csv"),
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
                "storms_30m",
                "sediment",
                "closure",
                "hills",
            )
        },
    }

    payload_json = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
        "</", "<\\/"
    )

    custom_css = """
main { max-width: 1240px; margin: 0 auto; padding: 18px 24px 48px; }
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
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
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
.kpi .val { font-size: 20px; font-weight: 700; margin: 4px 0 3px; color: var(--ink); }
.kpi .sub { font-size: 12px; color: var(--muted); }
.kpi.teal .val { color: var(--rust); }
.kpi.amber .val { color: var(--amber); }
.kpi.indigo .val { color: #3e54a9; }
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
.swatch i.dashed-d6 { background: none !important; border-top: 2.5px dashed #ab4606; height: 0; }
.swatch i.dashed-hsb { background: none !important; border-top: 2.2px dashed #7c8d94; height: 0; }
.swatch i.dotted-rect { background: none !important; border-top: 2px dotted #9a6b9e; height: 0; }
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
  max-width: 310px;
}
.storm-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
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
@media (max-width: 880px) { .grid-2 { grid-template-columns: 1fr; } }
table { width: 100%; border-collapse: collapse; font-size: 12.6px; margin-top: 8px; }
th, td { padding: 6px 8px; border-bottom: 1px solid #e3ecee; text-align: right; white-space: nowrap; }
th:first-child, td:first-child { text-align: left; }
thead th { background: #f4f8f8; font-weight: 650; color: var(--ink); border-bottom: 2px solid var(--rule); }
tbody tr:hover { background: #f2f9f7; }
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
  g2_d6: "#ab4606",
  g2_hsb: "#7c8d94",
  g2_d6_cpm: "#3e54a9",
  g2_hsb_cpm: "#00745d",
  rect: "#9a6b9e",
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
// 1. 30-MINUTE SUBDAILY STORM EXPLORER (5 ICONIC 48-H STORMS, ALL 4 ARMS)
// =========================================================================
const subEvents = [...new Set(DATA.subdaily.map(r => r.event))];
let selSub = "1997-01-01";
let showRectSub = false;

function renderSubdaily() {
  document.querySelectorAll("#subdaily-pills .pill").forEach(b => b.classList.toggle("active", b.dataset.ev === selSub));
  const rows = DATA.subdaily.filter(r => r.event === selSub);
  const wrap = document.getElementById("subdaily-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 940, H = 315, ml = 58, mr = 22, mt = 18, mb = 38;
  const pW = W - ml - mr, pH = H - mt - mb;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });

  const maxQ = Math.max(...rows.map(r => Math.max(r.observed, r.g2_d6, r.g2_hsb, r.g2_d6_cpm, r.g2_hsb_cpm, showRectSub ? r.r13_rect_c : 0))) * 1.08;
  const xP = i => ml + (i / (rows.length - 1)) * pW;
  const yP = v => mt + pH - (v / maxQ) * pH;

  for (let k = 0; k <= 4; k++) {
    const v = (maxQ * k) / 4;
    const y = yP(v);
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: y, y2: y, stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: y + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, 0)));
  }
  svg.appendChild(svgEl("text", { x: 14, y: mt + pH / 2, transform: `rotate(-90 14 ${mt + pH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11.5, "font-weight": 600 }, "30-min Discharge (m³/s)"));

  const draw = (key, col, w, dash = null) => {
    const d = rows.map((r, i) => `${i === 0 ? "M" : "L"}${xP(i).toFixed(1)},${yP(r[key]).toFixed(1)}`).join(" ");
    const attrs = { d, fill: "none", stroke: col, "stroke-width": w, "stroke-linejoin": "round" };
    if (dash) attrs["stroke-dasharray"] = dash;
    svg.appendChild(svgEl("path", attrs));
  };
  if (showRectSub) draw("r13_rect_c", COL.rect, 1.6, "2,3");
  draw("g2_hsb", COL.g2_hsb, 2.0, "4,3");
  draw("g2_d6", COL.g2_d6, 2.3, "6,3");
  draw("g2_d6_cpm", COL.g2_d6_cpm, 2.3);
  draw("g2_hsb_cpm", COL.g2_hsb_cpm, 2.6);
  draw("observed", COL.obs, 2.8);

  rows.forEach((r, i) => {
    if (i % 12 === 0 || i === rows.length - 1) {
      svg.appendChild(svgEl("text", { x: xP(i), y: mt + pH + 18, "text-anchor": "middle", fill: COL.muted, "font-size": 10.5 }, r.start.slice(5, 16)));
    }
  });

  const hoverLine = svgEl("line", { x1: 0, x2: 0, y1: mt, y2: mt + pH, stroke: COL.obs, opacity: 0 });
  svg.appendChild(hoverLine);
  const bw = pW / rows.length;
  rows.forEach((r, i) => {
    const hit = svgEl("rect", { x: xP(i) - bw / 2, y: mt, width: bw, height: pH, fill: "transparent" });
    hit.addEventListener("mousemove", e => {
      hoverLine.setAttribute("x1", xP(i));
      hoverLine.setAttribute("x2", xP(i));
      hoverLine.setAttribute("opacity", 0.45);
      tip.style.display = "block";
      tip.innerHTML =
        `<b>${r.start.slice(0, 16)}</b><br>` +
        `USGS Obs: <b>${fmt(r.observed, 2)} m³/s</b><br>` +
        `G2 D6: <b>${fmt(r.g2_d6, 2)}</b> · G2 HSB: <b>${fmt(r.g2_hsb, 2)}</b><br>` +
        `G2 D6+cpm: <b>${fmt(r.g2_d6_cpm, 2)}</b> · G2 HSB+cpm: <b>${fmt(r.g2_hsb_cpm, 2)} m³/s</b>`;
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 270, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    hit.addEventListener("mouseleave", () => { hoverLine.setAttribute("opacity", 0); tip.style.display = "none"; });
    svg.appendChild(hit);
  });
  wrap.appendChild(svg);

  const mRow = m => DATA.storms_30m.find(x => x.event === selSub && x.model === m);
  const d6 = mRow("g2_d6"), hsb = mRow("g2_hsb"), dc = mRow("g2_d6_cpm"), hc = mRow("g2_hsb_cpm");
  document.getElementById("subdaily-cards").innerHTML = `
    <div class="mini"><div class="k">USGS Observed</div><div class="v">${fmt(d6.obs_peak, 1)} m³/s</div><div class="d">48-h vol: ${fmt(d6.obs_Mm3, 2)} Mm³</div></div>
    <div class="mini"><div class="k">G2 D6 (402 mm)</div><div class="v" style="color:${COL.g2_d6}">${fmt(d6.sim_peak, 1)} m³/s</div><div class="d">48h ${fmt(d6.sim_Mm3, 2)} Mm³ · RMSE ${fmt(d6.rmse, 1)}</div></div>
    <div class="mini"><div class="k">G2 HSB (402 mm)</div><div class="v" style="color:${COL.g2_hsb}">${fmt(hsb.sim_peak, 1)} m³/s</div><div class="d">48h ${fmt(hsb.sim_Mm3, 2)} Mm³ · RMSE <b>${fmt(hsb.rmse, 1)}</b></div></div>
    <div class="mini"><div class="k">G2 D6 + cpm (234 mm)</div><div class="v" style="color:${COL.g2_d6_cpm}">${fmt(dc.sim_peak, 1)} m³/s</div><div class="d">48h ${fmt(dc.sim_Mm3, 2)} Mm³ · RMSE ${fmt(dc.rmse, 1)}</div></div>
    <div class="mini"><div class="k">G2 HSB + cpm (234 mm)</div><div class="v" style="color:${COL.g2_hsb_cpm}">${fmt(hc.sim_peak, 1)} m³/s</div><div class="d">48h ${fmt(hc.sim_Mm3, 2)} Mm³ · RMSE ${fmt(hc.rmse, 1)}</div></div>
  `;
}

// =========================================================================
// 2. DAILY FLOOD WINDOW EXPLORER (ALL 4 ARMS)
// =========================================================================
const dailyEvents = [...new Set(DATA.windows.map(r => r.event))];
let selWin = "1997-01-01";
let winLower = "gw"; // gw | surf | soil | tsw

function renderDailyWindow() {
  const rows = DATA.windows.filter(r => r.event === selWin).sort((a, b) => a.offset - b.offset);
  const wrap = document.getElementById("window-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 940, H = 420, ml = 60, mr = 54, mt = 22, midGap = 36, mb = 36;
  const topH = 192, botH = 132;
  const topY0 = mt, topY1 = mt + topH;
  const botY0 = topY1 + midGap, botY1 = botY0 + botH;
  const pW = W - ml - mr;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
  const xP = i => ml + (i / (rows.length - 1)) * pW;

  const maxQ = Math.max(5, ...rows.map(r => Math.max(r.obs, r.g2_d6, r.g2_hsb, r.g2_d6_cpm, r.g2_hsb_cpm))) * 1.1;
  const maxL = Math.max(10, ...rows.map(r => r.liquid)) * 1.25;
  const yQ = v => topY1 - (v / maxQ) * topH;
  const yL = v => topY0 + (v / maxL) * (topH * 0.4);

  for (let k = 0; k <= 4; k++) {
    const v = (maxQ * k) / 4;
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yQ(v), y2: yQ(v), stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: yQ(v) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, 1)));
  }
  svg.appendChild(svgEl("text", { x: 14, y: topY0 + topH / 2, transform: `rotate(-90 14 ${topY0 + topH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11.5, "font-weight": 600 }, "Daily Q (m³/s)"));
  svg.appendChild(svgEl("text", { x: W - 12, y: topY0 + 42, transform: `rotate(90 ${W - 12} ${topY0 + 42})`, "text-anchor": "middle", fill: "#3d7a98", "font-size": 10.5 }, "Liquid (mm/d)"));

  const barW = Math.max(12, pW / rows.length * 0.55);
  rows.forEach((r, i) => {
    const h = yL(r.liquid) - topY0;
    if (h > 0.5) svg.appendChild(svgEl("rect", { x: xP(i) - barW / 2, y: topY0, width: barW, height: h, fill: COL.rain, opacity: 0.35, rx: 1.5 }));
  });

  const drawPath = (pts, col, w, dash = null) => {
    const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
    const attrs = { d, fill: "none", stroke: col, "stroke-width": w, "stroke-linejoin": "round" };
    if (dash) attrs["stroke-dasharray"] = dash;
    svg.appendChild(svgEl("path", attrs));
  };
  drawPath(rows.map((r, i) => [xP(i), yQ(r.g2_hsb)]), COL.g2_hsb, 1.9, "4,3");
  drawPath(rows.map((r, i) => [xP(i), yQ(r.g2_d6)]), COL.g2_d6, 2.3, "6,3");
  drawPath(rows.map((r, i) => [xP(i), yQ(r.g2_d6_cpm)]), COL.g2_d6_cpm, 2.2);
  drawPath(rows.map((r, i) => [xP(i), yQ(r.g2_hsb_cpm)]), COL.g2_hsb_cpm, 2.5);
  drawPath(rows.map((r, i) => [xP(i), yQ(r.obs)]), COL.obs, 2.7);

  const armSpecs = [
    { k: "g2_d6", col: COL.g2_d6, w: 2.2, dash: "6,3" },
    { k: "g2_hsb", col: COL.g2_hsb, w: 1.9, dash: "4,3" },
    { k: "g2_d6_cpm", col: COL.g2_d6_cpm, w: 2.2, dash: null },
    { k: "g2_hsb_cpm", col: COL.g2_hsb_cpm, w: 2.5, dash: null },
  ];
  const suf = winLower === "gw" ? "_spill" : winLower === "surf" ? "_surf" : winLower === "soil" ? "_soil" : "_toe_tsw";
  const yLbl = winLower === "gw" ? "GW8 Spill (mm/d)" : winLower === "surf" ? "Surface Return (mm/d)" : winLower === "soil" ? "Profile Soil (mm)" : "Toe TSW (mm)";
  const vals = rows.flatMap(r => armSpecs.map(a => r[a.k + suf]));
  let lo = winLower === "soil" || winLower === "tsw" ? Math.max(0, Math.min(...vals) - (winLower === "soil" ? 12 : 1.5)) : 0;
  let hi = Math.max(winLower === "tsw" ? 20 : 8, Math.max(...vals) * 1.12);
  const yB = v => botY1 - ((v - lo) / (hi - lo)) * botH;

  for (let k = 0; k <= 3; k++) {
    const v = lo + ((hi - lo) * k) / 3;
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yB(v), y2: yB(v), stroke: COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: yB(v) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, hi > 40 ? 0 : 1)));
  }
  svg.appendChild(svgEl("text", { x: 14, y: botY0 + botH / 2, transform: `rotate(-90 14 ${botY0 + botH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, yLbl));
  armSpecs.forEach(a => drawPath(rows.map((r, i) => [xP(i), yB(r[a.k + suf])]), a.col, a.w, a.dash));

  rows.forEach((r, i) => {
    if (i % 2 === 0 || r.offset === 0) {
      svg.appendChild(svgEl("text", { x: xP(i), y: botY1 + 18, "text-anchor": "middle", fill: r.offset === 0 ? COL.obs : COL.muted, "font-size": 10.5, "font-weight": r.offset === 0 ? 700 : 400 }, r.date.slice(5)));
    }
  });

  const hoverLine = svgEl("line", { x1: 0, x2: 0, y1: topY0, y2: botY1, stroke: COL.obs, opacity: 0 });
  svg.appendChild(hoverLine);
  const bw = pW / rows.length;
  rows.forEach((r, i) => {
    const hit = svgEl("rect", { x: xP(i) - bw / 2, y: topY0, width: bw, height: botY1 - topY0, fill: "transparent" });
    hit.addEventListener("mousemove", e => {
      hoverLine.setAttribute("x1", xP(i));
      hoverLine.setAttribute("x2", xP(i));
      hoverLine.setAttribute("opacity", 0.45);
      tip.style.display = "block";
      tip.innerHTML =
        `<b>${r.date}</b> (t${r.offset >= 0 ? "+" : ""}${r.offset}d) · Liq ${fmt(r.liquid, 1)} mm/d<br>` +
        `Q (m³/s): Obs <b>${fmt(r.obs, 2)}</b> | D6 ${fmt(r.g2_d6, 2)} | HSB ${fmt(r.g2_hsb, 2)}<br>` +
        `Q+cpm: D6+cpm <b>${fmt(r.g2_d6_cpm, 2)}</b> | HSB+cpm <b>${fmt(r.g2_hsb_cpm, 2)}</b><br>` +
        `Surf (mm/d): ${fmt(r.g2_d6_surf, 1)} / ${fmt(r.g2_hsb_surf, 1)} / <b>${fmt(r.g2_d6_cpm_surf, 1)}</b> / <b>${fmt(r.g2_hsb_cpm_surf, 1)}</b><br>` +
        `Spill (mm/d): ${fmt(r.g2_d6_spill, 1)} / ${fmt(r.g2_hsb_spill, 1)} / ${fmt(r.g2_d6_cpm_spill, 1)} / <b>${fmt(r.g2_hsb_cpm_spill, 1)}</b><br>` +
        `Soil (mm): ${fmt(r.g2_d6_soil, 0)} / ${fmt(r.g2_hsb_soil, 0)} / ${fmt(r.g2_d6_cpm_soil, 0)} / ${fmt(r.g2_hsb_cpm_soil, 0)}`;
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 300, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    hit.addEventListener("mouseleave", () => { hoverLine.setAttribute("opacity", 0); tip.style.display = "none"; });
    svg.appendChild(hit);
  });
  wrap.appendChild(svg);
}

// =========================================================================
// 3. MONTHLY CYCLE (ALL 4 ARMS)
// =========================================================================
let cycMode = "q";
function renderCycle() {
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
  const obs = byM("obs"), d6 = byM("g2_d6"), hsb = byM("g2_hsb"), dc = byM("g2_d6_cpm"), hc = byM("g2_hsb_cpm");
  const xP = i => ml + (i / 11) * pW;

  let lo = 0, hi = 4.0, yLabel = "Mean Discharge (m³/s)", series = [];
  if (cycMode === "q") {
    lo = 0; hi = 3.9; yLabel = "Mean Discharge (m³/s)";
    series = [
      { name: "Observed", col: COL.obs, w: 2.7, dash: null, vals: months.map((_, i) => obs[i + 1].q) },
      { name: "G2 D6", col: COL.g2_d6, w: 2.3, dash: "6,3", vals: months.map((_, i) => d6[i + 1].q) },
      { name: "G2 HSB", col: COL.g2_hsb, w: 1.9, dash: "4,3", vals: months.map((_, i) => hsb[i + 1].q) },
      { name: "G2 D6+cpm", col: COL.g2_d6_cpm, w: 2.2, dash: null, vals: months.map((_, i) => dc[i + 1].q) },
      { name: "G2 HSB+cpm", col: COL.g2_hsb_cpm, w: 2.5, dash: null, vals: months.map((_, i) => hc[i + 1].q) },
    ];
  } else if (cycMode === "soil") {
    lo = 20; hi = 175; yLabel = "Mean Profile Soil Water (mm)";
    series = [
      { name: "G2 D6 (402 mm)", col: COL.g2_d6, w: 2.3, dash: "6,3", vals: months.map((_, i) => d6[i + 1].soil) },
      { name: "G2 HSB (402 mm)", col: COL.g2_hsb, w: 1.9, dash: "4,3", vals: months.map((_, i) => hsb[i + 1].soil) },
      { name: "G2 D6+cpm (234 mm)", col: COL.g2_d6_cpm, w: 2.2, dash: null, vals: months.map((_, i) => dc[i + 1].soil) },
      { name: "G2 HSB+cpm (234 mm)", col: COL.g2_hsb_cpm, w: 2.5, dash: null, vals: months.map((_, i) => hc[i + 1].soil) },
    ];
  } else if (cycMode === "surface") {
    lo = 0; hi = 160; yLabel = "Monthly Surface Runoff (mm/mo)";
    series = [
      { name: "G2 D6", col: COL.g2_d6, w: 2.3, dash: "6,3", vals: months.map((_, i) => d6[i + 1].surface) },
      { name: "G2 HSB", col: COL.g2_hsb, w: 1.9, dash: "4,3", vals: months.map((_, i) => hsb[i + 1].surface) },
      { name: "G2 D6+cpm", col: COL.g2_d6_cpm, w: 2.3, dash: null, vals: months.map((_, i) => dc[i + 1].surface) },
      { name: "G2 HSB+cpm", col: COL.g2_hsb_cpm, w: 2.5, dash: null, vals: months.map((_, i) => hc[i + 1].surface) },
    ];
  } else {
    lo = 0; hi = 115; yLabel = "Monthly GW8 Aquifer Spill (mm/mo)";
    series = [
      { name: "G2 D6", col: COL.g2_d6, w: 2.3, dash: "6,3", vals: months.map((_, i) => d6[i + 1].spill) },
      { name: "G2 HSB", col: COL.g2_hsb, w: 1.9, dash: "4,3", vals: months.map((_, i) => hsb[i + 1].spill) },
      { name: "G2 D6+cpm", col: COL.g2_d6_cpm, w: 2.2, dash: null, vals: months.map((_, i) => dc[i + 1].spill) },
      { name: "G2 HSB+cpm", col: COL.g2_hsb_cpm, w: 2.5, dash: null, vals: months.map((_, i) => hc[i + 1].spill) },
    ];
  }
  const yP = v => mt + pH - ((v - lo) / (hi - lo)) * pH;

  for (let k = 0; k <= 4; k++) {
    const v = lo + ((hi - lo) * k) / 4;
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yP(v), y2: yP(v), stroke: Math.abs(v) < 1e-6 ? COL.axis : COL.grid }));
    svg.appendChild(svgEl("text", { x: ml - 8, y: yP(v) + 4, "text-anchor": "end", fill: COL.muted, "font-size": 11 }, fmt(v, hi > 20 ? 0 : 1)));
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
      tip.innerHTML = `<b>${m} (1980–2025 mean)</b><br>` + series.map(s => `${s.name}: <b>${fmt(s.vals[i], hi > 20 ? 1 : 2)}</b>`).join("<br>");
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 230, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    hit.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    svg.appendChild(hit);
  });
  wrap.appendChild(svg);
}

// =========================================================================
// 4. 601-HILLSLOPE SPATIAL SCATTER & BINS (CONTRAST SELECTOR)
// =========================================================================
let hillContrast = "hsb_cpm_vs_d6_cpm";
const contrastMeta = {
  hsb_cpm_vs_d6_cpm: { pref: "hc_dc_", title: "HSB+cpm − D6+cpm (HSB effect under rock porosity)" },
  hsb_vs_d6: { pref: "h_d_", title: "HSB − D6 (HSB effect under unscaled porosity)" },
  d6_cpm_vs_d6: { pref: "dc_d_", title: "D6+cpm − D6 (rock porosity effect under D6)" },
};

function renderHills() {
  const xKey = document.getElementById("hill-x").value;
  const metric = document.getElementById("hill-y").value;
  const pref = contrastMeta[hillContrast].pref;
  const yKey = pref + metric;
  const xLabels = {
    k_bed: "Mean Bedrock K (mm/h)",
    w_ratio: "Convergence Ratio (W_toe / W_max)",
    rock_mass: "Mean Layer Rock Mass (%)",
    slope: "Mean Slope (%)",
    rock_pct: "Rock Outcrop Area (%)",
  };
  const yLabels = {
    surf: "ΔSurface Runoff (mm/yr)",
    lat: "ΔLateral Flow (mm/yr)",
    bot: "ΔBottom Drainage (mm/yr)",
    et: "ΔET (mm/yr)",
    sed: "Δ46-yr Hill Sediment (t)",
  };
  const wrap = document.getElementById("hills-chart");
  wrap.innerHTML = "";
  const tip = document.createElement("div");
  tip.className = "tooltip";
  wrap.appendChild(tip);

  const W = 560, H = 310, ml = 60, mr = 18, mt = 16, mb = 44;
  const pW = W - ml - mr, pH = H - mt - mb;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });

  const xs = DATA.hills.map(h => h[xKey]);
  const ys = DATA.hills.map(h => h[yKey]);
  let xLo = Math.min(...xs), xHi = Math.max(...xs);
  let yLo = Math.min(...ys), yHi = Math.max(...ys);
  const xPad = (xHi - xLo) * 0.05 || 0.1;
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
    svg.appendChild(svgEl("text", { x: xP(xv), y: mt + pH + 16, "text-anchor": "middle", fill: COL.muted, "font-size": 10.5 }, fmt(xv, xKey === "w_ratio" || xKey === "k_bed" ? 2 : 0)));
  }
  if (yLo < 0 && yHi > 0) {
    svg.appendChild(svgEl("line", { x1: ml, x2: W - mr, y1: yP(0), y2: yP(0), stroke: COL.axis, "stroke-dasharray": "4,3" }));
  }
  svg.appendChild(svgEl("text", { x: ml + pW / 2, y: H - 6, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, xLabels[xKey]));
  svg.appendChild(svgEl("text", { x: 14, y: mt + pH / 2, transform: `rotate(-90 14 ${mt + pH / 2})`, "text-anchor": "middle", fill: COL.muted, "font-size": 11, "font-weight": 600 }, yLabels[metric]));

  const kCol = k => k <= 0.05 ? "#172f39" : k <= 0.5 ? "#3e54a9" : k <= 1.5 ? "#00745d" : "#ab4606";
  DATA.hills.forEach(h => {
    const c = svgEl("circle", {
      cx: xP(h[xKey]), cy: yP(h[yKey]), r: Math.max(2.5, Math.min(5.5, Math.sqrt(h.area_ha) * 1.2)),
      fill: kCol(h.k_bed), opacity: 0.65
    });
    c.addEventListener("mousemove", e => {
      tip.style.display = "block";
      tip.innerHTML =
        `<b>Hill ${h.hill}</b> (${h.ofes} OFE · ${h.area_ha} ha · Cap ${h.cap_base}→${h.cap_cpm} mm)<br>` +
        `W_toe/max: <b>${h.w_ratio}</b> · K_bed: <b>${h.k_bed} mm/h</b> · Rock: ${h.rock_mass}% mass<br>` +
        `ΔSurf: <b>${fmtSign(h[pref + "surf"], 1)}</b> · ΔLat: <b>${fmtSign(h[pref + "lat"], 1)}</b> · ΔBot: <b>${fmtSign(h[pref + "bot"], 1)}</b> mm/yr<br>` +
        `ΔET: ${fmtSign(h[pref + "et"], 1)} mm/yr · ΔSed: ${fmtSign(h[pref + "sed"], 1)} t`;
      const rect = wrap.getBoundingClientRect();
      tip.style.left = Math.min(rect.width - 285, Math.max(8, e.clientX - rect.left + 12)) + "px";
      tip.style.top = Math.max(8, e.clientY - rect.top - 16) + "px";
    });
    c.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    svg.appendChild(c);
  });
  wrap.appendChild(svg);

  // Refresh spatial bin tables for the active contrast
  const bins = DATA.bins[hillContrast];
  const fillBin = (id, rows) => {
    const tb = document.querySelector(`#${id} tbody`);
    tb.innerHTML = "";
    rows.forEach(r => {
      tb.innerHTML += `<tr><td><b>${r.bin}</b></td><td>${r.hills}</td><td>${fmt(r.area_km2, 2)}</td><td class="${r.d_surf < 0 ? "pos" : "neg"}">${fmtSign(r.d_surf, 1)}</td><td>${fmtSign(r.d_lat, 1)}</td><td>${fmtSign(r.d_bot, 1)}</td><td class="${r.d_et < 0 ? "neg" : "pos"}">${fmtSign(r.d_et, 1)}</td><td>${fmtSign(r.d_sed_t, 0)} t</td></tr>`;
    });
  };
  fillBin("k-bins-table", bins.bedrock);
  fillBin("w-bins-table", bins.convergence);
}

// =========================================================================
// 5. POPULATE ALL 2x2 TABLES & DOWNLOADS
// =========================================================================
function populateTables() {
  const mLabels = {
    g2_d6: "Matched G2 D6 (unscaled 402 mm · Apple M4)",
    g2_hsb: "G2 HSB (unscaled 402 mm · Apple M4)",
    g2_d6_cpm: "G2 D6 + cpm (rock-scaled 234 mm · Apple M4)",
    g2_hsb_cpm: "G2 HSB + cpm (rock-scaled 234 mm · Apple M4)",
    r13_rect_c: "Archived R13 Rect C (rectangular · forest)",
    r13_rect_a: "Archived GW8 Rect A (rectangular · forest)",
    native: "Native wepp_260430 (reference)",
  };
  const fitBody = document.querySelector("#fit-table tbody");
  DATA.fit.filter(r => r.period === "1980–2025" && r.mask === "all" && r.step === "daily").forEach(r => {
    const tr = document.createElement("tr");
    if (r.model === "g2_d6") tr.style.background = "#fdf6ef";
    if (r.model === "g2_hsb_cpm") tr.style.background = "#eff8f6";
    tr.innerHTML = `<td><b>${mLabels[r.model]}</b></td><td>${fmt(r.nse, 4)}</td><td>${fmt(r.kge, 4)}</td><td><b>${fmt(r.joint, 4)}</b></td><td>${fmt(r.r, 4)}</td><td>${fmt(r.alpha, 4)}</td><td>${fmtSign(r.bias_pct, 2)}%</td><td>${fmt(r.rmse, 3)}</td>`;
    fitBody.appendChild(tr);
  });

  // Bootstrap uncertainty table
  const uBody = document.querySelector("#unc-table tbody");
  const short = { g2_d6: "G2 D6", g2_hsb: "G2 HSB", g2_d6_cpm: "G2 D6+cpm", g2_hsb_cpm: "G2 HSB+cpm", r13_rect_c: "R13 Rect C" };
  DATA.uncertainty.filter(r => r.period === "1980–2025").forEach(r => {
    const cls = r.joint_lo > 0 ? "pos" : r.joint_hi < 0 ? "neg" : "";
    uBody.innerHTML += `<tr><td><b>${short[r.candidate]} − ${short[r.control]}</b></td><td class="${cls}"><b>${fmtSign(r.joint_delta, 4)}</b></td><td>[${fmtSign(r.joint_lo, 4)}, ${fmtSign(r.joint_hi, 4)}]</td><td class="${r.nse_delta >= 0 ? "pos" : "neg"}">${fmtSign(r.nse_delta, 4)}</td><td class="${r.kge_delta >= 0 ? "pos" : "neg"}">${fmtSign(r.kge_delta, 4)}</td><td>${fmtSign(r.bias_pct_delta, 2)}%</td></tr>`;
  });

  // 30-min storms table (all 4 arms)
  const stBody = document.querySelector("#storms30-table tbody");
  subEvents.forEach(ev => {
    const m = k => DATA.storms_30m.find(x => x.event === ev && x.model === k);
    const d = m("g2_d6"), h = m("g2_hsb"), dc = m("g2_d6_cpm"), hc = m("g2_hsb_cpm");
    stBody.innerHTML += `<tr><td><b>${ev}</b></td><td>${fmt(d.obs_peak, 1)} <span style="color:var(--muted)">(${fmt(d.obs_Mm3, 2)})</span></td><td>${fmt(d.sim_peak, 1)} <span style="color:var(--muted)">(${fmt(d.sim_Mm3, 2)})</span></td><td><b>${fmt(h.sim_peak, 1)}</b> <span style="color:var(--muted)">(${fmt(h.sim_Mm3, 2)})</span></td><td>${fmt(dc.sim_peak, 1)} <span style="color:var(--muted)">(${fmt(dc.sim_Mm3, 2)})</span></td><td>${fmt(hc.sim_peak, 1)} <span style="color:var(--muted)">(${fmt(hc.sim_Mm3, 2)})</span></td><td>${fmt(d.rmse, 1)} / <b class="pos">${fmt(h.rmse, 1)}</b> / ${fmt(dc.rmse, 1)} / ${fmt(hc.rmse, 1)}</td></tr>`;
  });

  // Flood pools table (top 20, all 4 arms)
  const flBody = document.querySelector("#floods-table tbody");
  for (const pool of ["all", "Nov-Dec", "Apr-Jul"]) {
    for (const mk of ["g2_d6", "g2_hsb", "g2_d6_cpm", "g2_hsb_cpm"]) {
      const r = DATA.floods.find(x => x.pool === pool && x.top_n === 20 && x.model === mk);
      flBody.innerHTML += `<tr><td>${mk === "g2_d6" ? `<b>${pool} (top 20)</b>` : ""}</td><td><b>${short[mk]}</b></td><td>${fmtSign(r.best_pct, 1)}%</td><td>${fmtSign(r.week_pct, 1)}%</td><td>${fmtSign(r.tail_pct, 1)}%</td><td>${r.missed}</td><td>${fmt(r.mae, 2)}</td></tr>`;
    }
  }

  // Annual & seasonal budget table (all 4 arms)
  const bBody = document.querySelector("#budget-table tbody");
  for (const mk of ["obs", "g2_d6", "g2_hsb", "g2_d6_cpm", "g2_hsb_cpm"]) {
    const r = DATA.budget.find(x => x.season === "Annual" && x.model === mk);
    const dry = DATA.dry.find(x => x.model === mk);
    const name = mk === "obs" ? "USGS Observed" : short[mk];
    bBody.innerHTML += `<tr><td><b>${name}</b></td><td>${fmt(r.cap, 1)}</td><td>${fmt(r.outlet_mm, 1)}</td><td>${fmt(r.et, 1)}</td><td>${fmt(r.surface, 1)}</td><td>${fmt(r.lateral, 1)}</td><td>${fmt(r.bottom, 1)}</td><td>${fmt(r.spill, 1)}</td><td>${fmt(r.soil, 1)}</td><td>${fmt(dry.end_m3s, 4)}</td></tr>`;
  }

  // Closure, sediment & runtime table (all 4 arms)
  const clBody = document.querySelector("#closure-table tbody");
  const c = k => DATA.closure.find(x => x.model === k);
  const d6 = c("g2_d6"), hsb = c("g2_hsb"), dc = c("g2_d6_cpm"), hc = c("g2_hsb_cpm");
  const sed0 = DATA.sediment[0], sed3 = DATA.sediment[3];
  [
    ["Porosity cap (basin mean, mm)", fmt(d6.porosity_cap_mm, 1), fmt(hsb.porosity_cap_mm, 1), fmt(dc.porosity_cap_mm, 1), fmt(hc.porosity_cap_mm, 1)],
    ["Max 5-ledger daily peak (m³)", d6.max_balance_m3.toExponential(2), hsb.max_balance_m3.toExponential(2), dc.max_balance_m3.toExponential(2), hc.max_balance_m3.toExponential(2)],
    ["Max GW8 reach residual (m³)", d6.max_reach_res_m3.toExponential(2), hsb.max_reach_res_m3.toExponential(2), dc.max_reach_res_m3.toExponential(2), hc.max_reach_res_m3.toExponential(2)],
    ["Cumulative 46-yr basin residual (m³)", fmtSign(d6.sum_basin_res_m3, 2), fmtSign(hsb.sum_basin_res_m3, 2), fmtSign(dc.sum_basin_res_m3, 2), fmtSign(hc.sum_basin_res_m3, 2)],
    ["Hillslope CPU (601 hills, 46 yr)", `${fmt(d6.hill_cpu_s, 0)} s`, `${fmt(hsb.hill_cpu_s, 0)} s`, `${fmt(dc.hill_cpu_s, 0)} s`, `${fmt(hc.hill_cpu_s, 0)} s`],
    ["Watershed routing CPU (315 reaches)", `${fmt(d6.route_cpu_s, 0)} s`, `${fmt(hsb.route_cpu_s, 0)} s`, `${fmt(dc.route_cpu_s, 0)} s`, `${fmt(hc.route_cpu_s, 0)} s`],
    ["End-to-end total CPU (Apple M4)", `${fmt(d6.hill_cpu_s + d6.route_cpu_s, 0)} s`, `${fmt(hsb.hill_cpu_s + hsb.route_cpu_s, 0)} s`, `${fmt(dc.hill_cpu_s + dc.route_cpu_s, 0)} s`, `${fmt(hc.hill_cpu_s + hc.route_cpu_s, 0)} s`],
    ["46-yr hillslope sediment supply (t)", fmt(d6.hill_sed_t_46yr, 0), fmt(hsb.hill_sed_t_46yr, 0), fmt(dc.hill_sed_t_46yr, 0), fmt(hc.hill_sed_t_46yr, 0)],
    ["46-yr outlet sediment export (t)", fmt(d6.outlet_sed_t_46yr, 0), fmt(hsb.outlet_sed_t_46yr, 0), fmt(dc.outlet_sed_t_46yr, 0), fmt(hc.outlet_sed_t_46yr, 0)],
    ["1982–92 outlet sed vs 14,647 t obs", fmt(sed0.g2_d6, 0), fmt(sed0.g2_hsb, 0), fmt(sed0.g2_d6_cpm, 0), fmt(sed0.g2_hsb_cpm, 0)],
    ["Max daily outlet sed vs 2,458 t/d", fmt(sed3.g2_d6, 0), fmt(sed3.g2_hsb, 0), fmt(sed3.g2_d6_cpm, 0), fmt(sed3.g2_hsb_cpm, 0)],
  ].forEach(([k, a, b, e, f]) => {
    clBody.innerHTML += `<tr><td>${k}</td><td>${a}</td><td>${b}</td><td>${e}</td><td><b>${f}</b></td></tr>`;
  });

  // Downloads
  const dl = document.getElementById("downloads");
  Object.entries(DATA.csv_downloads).forEach(([name, content]) => {
    const btn = document.createElement("button");
    btn.textContent = `Download ${name}.csv`;
    btn.addEventListener("click", () => {
      const blob = new Blob([content], { type: "text/csv;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `blackwood-g2-2x2-${name}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    });
    dl.appendChild(btn);
  });
}

// Init controls
const subPills = document.getElementById("subdaily-pills");
subEvents.forEach(ev => {
  const b = document.createElement("button");
  b.className = "pill";
  b.dataset.ev = ev;
  b.textContent = ev;
  b.addEventListener("click", () => { selSub = ev; renderSubdaily(); });
  subPills.appendChild(b);
});
document.getElementById("toggle-rect-sub").addEventListener("change", e => { showRectSub = e.target.checked; renderSubdaily(); });

const winSel = document.getElementById("win-select");
dailyEvents.forEach(ev => {
  const o = document.createElement("option");
  o.value = ev; o.textContent = ev;
  winSel.appendChild(o);
});
winSel.value = selWin;
winSel.addEventListener("change", () => { selWin = winSel.value; renderDailyWindow(); });
document.querySelectorAll("[data-win-lower]").forEach(b => {
  b.addEventListener("click", () => {
    winLower = b.dataset.winLower;
    document.querySelectorAll("[data-win-lower]").forEach(x => x.classList.toggle("active", x.dataset.winLower === winLower));
    renderDailyWindow();
  });
});
document.querySelectorAll("[data-cyc]").forEach(b => {
  b.addEventListener("click", () => {
    cycMode = b.dataset.cyc;
    document.querySelectorAll("[data-cyc]").forEach(x => x.classList.toggle("active", x.dataset.cyc === cycMode));
    renderCycle();
  });
});
document.querySelectorAll("[data-contrast]").forEach(b => {
  b.addEventListener("click", () => {
    hillContrast = b.dataset.contrast;
    document.querySelectorAll("[data-contrast]").forEach(x => x.classList.toggle("active", x.dataset.contrast === hillContrast));
    renderHills();
  });
});
document.getElementById("hill-x").addEventListener("change", renderHills);
document.getElementById("hill-y").addEventListener("change", renderHills);

renderSubdaily();
renderDailyWindow();
renderCycle();
renderHills();
populateTables();
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="wepp-study" content="Blackwood Creek Variable-Width MOFE (G2) 2x2 Factorial: HSB x Rock-Fragment Porosity">
<title>Blackwood Creek Variable-Width MOFE (G2) · 2×2 HSB × Rock-Fragment Porosity</title>
<style>
{theme_css}
{reports_css}
{custom_css}
</style>
</head>
<body>
<nav class="study-trail" aria-label="Breadcrumb">
  <a href="../package.md">HSB Pressure-Gradient Prototype</a>
  <a href="README.md">Blackwood G2 Notes</a>
  <a href="../cedar/cedar-hsb.html">Cedar 2×2 Report</a>
  <a href="../hsb-pressure-gradient.html">Hillslope Prototype</a>
  <a href="../../README.md">Work Packages</a>
</nav>
<div class="study-context">
  <b>Blackwood Creek (USGS 10336660) · Variable-Width MOFE (G2) 2×2 Factorial</b> · 601 converging hillslopes, 4,454 OFEs, 315 reaches, 26.58 km² · 46 years (1980–2025, 16,802 days) · <code>subsurface_solver ∈ {{"d6", "hsb_semi_implicit"}}</code> × <code>rock_fragment_porosity ∈ {{false, true}}</code> · All 4 arms on <b>Apple M4</b> (10 cores, 9 workers)
</div>

<main>
  <section class="hero">
    <h1>Blackwood Creek Variable-Width MOFE (G2): 2×2 HSB × Rock-Fragment Porosity</h1>
    <p class="subtitle">
      Complete 46-year (1980–2025) 2×2 factorial across all 601 converging WBT hillslopes (4,454 OFEs, R13 rock-outcrop YAML soils, HBP 3.0) and 315 GW8 channel reaches comparing opt-in <code>subsurface_solver = "hsb_semi_implicit"</code> and opt-in <code>rock_fragment_porosity = true</code> against matched production <code>g2_d6</code> and archived rectangular R13 Control C.
    </p>
    <div class="verdict">
      <strong>Closeout Decision &amp; Cross-Basin Synthesis:</strong> <strong><code>rock_fragment_porosity = true</code> is adopted now as the production default</strong>; <code>subsurface_solver = "hsb_semi_implicit"</code> remains opt-in pending Blackwood tuning and a <strong>general multi-metric / process-level assessment not tied to NSE alone</strong>. Leaving <code>por</code>/<code>ul</code> unscaled by <code>cpm</code> is a third-order simulacrum that hides ~169 mm of phantom pore space inside solid rock fragments on Blackwood, accidentally compensating for shallow 30–50 cm mapped soil depth and inflating daily NSE for the wrong physical reason — gating on NSE alone is what previously caused the rock-fragment correction to be rejected and is blind to compensatory mechanisms. All <strong>4 × 601 = 2,404 hillslope-runs and 4 × 315-reach watershed runs closed cleanly</strong> (max 5-ledger daily peak <code>4.84 × 10⁻¹⁰ m³</code>). Under physical rock-corrected porosity, <strong><code>g2_hsb_cpm</code> beats <code>g2_d6_cpm</code> by +0.0717 NSE and +0.0476 Joint</strong> (95% CI <code>[+0.0223, +0.0793]</code>), cuts rock-induced overland runoff nearly in half (<code>561.4 → 291.0 mm/yr</code>), cuts hillslope erosion by <code>−33.7%</code>, moves top-20 daily floods much closer to observed (<code>±1d −24.9% → −4.9%</code>, <code>7d −17.0% → +2.4%</code>, <code>3d tail −17.0% → +4.1%</code>), and provides physically consistent perched water-table height <i>h(s,t)</i> and converging-hollow pore pressure for shallow landslide susceptibility. Blackwood's remaining winter peak overshoot should be addressed directly through regolith depth and GW8 coupling rather than phantom rock pores.
    </div>
  </section>

  <div class="kpi-grid">
    <div class="kpi amber">
      <div class="label">Best Daily Skill (16,802 d)</div>
      <div class="val">0.7752 <span style="font-size:13px;font-weight:500">(G2 D6)</span></div>
      <div class="sub">D6 0.7752 · HSB 0.7393 · HSB+cpm 0.7183 · D6+cpm 0.6707</div>
    </div>
    <div class="kpi teal">
      <div class="label">HSB Gain Under cpm</div>
      <div class="val">+0.0476 Joint</div>
      <div class="sub">95% CI [+0.0223, +0.0793] · ΔNSE +0.0717 · Surf −270.5 mm/yr</div>
    </div>
    <div class="kpi indigo">
      <div class="label">Basin Pore Capacity</div>
      <div class="val">402.4 → 233.8 mm</div>
      <div class="sub">−41.9% cap on shallow alpine soils (vs 1,015→578 mm on Cedar)</div>
    </div>
    <div class="kpi teal">
      <div class="label">Best 30-Min Storm RMSE</div>
      <div class="val">G2 HSB (5/5)</div>
      <div class="sub">Unscaled HSB cuts peak overshoot; cpm overshoots peaks (+47–71% Nov–Dec)</div>
    </div>
    <div class="kpi amber">
      <div class="label">Top-20 All-Flood Bias</div>
      <div class="val">−4.9% <span style="font-size:13px;font-weight:500">(HSB+cpm)</span></div>
      <div class="sub">7d vol +2.4%, 3d tail +4.1% (vs D6 −24.9% / −17.0% / −17.0%)</div>
    </div>
    <div class="kpi teal">
      <div class="label">2×2 Closure (2,404 hills)</div>
      <div class="val">≤ 4.84×10⁻¹⁰ m³</div>
      <div class="sub">All 4 arms closed on Apple M4 · 2 edge-case bugs caught &amp; fixed</div>
    </div>
  </div>

  <!-- CONFIGURATION & HARDWARE PROVENANCE -->
  <section class="card" id="configuration">
    <h2>Experiment Configuration &amp; Hardware Provenance</h2>
    <p class="lead">
      Controlled 2×2 factorial on Blackwood Creek's variable-width MOFE (<code>G2</code>) deck holding terrain, soils, climate, snow, and GW8 channel routing identical across all four arms on the same binary and host.
    </p>
    <div class="table-scroll">
      <table>
        <thead><tr><th>Parameter / Component</th><th>Specification</th></tr></thead>
        <tbody>
          <tr><td><b>Hillslope deck</b></td><td>Stage 4c variable-width MOFE Blackwood <code>g2/1..601</code> rsynced from <code>forest:/workdir/scratch/blackwood-stage4c-20261231/g2</code>; 601 hillslopes, 4,454 OFEs, 26.58 km², 46 years (1980–2025, 16,802 days)</td></tr>
          <tr><td><b>Hillslope geometry</b></td><td><b>Variable-width converging/diverging WBT MOFE (<code>G2</code>)</b> (<code>2023.3</code> <code>.slp</code>); 238 strong-convergence hills (<code>W_toe/W_max ≤ 0.4</code>, 12.63 km²); triggers adaptive 10-minute soil exchange</td></tr>
          <tr><td><b>Soils &amp; anisotropy</b></td><td>R13 <code>wepp-forest-soil-v2</code> <code>.soil.yaml</code> with exposed rock outcrops (<code>rock_area_fraction</code>) and mapped bedrock <code>k_bed</code> (0.0018 to 1.8 mm/h); anisotropy <b>25.0</b> / <b>1.0</b></td></tr>
          <tr><td><b>2×2 factors (TOML keys)</b></td><td><code>subsurface_solver ∈ {{"d6", "hsb_semi_implicit"}}</code> × <code>rock_fragment_porosity ∈ {{false, true}}</code> (scales storage porosity <code>ul</code> and lateral air-entry <code>threshold</code> by fine-earth volume fraction <code>cpm</code> without double-scaling <code>wp</code>, <code>fc</code>, initial storage, or Green–Ampt).</td></tr>
          <tr><td><b>Watershed network</b></td><td>GW8 <code>wepp-forest-watershed-runfile-v3</code> (315 reaches, outlet 916, HBP 3.0 recharge sidecar, 100 mm shallow aquifer with 30-d recession &amp; overflow spill, hourly snowpack <code>rst = -1.5</code>)</td></tr>
          <tr><td><b>Binary, bugfixes &amp; host</b></td><td><code>wepp-forest-rs</code> release build (<code>feature/hsb-pressure-gradient-prototype</code> off <code>198559ce</code>) + two numerical edge-case fixes exposed by the 2,404-hill sweep: <code>kahan_add</code> nonnegativity guard in <code>d6.rs</code> (hill 152) and subnormal Wave-1 <code>qin == 0</code> guard in <code>erosion/timed/distributed.rs</code> (hill 130). <b>All 4 arms</b> ran locally on <b>Apple M4</b> (10 cores, 9 workers).</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 1: 2x2 DAILY FIT & BOOTSTRAP CONTRASTS -->
  <section class="card" id="fit">
    <h2>1. Full 46-Year Daily Skill (1980–2025) &amp; Paired-Year Bootstrap Contrasts</h2>
    <p class="lead">
      The 2×2 design separates two opposing physics effects on Blackwood: (1) cutting shallow alpine pore capacity <code>402 → 234 mm</code> degrades daily NSE under both solvers because winter storm pulses overwhelm the 234 mm profile (<code>α</code> jumps from <code>0.893 → 1.122</code> under <code>g2_d6_cpm</code>); (2) <strong>HSB strongly mitigates rock-induced flashiness</strong>, lifting <code>g2_hsb_cpm</code> above <code>g2_d6_cpm</code> by <strong>+0.0717 NSE / +0.0476 Joint</strong> (95% CI <code>[+0.0223, +0.0793]</code>), though unscaled <code>g2_d6</code> remains best overall on daily NSE/KGE.
    </p>
    <div class="table-scroll">
      <table id="fit-table">
        <thead><tr><th>Model (1980–2025 daily, 16,802 d)</th><th>NSE</th><th>KGE</th><th>Joint</th><th>r</th><th>α</th><th>Vol bias</th><th>RMSE (m³/s)</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
    <h3 style="margin:16px 0 6px;font-size:14.5px">Paired-Year Bootstrap Contrasts (10,000 Resamples, 46 Years)</h3>
    <div class="table-scroll">
      <table id="unc-table">
        <thead><tr><th>Contrast (Candidate − Control)</th><th>ΔJoint</th><th>95% CI (Joint)</th><th>ΔNSE</th><th>ΔKGE</th><th>ΔVol Bias</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 2: 30-MINUTE SUBDAILY STORM EXPLORER -->
  <section class="card" id="subdaily">
    <h2>2. Five Iconic 48-Hour Subdaily Storms (30-Minute Outlet Hydrographs)</h2>
    <p class="lead">
      At 30-minute resolution, the tradeoff between <strong>48-hour storm volume</strong> and <strong>instantaneous peak overshoot</strong> is crystal clear. Under <code>rock_fragment_porosity = true</code>, 48-hour storm volumes jump closer to observed on 4 of 5 storms (Jan 1997: <code>8.51 → 10.19</code> vs <code>9.71 Mm³</code>; Dec 2005: <code>3.17 → 3.52</code> vs <code>3.91 Mm³</code>; Jan 2017: <code>1.62 → 2.09</code> vs <code>3.11 Mm³</code>; Apr 2018: <code>1.22 → 1.75</code> vs <code>2.17 Mm³</code>), <strong>but</strong> because that extra storm water exits as overland runoff on 234 mm profiles, 30-min peaks overshoot even further (Oct 2021 jumps <code>18.5 → 67.1 m³/s</code> under <code>d6_cpm</code> vs <code>18.1</code> obs; <code>hsb_cpm</code> pulls it back to <code>39.3</code>). Unscaled <code>g2_hsb</code> retains the lowest 30-min RMSE on all 5 storms.
    </p>
    <div class="controls">
      <div class="pill-group" id="subdaily-pills"></div>
      <label style="margin-left:auto;font-size:12.5px;color:var(--muted);display:flex;align-items:center;gap:5px;cursor:pointer">
        <input type="checkbox" id="toggle-rect-sub"> Show archived R13 Rect C
      </label>
    </div>
    <div class="legend">
      <span class="swatch"><i style="background:#172f39"></i>USGS 30-min Obs</span>
      <span class="swatch"><i class="dashed-d6"></i>G2 D6 (402 mm)</span>
      <span class="swatch"><i class="dashed-hsb"></i>G2 HSB (402 mm)</span>
      <span class="swatch"><i style="background:#3e54a9"></i>G2 D6+cpm (234 mm)</span>
      <span class="swatch"><i style="background:#00745d"></i>G2 HSB+cpm (234 mm)</span>
    </div>
    <div class="svg-wrap" id="subdaily-chart"></div>
    <div class="storm-summary" id="subdaily-cards"></div>
    <div class="table-scroll" style="margin-top:12px">
      <table id="storms30-table">
        <thead><tr><th>48-h Storm</th><th>Obs Peak (Mm³)</th><th>G2 D6 (Mm³)</th><th>G2 HSB (Mm³)</th><th>G2 D6+cpm (Mm³)</th><th>G2 HSB+cpm (Mm³)</th><th>RMSE (D6 / HSB / D6+c / HSB+c)</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 3: DAILY FLOOD WINDOWS & FLOODS TABLE -->
  <section class="card" id="windows">
    <h2>3. Daily Flood Windows &amp; Fixed Top-20 Flood Pools</h2>
    <p class="lead">
      Compare 15-day daily trajectories across all four arms. Toggle the lower panel between <strong>GW8 Aquifer Spill</strong>, <strong>Surface Return</strong>, <strong>Profile Soil Water</strong>, and <strong>Toe TSW</strong> to inspect how <code>d6_cpm</code> converts winter storms into massive surface return spikes whereas <code>hsb_cpm</code> routes half of that excess through subsurface drainage and GW8 spill. Notice in the fixed top-20 table that <code>g2_hsb_cpm</code> nearly eliminates overall daily flood bias (<code>−4.9%</code> peak, <code>+2.4%</code> 7-day vol, <code>+4.1%</code> 3-day tail; <code>0</code> missed spring floods) — at the expense of <code>+47.3%</code> peak overshoot on Nov–Dec rain-on-snow events.
    </p>
    <div class="controls">
      <label for="win-select"><b>Flood window:</b></label>
      <select id="win-select"></select>
      <div class="pill-group">
        <button class="pill active" data-win-lower="gw">GW8 Spill (mm/d)</button>
        <button class="pill" data-win-lower="surf">Surface Return (mm/d)</button>
        <button class="pill" data-win-lower="soil">Profile Soil (mm)</button>
        <button class="pill" data-win-lower="tsw">Toe TSW (mm)</button>
      </div>
    </div>
    <div class="legend">
      <span class="swatch"><i style="background:#172f39"></i>USGS Daily Obs</span>
      <span class="swatch"><i class="dashed-d6"></i>G2 D6</span>
      <span class="swatch"><i class="dashed-hsb"></i>G2 HSB</span>
      <span class="swatch"><i style="background:#3e54a9"></i>G2 D6+cpm</span>
      <span class="swatch"><i style="background:#00745d"></i>G2 HSB+cpm</span>
      <span class="swatch"><i style="background:#6ca6c1;height:10px;opacity:.5"></i>Liquid rain+melt</span>
    </div>
    <div class="svg-wrap" id="window-chart"></div>
    <h3 style="margin:16px 0 6px;font-size:14.5px">Fixed Flood Pools (Top 20 Events per Pool, 1980–2025)</h3>
    <div class="table-scroll">
      <table id="floods-table">
        <thead><tr><th>Pool</th><th>Arm</th><th>±1d Peak Bias</th><th>7-day Vol Bias</th><th>3-day Tail Bias</th><th>Missed (&lt;50%)</th><th>Week MAE (m³/s)</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 4: MONTHLY CYCLE & WATER BUDGET -->
  <section class="card">
    <h2>4. Monthly Cycle, Annual 2×2 Water Budget &amp; Dry-Week Low Flows</h2>
    <p class="lead">
      Cutting pore capacity <code>402 → 234 mm</code> costs only <code>−8.1 mm/yr</code> of ET under <code>d6_cpm</code> (<code>464.3 → 456.2 mm/yr</code>) and <strong>zero incremental ET under HSB</strong> (<code>g2_hsb</code> <code>432.9</code> vs <code>g2_hsb_cpm</code> <code>433.8 mm/yr</code>), but radically changes surface vs subsurface partitioning: <code>g2_d6_cpm</code> pushes surface runoff to <code>561.4 mm/yr</code> (+46% over <code>g2_d6</code>) while starving bottom recharge (<code>732.6 → 544.4 mm/yr</code>), whereas <code>g2_hsb_cpm</code> pulls surface runoff right back down to <code>291.0 mm/yr</code>.
    </p>
    <div class="controls">
      <div class="pill-group">
        <button class="pill active" data-cyc="q">Monthly Discharge (m³/s)</button>
        <button class="pill" data-cyc="soil">Profile Soil Water (mm)</button>
        <button class="pill" data-cyc="surface">Monthly Surface Return (mm/mo)</button>
        <button class="pill" data-cyc="spill">Monthly GW8 Spill (mm/mo)</button>
      </div>
    </div>
    <div class="svg-wrap" id="cycle-chart"></div>
    <div class="table-scroll" style="margin-top:12px">
      <table id="budget-table">
        <thead><tr><th>Arm (Annual 1980–2025)</th><th>Cap (mm)</th><th>Outlet (mm)</th><th>ET</th><th>Surface</th><th>Lateral</th><th>Bottom</th><th>GW8 Spill</th><th>Mean Soil</th><th>Dry-wk Q (m³/s)</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 5: 601-HILLSLOPE SPATIAL ATTRIBUTION -->
  <section class="card">
    <h2>5. 601-Hillslope Spatial Attribution (Bedrock K, Convergence &amp; Rock Content)</h2>
    <p class="lead">
      Switch between the three key 2×2 contrasts across all 601 variable-width hillslopes. Under <code>rock_fragment_porosity = true</code>, HSB's lateral drainage benefit amplifies dramatically on converging slopes (<code>W_toe/max ≤ 0.4</code>), removing hundreds of mm/yr of rock-induced saturation-excess return and tens of thousands of tonnes of erosion, while high-permeability Sky bedrock hills (<code>K &gt; 1.5 mm/h</code>) still exhibit the large basal drainage jump.
    </p>
    <div class="controls">
      <div class="pill-group">
        <button class="pill active" data-contrast="hsb_cpm_vs_d6_cpm">HSB+cpm − D6+cpm</button>
        <button class="pill" data-contrast="hsb_vs_d6">HSB − D6 (unscaled)</button>
        <button class="pill" data-contrast="d6_cpm_vs_d6">D6+cpm − D6 (rock effect)</button>
      </div>
    </div>
    <div class="grid-2">
      <div>
        <div class="controls">
          <label for="hill-x"><b>X:</b></label>
          <select id="hill-x">
            <option value="k_bed">Mean Bedrock K (mm/h)</option>
            <option value="w_ratio">Convergence Ratio (W_toe / W_max)</option>
            <option value="rock_mass">Mean Layer Rock Mass (%)</option>
            <option value="slope">Mean Slope (%)</option>
            <option value="rock_pct">Rock Outcrop Area (%)</option>
          </select>
          <label for="hill-y"><b>Y:</b></label>
          <select id="hill-y">
            <option value="surf">ΔSurface Runoff (mm/yr)</option>
            <option value="bot">ΔBottom Drainage (mm/yr)</option>
            <option value="lat">ΔLateral Flow (mm/yr)</option>
            <option value="et">ΔET (mm/yr)</option>
            <option value="sed">Δ46-yr Sediment (t)</option>
          </select>
        </div>
        <div class="legend">
          <span class="swatch"><i style="background:#172f39;width:9px;height:9px;border-radius:50%"></i>K ≤ 0.05</span>
          <span class="swatch"><i style="background:#3e54a9;width:9px;height:9px;border-radius:50%"></i>0.05–0.50</span>
          <span class="swatch"><i style="background:#00745d;width:9px;height:9px;border-radius:50%"></i>0.50–1.50</span>
          <span class="swatch"><i style="background:#ab4606;width:9px;height:9px;border-radius:50%"></i>K &gt; 1.50 mm/h</span>
        </div>
        <div class="svg-wrap" id="hills-chart"></div>
      </div>
      <div>
        <h3 style="margin:0 0 4px;font-size:13.5px">Area-Weighted Response by Bedrock K</h3>
        <table id="k-bins-table">
          <thead><tr><th>Bedrock K</th><th>Hills</th><th>km²</th><th>ΔSurf</th><th>ΔLat</th><th>ΔBot</th><th>ΔET</th><th>ΔSed</th></tr></thead>
          <tbody></tbody>
        </table>
        <h3 style="margin:12px 0 4px;font-size:13.5px">Area-Weighted Response by Convergence (W_toe / W_max)</h3>
        <table id="w-bins-table">
          <thead><tr><th>Convergence</th><th>Hills</th><th>km²</th><th>ΔSurf</th><th>ΔLat</th><th>ΔBot</th><th>ΔET</th><th>ΔSed</th></tr></thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
    <div class="callout">
      <strong>Cross-Basin Takeaway (Cedar vs Blackwood):</strong> On deep glacial till (<strong>Cedar</strong>: <code>1,015 → 578 mm</code> cap), full rock-fragment porosity correction + HSB (<code>hsb_cpm</code>) is a clear winner on every daily skill metric (<code>NSE 0.5658 → 0.5808</code>, <code>KGE 0.7507 → 0.7897</code>, <code>Joint 0.6582 → 0.6852</code>). On shallow alpine soils (<strong>Blackwood</strong>: <code>402 → 234 mm</code> cap), treating 100% of rock volume as zero-porosity impervious solid leaves too little regolith/saprolite storage for Sierra atmospheric rivers — and HSB's basal rate release simultaneously dumps excess water into GW8 spill. Two clean next ablations follow directly: (1) <strong>lateral-only HSB</strong> (decoupling along-slope pressure gradients from basal `1/24` removal) and (2) <strong>fractional rock/saprolite porosity</strong> (or explicit weathered-regolith sublayer beneath shallow SSURGO horizons).
    </div>
  </section>

  <!-- SECTION 6: CLOSURE, SEDIMENT, RUNTIME & DOWNLOADS -->
  <section class="card">
    <h2>6. Five-Ledger Closure, Sediment, Compute Cost &amp; Downloadable CSVs</h2>
    <p class="lead">
      All four complete 46-year variable-width arms (2,404 hillslope runs × 16,802 days = 40.39 million hill-days + 4 × 315-reach GW8 routing runs) closed every hillslope ledger, reach shallow-aquifer balance, and basin water budget on Apple M4.
    </p>
    <div class="table-scroll">
      <table id="closure-table">
        <thead><tr><th>Diagnostic (Apple M4 · 9 workers)</th><th>G2 D6</th><th>G2 HSB</th><th>G2 D6+cpm</th><th>G2 HSB+cpm</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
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
    out = HERE / "blackwood-g2-hsb.html"
    html = build_html()
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out} ({len(html):,} bytes)", flush=True)


if __name__ == "__main__":
    main()
