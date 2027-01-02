#!/usr/bin/env python3
"""Generate standalone interactive HTML report for 20270101_hsb_pressure_gradient.

Standard-library only. Embeds styles, scripts, and all verified CSV datasets so
`hsb-pressure-gradient.html` runs 100% offline and matches the Blackwood /
WEPP-Forest viewer theme (`tools/pages/theme.css`).
"""

import csv
import json
import sys
from pathlib import Path


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="wepp-study" content="Rust 1.3.3 · Branch feature/hsb-pressure-gradient-prototype (off 198559ce) · 16 coupled hillslopes + Troch (2003) &amp; Melody ablations">
<title>1D Semi-Implicit HSB Pressure-Gradient Prototype · WEPP-Forest</title>
<style>
:root {
  --ink: #172f39;
  --muted: #49636b;
  --rule: #d3dfe1;
  --bg: #f2f5f5;
  --panel: #ffffff;
  --pine: #006755;
  --mast: #122f39;
  --native: #3e54a9;
  --amber: #ab4606;
  --rust: #00745d;
  --plum: #7d3c6a;
  --slate: #5c6f78;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  color: var(--ink);
  background: var(--bg);
  font: 14px/1.5 system-ui, -apple-system, sans-serif;
  font-variant-numeric: tabular-nums;
}
:focus-visible { outline: 3px solid #c55a0c; outline-offset: 2px; }
a { color: var(--pine); text-underline-offset: .18em; }
a:hover { text-decoration-thickness: 2px; }

.mast {
  background: var(--mast);
  color: #fff;
  padding: 14px 3%;
}
.mast-inner {
  max-width: 1220px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 20px;
}
.mast .brand {
  font-weight: 700;
  letter-spacing: .04em;
  color: #fff;
  text-decoration: none;
}
.mast .sep { color: #6a878e; }
.mast nav {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin-left: auto;
}
.mast nav a {
  color: #d7e8ec;
  text-decoration: none;
  font-weight: 550;
  font-size: 13px;
}
.mast nav a:hover { text-decoration: underline; }

.context-bar {
  background: var(--panel);
  border-bottom: 1px solid var(--rule);
  padding: 10px 3%;
  color: var(--muted);
  font-size: 13px;
}
.context-inner {
  max-width: 1220px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;
  gap: 6px 20px;
  align-items: center;
}
.context-inner b { color: var(--ink); }

main {
  max-width: 1220px;
  margin: 0 auto;
  padding: 20px 3% 40px;
}
h1 { font: 700 25px/1.22 system-ui, sans-serif; letter-spacing: -.025em; margin: 0 0 8px; }
h2 { font: 650 18px/1.28 system-ui, sans-serif; margin: 0 0 10px; letter-spacing: -.015em; }
h3 { font: 650 14px/1.3 system-ui, sans-serif; margin: 0 0 6px; color: var(--ink); }
p.lead { color: var(--muted); margin: 0 0 18px; max-width: 82ch; }

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}
.kpi {
  background: var(--panel);
  border: 1px solid var(--rule);
  border-radius: 8px;
  padding: 13px 15px;
}
.kpi .label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }
.kpi .val { font-size: 22px; font-weight: 700; margin: 4px 0 2px; color: var(--ink); }
.kpi .sub { font-size: 12px; color: var(--muted); }
.kpi.teal .val { color: var(--rust); }
.kpi.amber .val { color: var(--amber); }

section.panel {
  background: var(--panel);
  border: 1px solid var(--rule);
  border-radius: 8px;
  padding: 18px 20px;
  margin-bottom: 20px;
}
.panel-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px 16px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--rule);
  padding-bottom: 10px;
}
.controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  align-items: center;
  margin-bottom: 14px;
}
.controls label {
  font-size: 13px;
  color: var(--muted);
  display: flex;
  align-items: center;
  gap: 6px;
}
button, select {
  background: #fff;
  border: 1px solid #9fb3b7;
  border-radius: 5px;
  color: var(--ink);
  font: inherit;
  font-size: 13px;
  padding: 5px 10px;
  cursor: pointer;
}
button:hover, select:hover { border-color: var(--rust); background: #eff8f6; }
button.active, button[aria-pressed="true"] {
  background: var(--pine);
  border-color: var(--pine);
  color: #fff;
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
  gap: 16px;
  margin-bottom: 14px;
}
.chart-box {
  border: 1px solid var(--rule);
  border-radius: 6px;
  padding: 12px 14px 8px;
  background: #fcfdfd;
  position: relative;
}
.chart-title {
  font-weight: 650;
  font-size: 13.5px;
  margin-bottom: 4px;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
}
.chart-title span.unit { font-weight: 400; color: var(--muted); font-size: 12px; }
svg.plot { width: 100%; height: auto; display: block; overflow: visible; }
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  font-size: 12px;
  color: var(--muted);
  margin: 6px 0 2px;
}
.leg-item { display: inline-flex; align-items: center; gap: 6px; }
.leg-swatch {
  width: 22px;
  height: 3px;
  display: inline-block;
  border-radius: 2px;
}

.callout {
  background: #f5faf9;
  border-left: 3px solid var(--rust);
  padding: 10px 14px;
  border-radius: 0 6px 6px 0;
  font-size: 13px;
  margin: 10px 0 14px;
}
.callout.warn {
  background: #fdf7f2;
  border-left-color: var(--amber);
}

