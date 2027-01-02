# Blackwood Creek Variable-Width MOFE (`G2`) · 2×2 Factorial (`HSB` × `rock_fragment_porosity`)

2 January 2027 · Branch `feature/hsb-pressure-gradient-prototype` (off `198559ce`) · [Interactive HTML report](blackwood-g2-hsb.html) · [Parent HSB work package](../package.md) · [Cedar Creek 2×2 report](../cedar/cedar-hsb.html) · [Stage 4c variable-width package](../../20261231_wbt_variable_width_mofe/package.md)

**Decision: `rock_fragment_porosity = true` is adopted as the production default; `subsurface_solver = "hsb_semi_implicit"` remains opt-in pending Blackwood tuning and a general multi-metric / process-level assessment not tied to NSE alone.** Leaving `por`/`ul` unscaled by `cpm` (`rock_fragment_porosity = false`) is a third-order simulacrum that hides ~169 mm of phantom pore space inside solid rock fragments on Blackwood, accidentally compensating for shallow 30–50 cm mapped soil depth and inflating daily NSE for the wrong physical reason. Chasing NSE alone is how `rock_fragment_porosity` was previously rejected and can be blind to compensatory mechanisms. Across all **4 × 601 = 2,404 variable-width converging hillslope runs (4,454 OFEs, 26.58 km²) and 4 × 315 GW8 channel reaches over 46 years (1980–2025)**, every arm closed all five hillslope ledgers (`max_balance ≤ 4.84 × 10⁻¹⁰ m³`), reach balances, and basin balances on Apple M4.

Under physical rock-corrected porosity (`rock_fragment_porosity = true`), **`g2_hsb_cpm` beats `g2_d6_cpm` by `+0.0717` NSE and `+0.0476` Joint** (95% CI `[+0.0223, +0.0793]`), cuts rock-induced overland runoff nearly in half (`561.4 → 291.0 mm/yr`), cuts hillslope erosion by `−33.7%`, improves top-20 daily flood volume/recession (`±1d −24.9% → −4.9%`, `7d −17.0% → +2.4%`, `3d tail −17.0% → +4.1%`), and supplies physically consistent perched water-table height $h(s,t)$ and hollow pore pressures for shallow landslide susceptibility. Blackwood's remaining winter peak overshoot (`233.8 mm` shallow solum cap + GW8 basal spill) should be addressed directly through regolith depth and GW8 coupling rather than phantom rock pores.

## Experiment Configuration & Hardware

| Parameter / Component | Specification |
| --- | --- |
| Hillslope deck | Stage 4c variable-width MOFE Blackwood `g2/1..601` rsynced from `forest:/workdir/scratch/blackwood-stage4c-20261231/g2` (601 hills, 4,454 OFEs, 26.58 km², 46 years 1980–2025, 16,802 days) |
| Hillslope geometry | **Variable-width converging/diverging WBT MOFE (`G2`)** (`2023.3` `.slp`); triggers adaptive 10-min soil exchange; 238 strong-convergence hills (`W_toe/W_max ≤ 0.4`, 12.63 km²) |
| Soils & anisotropy | R13 `wepp-forest-soil-v2` `.soil.yaml` with exposed rock outcrops (`rock_area_fraction`) and mapped bedrock `k_bed` (0.0018 to 1.8 mm/h); layer anisotropy **25.0** / **1.0** |
| 2×2 factors (TOML keys) | `subsurface_solver ∈ {"d6", "hsb_semi_implicit"}` × `rock_fragment_porosity ∈ {false, true}` (`cpm` scales `ul` and lateral air-entry `threshold` without double-scaling `wp`, `fc`, initialization, or Green–Ampt) |
| Watershed network | GW8 `wepp-forest-watershed-runfile-v3` (`pw0.run.toml` + `pw0.channel.toml`, 315 reaches, outlet 916, HBP 3.0 recharge sidecar, 100 mm shallow aquifer with 30-day recession + overflow spill, hourly snowpack `rst = -1.5`) |
| Binary, bugfixes & host | `wepp-forest-rs` release build (`feature/hsb-pressure-gradient-prototype` off `198559ce`) + `kahan_add` nonnegativity guard (`d6.rs`, hill 152) + subnormal Wave-1 `qin == 0` guard (`erosion/timed/distributed.rs`, hill 130). **All 4 arms** ran locally on **Apple M4** (10 cores, 9 workers). |