.table-wrap { overflow-x: auto; margin-top: 10px; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}
th, td {
  padding: 6px 8px;
  border-bottom: 1px solid var(--rule);
  text-align: right;
  white-space: nowrap;
}
th:first-child, td:first-child, th.txt, td.txt { text-align: left; white-space: normal; }
thead th {
  background: #f5f8f8;
  color: var(--muted);
  font-weight: 650;
  border-bottom: 2px solid var(--rule);
}
tbody tr:hover { background: #f6fbfa; }
.badge {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 650;
}
.badge.d6 { background: #fceee5; color: var(--amber); }
.badge.hsb { background: #e5f4f0; color: var(--rust); }
.badge.pass { background: #e5f4f0; color: #005c4a; }
.delta-pos { color: var(--rust); font-weight: 600; }
.delta-neg { color: var(--amber); font-weight: 600; }

.tooltip {
  position: fixed;
  pointer-events: none;
  background: rgba(18, 47, 57, 0.96);
  color: #fff;
  padding: 7px 10px;
  border-radius: 5px;
  font-size: 12px;
  line-height: 1.4;
  box-shadow: 0 4px 12px rgba(0,0,0,.18);
  z-index: 999;
  display: none;
  max-width: 280px;
}

.bug-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 12px;
  margin-top: 10px;
}
.bug-card {
  border: 1px solid var(--rule);
  border-radius: 6px;
  padding: 11px 13px;
  background: #fcfdfd;
  font-size: 12.5px;
}
.bug-card .tag {
  font-size: 11px;
  font-weight: 700;
  color: var(--pine);
  text-transform: uppercase;
  letter-spacing: .04em;
}
.bug-card p { margin: 4px 0 0; color: var(--muted); }
code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
  background: #eef3f4;
  padding: 1px 4px;
  border-radius: 3px;
}
footer {
  max-width: 1220px;
  margin: 0 auto 30px;
  padding: 0 3%;
  color: var(--muted);
  font-size: 12px;
}
@media (max-width: 720px) {
  .chart-grid { grid-template-columns: 1fr; }
  h1 { font-size: 21px; }
}
</style>
</head>
<body>
<header class="mast">
  <div class="mast-inner">
    <a class="brand" href="package.md">WEPP-FOREST · 20270101_HSB_PRESSURE_GRADIENT</a>
    <span class="sep">|</span>
    <span style="font-size:13px;color:#d7e8ec">1D Semi-Implicit HSB Pressure-Gradient Validation</span>
    <nav aria-label="Sections">
      <a href="#coupled">Coupled runs</a>
      <a href="#mechanisms">Mechanisms</a>
      <a href="#troch">Troch (2003)</a>
      <a href="#numerics">Stability &amp; cost</a>
      <a href="#debugging">Integration audit</a>
      <a href="package.md">Work package</a>
    </nav>
  </div>
</header>

<div class="context-bar">
  <div class="context-inner">
    <span><b>Study date:</b> 1 January 2027</span>
    <span><b>Branch:</b> <code>feature/hsb-pressure-gradient-prototype</code> (off <code>198559ce</code>)</span>
    <span><b>Opt-in key:</b> <code>subsurface_solver = "hsb_semi_implicit"</code></span>
    <span><b>Colors:</b> <span class="badge d6">Amber = Production D6</span> <span class="badge hsb">Teal = Candidate HSB</span></span>
  </div>
</div>

<main id="result">
  <h1>Positive pressure gradients in D6: coupled validation &amp; mechanism isolation</h1>
  <p class="lead">
    Production D6 solves lateral flow as a one-way kinematic wave (<i>J<sub>x</sub></i> = sin <i>i</i>), assumes unit vertical hydraulic gradient (<i>J<sub>z</sub></i> = 1), and applies a legacy <code>1/24 h<sup>&minus;1</sup></code> basal rate.
    This interactive report pairs <b>32 full coupled release-binary hillslope simulations</b> (11 synthetic rocky Melody hillslopes + 5 real multi-year snow/frost forest hillslopes) with isolated Troch et al. (2003), Melody ablation, and vertical hydrostatic overburden benchmarks.
  </p>

  <div class="kpi-grid" id="kpis"></div>

  <!-- SECTION 1: COUPLED HILLSLOPE VALIDATION -->
  <section class="panel" id="coupled">
    <div class="panel-head">
      <div>
        <h2>1. Full coupled <code>wepp-forest-rs</code> validation (infiltration + wave + ET + snow/frost + 5-ledger audit)</h2>
        <div style="font-size:12.5px;color:var(--muted)">Production <code>d6</code> (amber dashed) vs. wired opt-in <code>hsb_semi_implicit</code> (teal solid) from <code>H.wat.parquet</code> &amp; <code>H.soil.parquet</code>.</div>
      </div>
      <div>
        <button type="button" id="dl-coupled-daily">Download daily CSV</button>
        <button type="button" id="dl-coupled-summary">Download summary CSV</button>
      </div>
    </div>

    <div class="controls">
      <label>Melody coupled scenario:
        <select id="sel-coupled-case"></select>
      </label>
      <label>Flux series:
        <select id="sel-coupled-flux">
          <option value="lateral_mm">Toe lateral outflow (mm/d)</option>
          <option value="runoff_mm">Toe surface runoff (mm/d)</option>
          <option value="deep_mm">Deep percolation (mm/d)</option>
          <option value="mean_sw_mm">Mean total profile water (mm)</option>
        </select>
      </label>
    </div>

    <div class="callout" id="coupled-note"></div>

    <div class="chart-grid">
      <div class="chart-box">
        <div class="chart-title">
          <span>Upper-horizon soil water (0&ndash;100 mm <code>TSW</code>)</span>
          <span class="unit">mm &middot; days 1&ndash;14</span>
        </div>
        <div class="legend">
          <span class="leg-item"><span class="leg-swatch" style="background:var(--amber);border-top:2px dashed var(--amber);height:0"></span>D6 toe TSW</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--rust)"></span>HSB toe TSW</span>
          <span class="leg-item"><span class="leg-swatch" style="background:#d98a54;border-top:2px dotted #d98a54;height:0"></span>D6 mean TSW</span>
          <span class="leg-item"><span class="leg-swatch" style="background:#4ca593;border-top:2px dotted #4ca593;height:0"></span>HSB mean TSW</span>
        </div>
        <svg id="svg-coupled-tsw" class="plot" viewBox="0 0 540 240"></svg>
      </div>
      <div class="chart-box">
        <div class="chart-title">
          <span id="coupled-flux-title">Toe lateral outflow</span>
          <span class="unit" id="coupled-flux-unit">mm/d &middot; days 1&ndash;14</span>
        </div>
        <div class="legend">
          <span class="leg-item"><span class="leg-swatch" style="background:var(--amber);border-top:2px dashed var(--amber);height:0"></span>Production D6</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--rust)"></span>Candidate HSB semi-implicit</span>
        </div>
        <svg id="svg-coupled-flux" class="plot" viewBox="0 0 540 240"></svg>
      </div>
    </div>

    <div class="controls" style="margin-top:14px;margin-bottom:6px">
      <button type="button" class="active" data-group="all">All 16 coupled pairs</button>
      <button type="button" data-group="melody_synthetic">11 Melody rocky hillslopes (14-day window)</button>
      <button type="button" data-group="forest_diagnostic">5 Real multi-year forest decks (annual means)</button>
    </div>
    <div class="table-wrap">
      <table id="tbl-coupled">
        <thead>
          <tr>
            <th class="txt">Scenario</th>
            <th>OFEs / yr</th>
            <th>D6 Q (mm)</th>
            <th>HSB Q (mm)</th>
            <th>D6 Lat (mm)</th>
            <th>HSB Lat (mm)</th>
            <th>D6 Dp (mm)</th>
            <th>HSB Dp (mm)</th>
            <th>D6 / HSB Toe TSW (mm)</th>
            <th>D6 / HSB Wall (ms)</th>
            <th>Max soil res (m&sup3;)</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 2: MECHANISM ISOLATION -->
  <section class="panel" id="mechanisms">
    <div class="panel-head">
      <div>
        <h2>2. Isolating the three mechanisms behind slow upper-horizon drying</h2>
        <div style="font-size:12.5px;color:var(--muted)">Five controlled arms on saturated Melody rocky soil (<code>drying.csv</code>) + vertical hydrostatic overburden over a 2 mm/h pan (<code>vertical.csv</code>).</div>
      </div>
      <div>
        <button type="button" id="dl-drying">Download drying.csv</button>
      </div>
    </div>

    <div class="controls">
      <label>Melody recession geometry:
        <select id="sel-dry-case"></select>
      </label>
      <label>Upper-horizon metric:
        <select id="sel-dry-metric">
          <option value="toe_l0">Toe Layer 0 mobile fraction (0&ndash;100 mm)</option>
          <option value="mean_l0">Hillslope-mean Layer 0 mobile fraction</option>
          <option value="mean_rel_storage">Mean total column relative storage</option>
          <option value="cum_lateral_mm">Cumulative lateral export (mm)</option>
        </select>
      </label>
    </div>

    <div class="chart-grid">
      <div class="chart-box">
        <div class="chart-title">
          <span id="dry-chart-title">Toe Layer 0 drying from 100% saturation</span>
          <span class="unit">hours 0&ndash;72</span>
        </div>
        <div class="legend">
          <span class="leg-item"><span class="leg-swatch" style="background:var(--amber);border-top:2px dashed var(--amber);height:0"></span>d6_kinematic</span>
          <span class="leg-item"><span class="leg-swatch" style="background:#d98a54"></span>d6_basal_fix</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--rust)"></span>hsb_coarse (6 OFE)</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--native);border-top:2px dotted var(--native);height:0"></span>hsb_fine (150 cells)</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--plum)"></span>hsb_rock_cpm (por&times;cpm)</span>
        </div>
        <svg id="svg-drying" class="plot" viewBox="0 0 540 240"></svg>
      </div>
      <div class="chart-box">
        <div class="chart-title">
          <span>Vertical hydrostatic overburden above 100 mm, 2 mm/h pan</span>
          <span class="unit">Layer 0 mobile fraction &middot; hours 0&ndash;24</span>
        </div>
        <div class="legend">
          <span class="leg-item"><span class="leg-swatch" style="background:var(--amber);border-top:2px dashed var(--amber);height:0"></span>Unit gradient (J<sub>z</sub> = 1)</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--rust)"></span>Hydrostatic overburden (J<sub>z</sub> = 1 + &Delta;&psi;/d)</span>
        </div>
        <svg id="svg-vertical" class="plot" viewBox="0 0 540 240"></svg>
      </div>
    </div>
  </section>

  <!-- SECTION 3: TROCH 2003 BENCHMARK -->
  <section class="panel" id="troch">
    <div class="panel-head">
      <div>
        <h2>3. Troch, Paniconi &amp; van Loon (2003) HSB verification</h2>
        <div style="font-size:12.5px;color:var(--muted)"><i>L</i> = 100 m, <i>D</i> = 2 m, <i>k</i> = 1 m/h, <i>f</i> = 0.30, <i>N</i> = 50 cells, impermeable bedrock. Compares kinematic D6 against conservative FVM HSB across uniform, convergent (b), and divergent (e) plan shapes.</div>
      </div>
      <div>
        <button type="button" id="dl-troch">Download troch.csv</button>
      </div>
    </div>

    <div class="controls">
      <label>Scenario:
        <select id="sel-troch-scen">
          <option value="drainage_100pct">Free drainage from 100% saturation (15 d)</option>
          <option value="drainage_20pct">Free drainage from 20% saturation (Troch §3.2, 15 d)</option>
          <option value="recharge_10mm_d">Constant 10 mm/d recharge from dry (40 d)</option>
        </select>
      </label>
      <label>Bedrock slope:
        <select id="sel-troch-slope">
          <option value="5">5% (gentle / strong diffusion)</option>
          <option value="30">30% (steep / gravity dominated)</option>
        </select>
      </label>
    </div>

    <div class="chart-grid">
      <div class="chart-box">
        <div class="chart-title">
          <span>Normalized subsurface outflow <i>Q/A</i></span>
          <span class="unit">mm/d</span>
        </div>
        <div class="legend">
          <span class="leg-item"><span class="leg-swatch" style="background:var(--amber);border-top:2px dashed var(--amber);height:0"></span>Kinematic: uniform / conv / div</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--rust)"></span>HSB: uniform (teal) &middot; conv (indigo) &middot; div (plum)</span>
        </div>
        <svg id="svg-troch-q" class="plot" viewBox="0 0 540 240"></svg>
      </div>
      <div class="chart-box">
        <div class="chart-title">
          <span>Toe relative storage <i>S</i>(toe)/<i>S<sub>c</sub></i></span>
          <span class="unit">fraction [0, 1]</span>
        </div>
        <div class="legend">
          <span class="leg-item"><span class="leg-swatch" style="background:var(--rust)"></span>HSB uniform</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--native)"></span>HSB convergent (b)</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--plum)"></span>HSB divergent (e)</span>
          <span class="leg-item"><span class="leg-swatch" style="background:var(--amber);border-top:2px dashed var(--amber);height:0"></span>Kinematic (dashed)</span>
        </div>
        <svg id="svg-troch-toe" class="plot" viewBox="0 0 540 240"></svg>
      </div>
    </div>

    <div class="table-wrap">
      <table id="tbl-troch">
        <thead>
          <tr>
            <th class="txt">Plan shape</th>
            <th>Final day</th>
            <th>Kin toe <i>S/S<sub>c</sub></i></th>
            <th>HSB toe <i>S/S<sub>c</sub></i></th>
            <th>Kin <i>Q/A</i> (mm/d)</th>
            <th>HSB <i>Q/A</i> (mm/d)</th>
            <th>Kin return (mm)</th>
            <th>HSB return (mm)</th>
            <th>HSB max res (m&sup3;)</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <!-- SECTION 4: CONVERGENCE, STABILITY & PERFORMANCE -->
  <section class="panel" id="numerics">
    <div class="panel-head">
      <div>
        <h2>4. Numerical convergence, unconditional stability &amp; runtime cost</h2>
        <div style="font-size:12.5px;color:var(--muted)">60 m, 5% Melody slope (<code>convergence.csv</code>) and single-threaded release timings (<code>timing.csv</code>).</div>
      </div>
    </div>
    <div class="chart-grid">
      <div class="chart-box">
        <div class="chart-title">
          <span>24 h lateral export across grid &amp; step refinement (including CFL<sub>diff</sub> = 13.3)</span>
          <span class="unit">mm</span>
        </div>
        <div class="table-wrap" style="margin-top:4px">
          <table id="tbl-conv">
            <thead>
              <tr>
                <th>Cells <i>N</i></th>
                <th>Steps/h</th>
                <th>CFL<sub>diff</sub></th>
                <th>CFL<sub>adv</sub></th>
                <th>24 h Lat (mm)</th>
                <th>Rel. err vs ref</th>
                <th>Residual (m&sup3;)</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
      <div class="chart-box">
        <div class="chart-title">
          <span>Isolated soil-kernel runtime (8 substeps/h, active storm)</span>
          <span class="unit">release `-O`, zero inner-loop allocs</span>
        </div>
        <div class="table-wrap" style="margin-top:4px">
          <table id="tbl-timing">
            <thead>
              <tr>
                <th>Columns <i>N</i></th>
                <th>D6 (ns/h)</th>
                <th>HSB (ns/h)</th>
                <th>D6 (ms/yr)</th>
                <th>HSB (ms/yr)</th>
                <th>Overhead</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
        <p style="font-size:12px;color:var(--muted);margin:10px 0 2px">
          In full coupled 1-year Melody release runs (including Green&ndash;Ampt, kinematic surface wave, ET, and Parquet write), total wall time was <b>25&ndash;30 ms/yr</b> for both <code>d6</code> and <code>hsb_semi_implicit</code> (+1&ndash;3 ms/yr on equal-width slopes, +6&ndash;20 ms/yr on variable-width 10-min adaptive slopes).
        </p>
      </div>
    </div>
  </section>

  <!-- SECTION 5: INTEGRATION DEBUGGING AUDIT & LIMITATIONS -->
  <section class="panel" id="debugging">
    <div class="panel-head">
      <div>
        <h2>5. Integration debugging ledger &amp; open tradeoffs</h2>
        <div style="font-size:12.5px;color:var(--muted)">Four coupled edge cases caught by real-deck integration tests and resolved before freezing this report.</div>
      </div>
    </div>
    <div class="bug-grid">
      <div class="bug-card">
        <div class="tag">Fix 1 &middot; Layer rebalancing below field capacity</div>
        <p>On <code>mofe_p11</code> day 183, upstream inflow into an ET-dried layer below <code>guard</code> left <code>5.07e-15 m&sup3;</code>/substep unabsorbed during floor clamping. Solved by pre-transfer column positivity scaling and exact two-pass <code>net_vol</code> rebalancing before a single Kahan add per layer (residual now <code>1.64e-14 m&sup3;</code>).</p>
      </div>
      <div class="bug-card">
        <div class="tag">Fix 2 &middot; Signed backwater L1 audit bound</div>
        <p>On <code>mofe_p11</code> year 2002 day 150, hourly backwater sign reversals produced <code>3.22e-20 m&sup3;</code> distributivity cancellation between <code>(&Sigma; lat<sub>h</sub>)&middot;A</code> and <code>&Sigma;(lat<sub>h</sub>&middot;A)</code>. Updated <code>audit::Ledger</code> to scale the lateral-link bound by L1 hourly magnitude (identical to previous bound when fluxes are nonnegative).</p>
      </div>
      <div class="bug-card">
        <div class="tag">Fix 3 &middot; Rock-outcrop cliff ULP parity</div>
        <p>On converging <code>soil &rarr; soil &rarr; rock</code> (<code>conv_hsb</code> day 55), passing pre-split <code>flux_m3</code> into <code>diverted</code> differed from post-split <code>&Sigma;(side&middot;A)</code> by <code>8.85e-19 m&sup3;</code>. Summing <code>side * area</code> directly into <code>seg_outlet_m3</code> closed rock-outcrop balance identically to D6.</p>
      </div>
      <div class="bug-card">
        <div class="tag">Fix 4 &middot; Restrictive vs. free basal rate</div>
        <p>Using <code>vc / span</code> unconditionally halved basal leakage on partly-wet restrictive beds (<code>delicate-game</code> Dp fell from 0.27 to 0.06 mm/yr). Using <code>(vc / span).max(1/24)</code> restores exact Darcy parity on restrictive beds (<code>0.27</code> vs <code>0.27 mm/yr</code>) while removing the 100&times; throttle on freely draining rocky soils.</p>
      </div>
    </div>

    <div class="callout warn" style="margin-top:14px;margin-bottom:0">
      <b>Open tradeoffs &amp; next qualification gate:</b>
      (1) Faster wet-season toe drainage reduced annual ET by <b>37.7 mm/yr</b> on <code>forest_roads_broad_p1_3yr</code> (729.8 &rarr; 692.0 mm/yr) while leaving ET within &plusmn;0.3 mm/yr on <code>delicate_game</code>, <code>up_pedantry_h5</code>, and <code>p325</code> (and +3.4 mm/yr on <code>mofe_p11</code>).
      (2) On steep uniform rocky slopes (Pe = 150), unscaled rock porosity (<code>por</code> omitting <code>cpm</code>) causes a larger bulk drying delay than missing pressure gradients.
      (3) Production defaults remain unchanged (<code>subsurface_solver = "d6"</code>) pending full Blackwood &amp; Cedar D7 watershed replay.
    </div>
  </section>
</main>

<footer>
  Generated offline by <code>docs/work-packages/20270101_hsb_pressure_gradient/report.py</code> from verified CSV tables.
  Reproduce via <code>bash docs/work-packages/20270101_hsb_pressure_gradient/repeat.sh</code>.
</footer>

<div class="tooltip" id="tooltip"></div>

<script>
const DATA = __DATA_JSON__;

const C = {
  amber: '#ab4606',
  amberLight: '#d98a54',
  teal: '#00745d',
  tealLight: '#4ca593',
  indigo: '#3e54a9',
  plum: '#7d3c6a',
  rule: '#d3dfe1',
  muted: '#49636b',
  ink: '#172f39'
};

const tip = document.getElementById('tooltip');
function showTip(ev, html) {
  tip.innerHTML = html;
  tip.style.display = 'block';
  const x = Math.min(window.innerWidth - 290, ev.clientX + 14);
  const y = Math.max(10, ev.clientY - 12);
  tip.style.left = x + 'px';
  tip.style.top = y + 'px';
}
function hideTip() { tip.style.display = 'none'; }

function downloadCSV(filename, rows) {
  if (!rows.length) return;
  const cols = Object.keys(rows[0]);
  const esc = v => {
    const s = String(v ?? '');
    return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  };
  const csv = [cols.join(','), ...rows.map(r => cols.map(c => esc(r[c])).join(','))].join('\n') + '\n';
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  URL.revokeObjectURL(a.href);
}