## Primary 2×2 Daily Skill (USGS 10336660 · 16,802 days, 1980–2025)

| Model | Cap (mm) | NSE | KGE | Joint | r | α | Vol bias | RMSE (m³/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Matched `g2_d6` (Apple M4) | 402.4 | **0.7645** | **0.7858** | **0.7752** | 0.8778 | 0.8931 | +13.97% | 0.907 |
| `g2_hsb` (Apple M4) | 402.4 | 0.7097 | 0.7689 | 0.7393 | 0.8519 | 0.9402 | +16.70% | 1.007 |
| `g2_d6_cpm` (Apple M4) | 233.8 | 0.5976 | 0.7438 | 0.6707 | 0.8302 | 1.1220 | +14.81% | 1.186 |
| `g2_hsb_cpm` (Apple M4) | 233.8 | 0.6693 | 0.7673 | 0.7183 | 0.8497 | 1.0610 | +16.70% | 1.075 |
| Archived R13 Rect `C` (`forest`) | 402.4 | 0.7578 | 0.7842 | 0.7710 | 0.8746 | 0.9025 | +14.61% | 0.920 |
| Native `wepp_260430` | — | 0.5422 | 0.7671 | 0.6547 | 0.7688 | 0.9894 | −2.62% | 1.265 |

Paired-year bootstrap (46 years, 10,000 resamples):
- `g2_hsb − g2_d6`: $\Delta\text{Joint} = -0.0359$ (`[−0.0586, −0.0152]`), $\Delta\text{NSE} = -0.0548$
- `g2_d6_cpm − g2_d6`: $\Delta\text{Joint} = -0.1045$ (`[−0.1786, −0.0465]`), $\Delta\text{NSE} = -0.1669$
- `g2_hsb_cpm − g2_d6`: $\Delta\text{Joint} = -0.0569$ (`[−0.1053, −0.0161]`), $\Delta\text{NSE} = -0.0953$
- **`g2_hsb_cpm − g2_d6_cpm`**: **$\Delta\text{Joint} = +0.0476$ (`[+0.0223, +0.0793]`), $\Delta\text{NSE} = +0.0717$, $\Delta\text{KGE} = +0.0235$**

## Annual Water Budget & Dry-Week Low Flows (1980–2025, mm/yr)

| Arm | Cap | Outlet | ET | Surface | Lateral | Bottom | GW8 Spill | Mean Soil | Dry 1,604w Q (m³/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| USGS Obs | — | 1,200.2 | — | — | — | — | — | — | 0.0555 |
| `g2_d6` | 402.4 | 1,367.9 | 464.3 | 384.3 | 251.8 | 732.6 | 210.6 | 102.9 | 0.0846 |
| `g2_hsb` | 402.4 | 1,400.7 | 432.9 | 231.5 | 223.9 | 946.2 | 434.6 | 84.8 | 0.0601 |
| `g2_d6_cpm` | 233.8 | 1,377.9 | 456.2 | 561.4 | 272.6 | 544.4 | 138.3 | 88.3 | 0.0458 |
| `g2_hsb_cpm` | 233.8 | 1,400.6 | 433.8 | 291.0 | 212.8 | 897.7 | 407.7 | 76.0 | 0.0476 |

## Key Physical Tradeoffs

1. **Five iconic 30-minute storms (peak m³/s & 48-h volume Mm³):**
   - **Jan 1997** (obs `82.5` / `9.71 Mm³`): `g2_d6` `143.2` (`8.51`) · `g2_hsb` **`128.1`** (`7.23`, best RMSE `40.4`) · `g2_d6_cpm` `179.6` (`10.20`) · `g2_hsb_cpm` `179.2` (`10.19`)
   - **Dec 2005** (obs `63.9` / `3.91 Mm³`): `g2_d6` `142.5` (`3.17`) · `g2_hsb` **`87.7`** (`2.58`, best RMSE `29.6`) · `g2_d6_cpm` `183.9` (`3.76`) · `g2_hsb_cpm` `148.6` (`3.52`)
   - **Jan 2017** (obs `47.2` / `3.11 Mm³`): `g2_d6` `71.3` (`1.62`) · `g2_hsb` **`49.2`** (`1.21`, best RMSE `18.8`) · `g2_d6_cpm` `130.8` (`2.65`) · `g2_hsb_cpm` `98.3` (`2.09`)
   - **Apr 2018** (obs `32.2` / `2.17 Mm³`): `g2_d6` `26.4` (`1.22`) · `g2_hsb` **`24.6`** (`1.48`, best RMSE `10.2`) · `g2_d6_cpm` `87.9` (`2.05`) · `g2_hsb_cpm` `48.7` (`1.75`)
   - **Oct 2021** (obs `18.1` / `0.85 Mm³`): `g2_d6` `18.5` (`1.00`) · `g2_hsb` **`18.3`** (`1.03`, best RMSE `7.66`) · `g2_d6_cpm` `67.1` (`2.36`) · `g2_hsb_cpm` `39.3` (`1.79`)
   - Under `rock_fragment_porosity = true`, 48-h storm volumes move closer to observed on 4 of 5 storms, and `g2_hsb_cpm` beats `g2_d6_cpm` RMSE on all 5/5 storms, but the thin `234 mm` soil profile forces excessive overland flash peaks.
2. **Top-20 daily flood pools & sediment:**
   - Across all top-20 floods, `g2_hsb_cpm` reduces ±1d peak bias from `−24.9% → −4.9%`, 7-day volume `−17.0% → +2.4%`, and 3-day tail `−17.0% → +4.1%` (with `0` missed spring floods and best spring Week MAE `2.05 m³/s`), while Nov–Dec peaks overshoot (`+70.8%` `d6_cpm`, `+47.3%` `hsb_cpm`).
   - 46-year hillslope sediment supply jumps `+137%` under `g2_d6_cpm` (`48,950 → 116,074 t`) and is cut back `−33.7%` by `g2_hsb_cpm` (`77,002 t`); unscaled `g2_hsb` produces `34,996 t` (`−28.5%`).
3. **Closure & compute cost (Apple M4, 9 workers):**
   - `g2_d6`: `max_balance = 4.47e-10 m³`, `8,583 s` total CPU (`7,018` hills + `1,564` route)
   - `g2_hsb`: `max_balance = 4.44e-10 m³`, `10,620 s` total CPU (`9,097` hills + `1,522` route)
   - `g2_d6_cpm`: `max_balance = 3.99e-10 m³`, `7,952 s` total CPU (`6,432` hills + `1,520` route)
   - `g2_hsb_cpm`: `max_balance = 4.84e-10 m³`, `10,070 s` total CPU (`8,629` hills + `1,441` route)

## Files & Reproduction

- [blackwood-g2-hsb.html](blackwood-g2-hsb.html) — Self-contained offline 2×2 interactive report (built by [report.py](report.py)).
- [run.py](run.py), [analyze.py](analyze.py), [verify.py](verify.py), [repeat.sh](repeat.sh) — Replay, reduction, and verification scripts.
- Evidence CSVs: [fit.csv](fit.csv), [uncertainty.csv](uncertainty.csv), [budget.csv](budget.csv), [cycle.csv](cycle.csv), [dry.csv](dry.csv), [events.csv](events.csv), [floods.csv](floods.csv), [subdaily.csv](subdaily.csv), [storms_30m.csv](storms_30m.csv), [storm_windows.csv](storm_windows.csv), [sediment.csv](sediment.csv), [hills.csv](hills.csv), [closure.csv](closure.csv), [daily.csv](daily.csv).