// Generic clean SVG line chart with hover dots & common scales
function drawLineChart(svgId, series, opts) {
  const svg = document.getElementById(svgId);
  const W = 540, H = 240;
  const pad = { l: 48, r: 16, t: 12, b: 32 };
  const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;

  const allPts = series.flatMap(s => s.pts);
  const xMin = opts.xMin ?? Math.min(...allPts.map(p => p[0]));
  const xMax = opts.xMax ?? Math.max(...allPts.map(p => p[0]));
  const yMin = opts.yMin ?? 0;
  let yMax = opts.yMax ?? Math.max(1e-6, ...allPts.map(p => p[1])) * 1.08;
  if (yMax <= yMin) yMax = yMin + 1;

  const sx = x => pad.l + ((x - xMin) / Math.max(1e-12, xMax - xMin)) * pw;
  const sy = y => pad.t + ph - ((y - yMin) / Math.max(1e-12, yMax - yMin)) * ph;

  let html = '';
  // Grid lines & Y ticks
  const ny = 4;
  for (let i = 0; i <= ny; i++) {
    const v = yMin + (yMax - yMin) * (i / ny);
    const y = sy(v);
    html += `<line x1="${pad.l}" y1="${y}" x2="${W - pad.r}" y2="${y}" stroke="${C.rule}" stroke-width="1"/>`;
    html += `<text x="${pad.l - 7}" y="${y + 4}" text-anchor="end" font-size="11" fill="${C.muted}">${opts.yFmt ? opts.yFmt(v) : v.toFixed(yMax < 2 ? 2 : 1)}</text>`;
  }
  // X ticks
  const xTicks = opts.xTicks || [xMin, (xMin + xMax) / 2, xMax];
  for (const xv of xTicks) {
    const x = sx(xv);
    html += `<line x1="${x}" y1="${pad.t + ph}" x2="${x}" y2="${pad.t + ph + 4}" stroke="${C.muted}" stroke-width="1"/>`;
    html += `<text x="${x}" y="${H - 12}" text-anchor="middle" font-size="11" fill="${C.muted}">${opts.xFmt ? opts.xFmt(xv) : xv}</text>`;
  }
  if (opts.xLabel) {
    html += `<text x="${pad.l + pw / 2}" y="${H - 1}" text-anchor="middle" font-size="11" fill="${C.muted}">${opts.xLabel}</text>`;
  }
  // Axes
  html += `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${pad.t + ph}" stroke="${C.muted}" stroke-width="1"/>`;
  html += `<line x1="${pad.l}" y1="${pad.t + ph}" x2="${W - pad.r}" y2="${pad.t + ph}" stroke="${C.muted}" stroke-width="1"/>`;

  // Series paths + interactive points
  series.forEach((s, si) => {
    if (!s.pts.length) return;
    const d = s.pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(' ');
    html += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2.2}" ${s.dash ? `stroke-dasharray="${s.dash}"` : ''}/>`;
    s.pts.forEach((p, pi) => {
      html += `<circle cx="${sx(p[0]).toFixed(1)}" cy="${sy(p[1]).toFixed(1)}" r="${s.r || 3.2}" fill="${s.color}" stroke="#fff" stroke-width="1" data-si="${si}" data-pi="${pi}" style="cursor:pointer"/>`;
    });
  });

  svg.innerHTML = html;
  svg.querySelectorAll('circle').forEach(el => {
    el.addEventListener('mouseenter', ev => {
      const s = series[+el.dataset.si];
      const p = s.pts[+el.dataset.pi];
      showTip(ev, `<b>${s.label}</b><br>${opts.xUnit || 'x'} = ${p[0]}<br>Value = ${p[1].toFixed(opts.tipDec ?? 3)} ${opts.yUnit || ''}`);
    });
    el.addEventListener('mouseleave', hideTip);
  });
}

// --- KPIs ---
function renderKPIs() {
  const cs = {};
  DATA.coupled_summary.forEach(r => { cs[r.case + '|' + r.solver] = r; });
  const maxSoil = Math.max(...DATA.coupled_summary.map(r => parseFloat(r.max_soil_res_m3)));
  const t6 = DATA.timing.find(r => r.n_cells === '6' && r.solver === 'hsb_semi_implicit');
  const d6_6 = DATA.timing.find(r => r.n_cells === '6' && r.solver === 'd6_kinematic');
  const c5_d6 = cs['melody_300m_05pct_equal_rest_C5|d6'];
  const c5_hsb = cs['melody_300m_05pct_equal_rest_C5|hsb_semi_implicit'];
  const s60_d6 = cs['melody_60m_05pct_equal_rest_C8|d6'];
  const s60_hsb = cs['melody_60m_05pct_equal_rest_C8|hsb_semi_implicit'];

  const cards = [
    { cls: 'teal', label: 'Coupled release runs', val: '32 / 32 PASS', sub: `5-ledger max soil res ${maxSoil.toExponential(2)} m³` },
    { cls: 'teal', label: '300 m 5% toe TSW (day 8)', val: `${parseFloat(c5_hsb.toe_tsw_d8_mm).toFixed(1)} vs ${parseFloat(c5_d6.toe_tsw_d8_mm).toFixed(1)} mm`, sub: 'HSB drains to FC while D6 stays saturated' },
    { cls: 'teal', label: '60 m 5% Pe=5 storm runoff', val: `${parseFloat(s60_hsb.runoff_14d_mm).toFixed(1)} vs ${parseFloat(s60_d6.runoff_14d_mm).toFixed(1)} mm`, sub: `Lat +${(parseFloat(s60_hsb.lateral_14d_mm)-parseFloat(s60_d6.lateral_14d_mm)).toFixed(1)} mm; toe TSW 7.5 vs 36.3 mm` },
    { cls: '', label: 'Compact 6-OFE HSB cost', val: `${parseFloat(t6.ms_per_year_8760h).toFixed(1)} ms/yr`, sub: `vs ${parseFloat(d6_6.ms_per_year_8760h).toFixed(1)} ms/yr D6; stable at CFL_diff = 13.3` },
  ];
  document.getElementById('kpis').innerHTML = cards.map(k =>
    `<div class="kpi ${k.cls}"><div class="label">${k.label}</div><div class="val">${k.val}</div><div class="sub">${k.sub}</div></div>`
  ).join('');
}

// --- Section 1: Coupled runs ---
const coupledCases = [];
const coupledLabels = {};
DATA.coupled_summary.filter(r => r.group === 'melody_synthetic' && r.solver === 'd6').forEach(r => {
  coupledCases.push(r.case);
  coupledLabels[r.case] = r.label;
});
const selCoupled = document.getElementById('sel-coupled-case');
coupledCases.forEach(c => {
  const o = document.createElement('option');
  o.value = c;
  o.textContent = coupledLabels[c];
  if (c === 'melody_300m_05pct_equal_rest_C5') o.selected = true;
  selCoupled.appendChild(o);
});

function renderCoupledCharts() {
  const cname = selCoupled.value;
  const fkey = document.getElementById('sel-coupled-flux').value;
  const fOpt = document.getElementById('sel-coupled-flux').selectedOptions[0].textContent;
  const d6Rows = DATA.coupled_daily.filter(r => r.case === cname && r.solver === 'd6');
  const hsbRows = DATA.coupled_daily.filter(r => r.case === cname && r.solver === 'hsb_semi_implicit');
  const sD6 = DATA.coupled_summary.find(r => r.case === cname && r.solver === 'd6');
  const sHsb = DATA.coupled_summary.find(r => r.case === cname && r.solver === 'hsb_semi_implicit');

  document.getElementById('coupled-note').innerHTML =
    `<b>${coupledLabels[cname]}:</b> Over days 1&ndash;14, runoff is <b>${sD6.runoff_14d_mm} &rarr; ${sHsb.runoff_14d_mm} mm</b>, ` +
    `lateral export is <b>${sD6.lateral_14d_mm} &rarr; ${sHsb.lateral_14d_mm} mm</b>, deep percolation is <b>${sD6.deep_14d_mm} &rarr; ${sHsb.deep_14d_mm} mm</b>, ` +
    `and day-8 toe top-100 mm water (<code>TSW</code>) is <b>${sD6.toe_tsw_d8_mm} &rarr; ${sHsb.toe_tsw_d8_mm} mm</b> (wall time ${sD6.wall_ms} vs ${sHsb.wall_ms} ms; max soil residual ${sHsb.max_soil_res_m3} m&sup3;).`;

  drawLineChart('svg-coupled-tsw', [
    { label: 'D6 toe TSW', color: C.amber, dash: '6,4', pts: d6Rows.map(r => [+r.day, +r.toe_tsw_mm]) },
    { label: 'HSB toe TSW', color: C.teal, pts: hsbRows.map(r => [+r.day, +r.toe_tsw_mm]) },
    { label: 'D6 mean TSW', color: C.amberLight, dash: '2,3', width: 1.7, r: 2.4, pts: d6Rows.map(r => [+r.day, +r.mean_tsw_mm]) },
    { label: 'HSB mean TSW', color: C.tealLight, dash: '2,3', width: 1.7, r: 2.4, pts: hsbRows.map(r => [+r.day, +r.mean_tsw_mm]) },
  ], { xMin: 1, xMax: 14, xTicks: [1, 3, 5, 7, 9, 11, 14], xLabel: 'Simulation day (wet-up days 2–5, storm day 7)', xUnit: 'Day', yUnit: 'mm', tipDec: 2 });

  document.getElementById('coupled-flux-title').textContent = fOpt;
  document.getElementById('coupled-flux-unit').textContent = fkey === 'mean_sw_mm' ? 'mm · days 1–14' : 'mm/d · days 1–14';
  drawLineChart('svg-coupled-flux', [
    { label: 'Production D6', color: C.amber, dash: '6,4', pts: d6Rows.map(r => [+r.day, +r[fkey]]) },
    { label: 'Candidate HSB', color: C.teal, pts: hsbRows.map(r => [+r.day, +r[fkey]]) },
  ], { xMin: 1, xMax: 14, xTicks: [1, 3, 5, 7, 9, 11, 14], xLabel: 'Simulation day', xUnit: 'Day', yUnit: fkey === 'mean_sw_mm' ? 'mm' : 'mm/d', tipDec: 2 });
}

let activeGroup = 'all';
function renderCoupledTable() {
  const tbody = document.querySelector('#tbl-coupled tbody');
  const pairs = [];
  const seen = new Set();
  DATA.coupled_summary.forEach(r => {
    if (activeGroup !== 'all' && r.group !== activeGroup) return;
    if (seen.has(r.case)) return;
    seen.add(r.case);
    const d6 = DATA.coupled_summary.find(x => x.case === r.case && x.solver === 'd6');
    const hsb = DATA.coupled_summary.find(x => x.case === r.case && x.solver === 'hsb_semi_implicit');
    pairs.push([d6, hsb]);
  });
  tbody.innerHTML = pairs.map(([d6, hsb]) => {
    const isForest = d6.group === 'forest_diagnostic';
    const tswStr = isForest
      ? `${parseFloat(d6.toe_tsw_d14_mm).toFixed(2)} / ${parseFloat(hsb.toe_tsw_d14_mm).toFixed(2)} (Sep)`
      : `${parseFloat(d6.toe_tsw_d6_mm).toFixed(1)} / ${parseFloat(hsb.toe_tsw_d6_mm).toFixed(1)} (d6)`;
    const qD = parseFloat(d6.runoff_14d_mm), qH = parseFloat(hsb.runoff_14d_mm);
    const lD = parseFloat(d6.lateral_14d_mm), lH = parseFloat(hsb.lateral_14d_mm);
    return `<tr>
      <td class="txt"><b>${d6.label}</b><br><span style="font-size:11px;color:var(--muted)">${isForest ? 'Annual mean (mm/yr)' : 'Days 1–14 total (mm)'}</span></td>
      <td>${d6.ofes} / ${d6.years}</td>
      <td>${qD.toFixed(2)}</td>
      <td class="${qH < qD - 0.1 ? 'delta-pos' : ''}">${qH.toFixed(2)}</td>
      <td>${lD.toFixed(2)}</td>
      <td class="${lH > lD + 1 ? 'delta-pos' : ''}">${lH.toFixed(2)}</td>
      <td>${parseFloat(d6.deep_14d_mm).toFixed(2)}</td>
      <td>${parseFloat(hsb.deep_14d_mm).toFixed(2)}</td>
      <td>${tswStr}</td>
      <td>${d6.wall_ms} / ${hsb.wall_ms}</td>
      <td>${hsb.max_soil_res_m3}</td>
    </tr>`;
  }).join('');
}

selCoupled.addEventListener('change', renderCoupledCharts);
document.getElementById('sel-coupled-flux').addEventListener('change', renderCoupledCharts);
document.querySelectorAll('[data-group]').forEach(btn => {
  btn.addEventListener('click', () => {
    activeGroup = btn.dataset.group;
    document.querySelectorAll('[data-group]').forEach(b => b.classList.toggle('active', b === btn));
    renderCoupledTable();
  });
});

// --- Section 2: Mechanism isolation ---
const dryCases = [...new Set(DATA.drying.map(r => r.case))];
const dryLabels = {
  '300m_30pct_equal_restrictive': '300 m, 30% slope, equal width, restrictive (Pe=150)',
  '300m_30pct_equal_free': '300 m, 30% slope, equal width, freely draining base',
  '300m_05pct_equal_restrictive': '300 m, 5% slope, equal width, restrictive (Pe=25)',
  '300m_05pct_converging_restrictive': '300 m, 5% slope, converging 150→50 m, restrictive',
  '300m_30pct_shallow_downhill': '300 m, 30% slope, shallow downhill 900→600→300 mm',
  '60m_05pct_equal_restrictive': '60 m, 5% slope, equal width, restrictive (Pe=5)',
};
const selDry = document.getElementById('sel-dry-case');
dryCases.forEach(c => {
  const o = document.createElement('option');
  o.value = c;
  o.textContent = dryLabels[c] || c;
  if (c === '60m_05pct_equal_restrictive') o.selected = true;
  selDry.appendChild(o);
});

function renderDrying() {
  const c = selDry.value;
  const m = document.getElementById('sel-dry-metric').value;
  const mLabel = document.getElementById('sel-dry-metric').selectedOptions[0].textContent;
  document.getElementById('dry-chart-title').textContent = mLabel;

  const armMeta = [
    { key: 'd6_kinematic', label: 'd6_kinematic', color: C.amber, dash: '6,4' },
    { key: 'd6_basal_fix', label: 'd6_basal_fix', color: C.amberLight, width: 1.8 },
    { key: 'hsb_coarse', label: 'hsb_coarse (6 OFE)', color: C.teal, width: 2.5 },
    { key: 'hsb_fine', label: 'hsb_fine (150 cells)', color: C.indigo, dash: '2,3', width: 2.0 },
    { key: 'hsb_rock_cpm', label: 'hsb_rock_cpm (por×cpm)', color: C.plum, width: 2.0 },
  ];
  const initVal = m === 'cum_lateral_mm' ? 0 : 1;
  const series = armMeta.map(a => {
    const rows = DATA.drying.filter(r => r.case === c && r.arm === a.key);
    return { ...a, pts: [[0, initVal], ...rows.map(r => [+r.hour, +r[m]])] };
  });
  drawLineChart('svg-drying', series, {
    xMin: 0, xMax: 72, xTicks: [0, 4, 12, 24, 48, 72], xLabel: 'Hours after saturation',
    xUnit: 'Hour', yUnit: m === 'cum_lateral_mm' ? 'mm' : 'frac',
    yMax: m === 'cum_lateral_mm' ? undefined : 1.05, tipDec: 3
  });
}

function renderVertical() {
  const uRows = DATA.vertical.filter(r => r.mode === 'unit_gradient');
  const hRows = DATA.vertical.filter(r => r.mode === 'hydrostatic_overburden');
  drawLineChart('svg-vertical', [
    { label: 'Unit gradient (Jz = 1)', color: C.amber, dash: '6,4', pts: [[0, 1], ...uRows.map(r => [+r.hour, +r.l0_frac])] },
    { label: 'Hydrostatic overburden', color: C.teal, pts: [[0, 1], ...hRows.map(r => [+r.hour, +r.l0_frac])] },
  ], { xMin: 0, xMax: 24, xTicks: [0, 2, 4, 8, 12, 24], xLabel: 'Hours after saturation', xUnit: 'Hour', yUnit: 'frac', yMax: 1.05, tipDec: 3 });
}

selDry.addEventListener('change', renderDrying);
document.getElementById('sel-dry-metric').addEventListener('change', renderDrying);

// --- Section 3: Troch 2003 ---
function renderTroch() {
  const scen = document.getElementById('sel-troch-scen').value;
  const slope = document.getElementById('sel-troch-slope').value;
  const shapes = [
    { key: 'uniform', label: 'Uniform', color: C.teal },
    { key: 'convergent_b', label: 'Convergent (b)', color: C.indigo },
    { key: 'divergent_e', label: 'Divergent (e)', color: C.plum },
  ];
  const sub = DATA.troch.filter(r => r.scenario === scen && r.slope_pct === slope);
  const maxDay = Math.max(...sub.map(r => +r.day));
  const xTicks = maxDay === 40 ? [1, 5, 15, 40] : [1, 2, 3, 5, 10, 15];

  const qSeries = [];
  const toeSeries = [];
  shapes.forEach(sh => {
    const kRows = sub.filter(r => r.shape === sh.key && r.solver === 'kinematic');
    const hRows = sub.filter(r => r.shape === sh.key && r.solver === 'hsb');
    qSeries.push({ label: `Kin ${sh.label}`, color: C.amber, dash: '5,4', width: 1.7, r: 2.5, pts: kRows.map(r => [+r.day, +r.outflow_mm_d]) });
    qSeries.push({ label: `HSB ${sh.label}`, color: sh.color, width: 2.3, pts: hRows.map(r => [+r.day, +r.outflow_mm_d]) });
    toeSeries.push({ label: `Kin ${sh.label}`, color: C.amber, dash: '5,4', width: 1.7, r: 2.5, pts: kRows.map(r => [+r.day, +r.rel_storage_toe]) });
    toeSeries.push({ label: `HSB ${sh.label}`, color: sh.color, width: 2.3, pts: hRows.map(r => [+r.day, +r.rel_storage_toe]) });
  });

  drawLineChart('svg-troch-q', qSeries, { xMin: 1, xMax: maxDay, xTicks, xLabel: 'Day', xUnit: 'Day', yUnit: 'mm/d', tipDec: 2 });
  drawLineChart('svg-troch-toe', toeSeries, { xMin: 1, xMax: maxDay, xTicks, xLabel: 'Day', xUnit: 'Day', yUnit: 'S/Sc', yMax: 1.05, tipDec: 3 });

  const tbody = document.querySelector('#tbl-troch tbody');
  tbody.innerHTML = shapes.map(sh => {
    const k = sub.find(r => r.shape === sh.key && r.solver === 'kinematic' && +r.day === maxDay);
    const h = sub.find(r => r.shape === sh.key && r.solver === 'hsb' && +r.day === maxDay);
    return `<tr>
      <td class="txt"><b>${sh.label}</b></td>
      <td>${maxDay}</td>
      <td>${(+k.rel_storage_toe).toFixed(3)}</td>
      <td class="delta-pos">${(+h.rel_storage_toe).toFixed(3)}</td>
      <td>${(+k.outflow_mm_d).toFixed(2)}</td>
      <td>${(+h.outflow_mm_d).toFixed(2)}</td>
      <td>${(+k.cum_return_mm).toFixed(1)}</td>
      <td class="${+h.cum_return_mm < +k.cum_return_mm - 1 ? 'delta-pos' : ''}">${(+h.cum_return_mm).toFixed(1)}</td>
      <td>${h.residual_m3}</td>
    </tr>`;
  }).join('');
}

document.getElementById('sel-troch-scen').addEventListener('change', renderTroch);
document.getElementById('sel-troch-slope').addEventListener('change', renderTroch);

// --- Section 4: Convergence & timing tables ---
function renderNumerics() {
  const ref = DATA.convergence.find(r => r.n_cells === '240' && r.steps_per_h === '16');
  const refLat = parseFloat(ref.cum_lateral_24h_mm);
  document.querySelector('#tbl-conv tbody').innerHTML = DATA.convergence.map(r => {
    const err = ((parseFloat(r.cum_lateral_24h_mm) - refLat) / refLat * 100);
    const hi = parseFloat(r.cfl_diff) > 1.0 ? ' style="font-weight:650;color:var(--rust)"' : '';
    return `<tr>
      <td>${r.n_cells}</td>
      <td>${r.steps_per_h}</td>
      <td${hi}>${parseFloat(r.cfl_diff).toFixed(2)}</td>
      <td>${parseFloat(r.cfl_adv).toFixed(3)}</td>
      <td>${parseFloat(r.cum_lateral_24h_mm).toFixed(2)}</td>
      <td>${err >= 0 ? '+' : ''}${err.toFixed(2)}%</td>
      <td>${r.residual_m3}</td>
    </tr>`;
  }).join('');

  const ns = [...new Set(DATA.timing.map(r => r.n_cells))];
  document.querySelector('#tbl-timing tbody').innerHTML = ns.map(n => {
    const d6 = DATA.timing.find(r => r.n_cells === n && r.solver === 'd6_kinematic');
    const h = DATA.timing.find(r => r.n_cells === n && r.solver === 'hsb_semi_implicit');
    const ratio = parseFloat(h.ns_per_hour) / parseFloat(d6.ns_per_hour);
    return `<tr>
      <td><b>${n}</b></td>
      <td>${Math.round(+d6.ns_per_hour).toLocaleString()}</td>
      <td>${Math.round(+h.ns_per_hour).toLocaleString()}</td>
      <td>${(+d6.ms_per_year_8760h).toFixed(1)}</td>
      <td>${(+h.ms_per_year_8760h).toFixed(1)}</td>
      <td>${ratio.toFixed(2)}&times;</td>
    </tr>`;
  }).join('');
}

// Downloads
document.getElementById('dl-coupled-daily').addEventListener('click', () => {
  const c = selCoupled.value;
  downloadCSV(`${c}_daily.csv`, DATA.coupled_daily.filter(r => r.case === c));
});
document.getElementById('dl-coupled-summary').addEventListener('click', () => downloadCSV('coupled_summary.csv', DATA.coupled_summary));
document.getElementById('dl-drying').addEventListener('click', () => downloadCSV('drying.csv', DATA.drying));
document.getElementById('dl-troch').addEventListener('click', () => downloadCSV('troch.csv', DATA.troch));

renderKPIs();
renderCoupledCharts();
renderCoupledTable();
renderDrying();
renderVertical();
renderTroch();
renderNumerics();
</script>
</body>
</html>
"""


def main() -> None:
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    payload = {
        "coupled_summary": load_csv(d / "coupled_summary.csv"),
        "coupled_daily": load_csv(d / "coupled_daily.csv"),
        "drying": load_csv(d / "drying.csv"),
        "troch": load_csv(d / "troch.csv"),
        "vertical": load_csv(d / "vertical.csv"),
        "convergence": load_csv(d / "convergence.csv"),
        "timing": load_csv(d / "timing.csv"),
    }
    html = TEMPLATE.replace("__DATA_JSON__", json.dumps(payload, separators=(",", ":")))
    out = d / "hsb-pressure-gradient.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote standalone interactive report to {out} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
