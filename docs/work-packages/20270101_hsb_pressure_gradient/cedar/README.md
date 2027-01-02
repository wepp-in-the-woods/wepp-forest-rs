# Cedar Creek 2×2 Evaluation · `hsb_semi_implicit` × Rock-Fragment Porosity (`cpm`)

2 January 2027 · Branch `feature/hsb-pressure-gradient-prototype` (off `198559ce`) · [Interactive HTML report](cedar-hsb.html) · [Parent HSB work package](../package.md) · [Blackwood G2 report](../blackwood/blackwood-g2-hsb.html) · [D7b Cedar baseline](../../20261227_subsurface_hydrology/d7b/factorial/README.md)

**Closeout decision & headline finding (`rock_fragment_porosity = true` adopted as default; `hsb_semi_implicit` opt-in pending Blackwood tuning & general multi-metric assessment):** On Cedar's unscaled pore bucket (`1,014.7 mm`), HSB slightly softened an already under-variable hydrograph (`ΔJoint = −0.0076`). Once `rock_fragment_porosity = true` scales `ul` by `cpm` (`1,014.7 → 578.0 mm`), daily correlation jumps `0.7667 → 0.8110`, and **`hsb_cpm` beats every other matched arm on both NSE (`0.5808`) and KGE (`0.7897`, Joint `0.6852`)**, delivering a statistically significant HSB improvement over `d6_cpm` (`ΔJoint = +0.0071`, 95% CI `[+0.0035, +0.0107]`). Aggregate 100-flood peak bias moves from `−18.3%` to **`+0.39%`**, and the 23 October–November autumn floods improve from `−48.3%` to **`−12.4%`** (25 Nov 1999: `12.88 → 34.22 m³/s` vs `42.76` obs).

## Experiment Configuration & Hardware

| Parameter / Component | Specification |
| --- | --- |
| Input deck & digest | D7b Cedar Control A (`map/runs`, SHA-256 `bf91df743cbaf4584337ebdd82bd842e27b040ab2c5308b2250a64815c35b24e`) |
| Domain & period | 864 equal-width (rectangular) hillslopes, 1,904 OFEs, 371 reaches, 19.258 km²; 1980–2003 (7,942 scored days `1982-01-01` to `2003-09-29`, 304 estimated; complete years 1982–2002 for budgets) |
| Soil & subsurface | Anisotropy **10.0** (4,330 layers) / **1.0** (3,095 layers); mapped bedrock `kslast × 0.25`; `bfcoeff = 0.12 / day`; `Kcb = 0.80`; hourly Harder–Pomeroy + single-layer pack + frost |
| 2×2 Controlled arms | `subsurface_solver ∈ {"d6", "hsb_semi_implicit"}` × `rock_fragment_porosity ∈ {false, true}` on `p1.run.toml`–`p864.run.toml`; identical `pw0.run.toml` routing |
| Binary & host | All 4 matched arms ran locally on **Apple M4** (10 cores, 9 workers) on the identical release binary (`feature/hsb-pressure-gradient-prototype` off `198559ce`). Archived `forest` D7b Control A (`ae3db413`): `32,849.3 s` hill + `1,699.9 s` route CPU. |

## Primary Daily Skill (USGS 14139700 · 7,942 days, 1982–2003-09-29)

| Model | NSE | KGE | Joint | r | α | Volume bias | RMSE (m³/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `d6` (unscaled, Apple M4) | 0.5658 | 0.7507 | 0.6582 | 0.7667 | 0.9145 | +2.03% | 1.527 |
| `hsb` (unscaled, Apple M4) | 0.5627 | 0.7385 | 0.6506 | 0.7618 | 0.8940 | +2.05% | 1.532 |
| `d6_cpm` (rock porosity, Apple M4) | 0.5726 | 0.7837 | 0.6782 | 0.8105 | 1.1000 | +2.99% | 1.515 |
| **`hsb_cpm` (HSB + rock porosity, Apple M4)** | **0.5808** | **0.7897** | **0.6852** | **0.8110** | 1.0871 | +3.04% | **1.500** |
| Archived D7b C (`half`, K ×0.125, `forest`) | 0.5838 | 0.7833 | 0.6835 | 0.7861 | 0.9705 | +1.84% | 1.495 |
| Archived D7b G (`both`, K ×0.125, A=25, `forest`) | 0.6285 | 0.7723 | 0.7004 | 0.7988 | 0.8951 | +1.83% | 1.412 |

Paired-year 10,000-resample bootstrap (`1982–2003`):
- `hsb − d6`: $\Delta\text{Joint} = -0.0076$ (`[−0.0124, −0.0021]`)
- `hsb_cpm − d6_cpm`: **$\Delta\text{Joint} = +0.0071$ (`[+0.0035, +0.0107]`)**, $\Delta\text{NSE} = +0.0082$, $\Delta\text{KGE} = +0.0060$
- `hsb_cpm − d6`: $\Delta\text{Joint} = +0.0270$ (`[−0.0219, +0.0791]`)

## Autumn Floods, Water Balance & Tradeoffs

| Diagnostic | Observed | `d6` | `hsb` | `d6_cpm` | `hsb_cpm` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ProfilePorosityCap` (mm) | — | 1,014.7 | 1,014.7 | 578.0 | 578.0 |
| All 100 floods ±1d peak / 3d tail bias | — | −18.3% / −28.4% | −21.2% / −28.1% | +2.3% / −18.0% | **+0.4% / −16.9%** |
| 23 Oct–Nov floods ±1d peak / 7d vol | — | −48.3% / −44.5% | −51.4% / −46.2% | −11.0% / −14.8% | **−12.4% / −15.2%** |
| 15 November floods ±1d peak (missed) | — | −39.3% (5) | −42.6% (7) | +7.5% (1) | **+6.2% (1)** |
| 25 Nov 1999 peak (m³/s) / 7d (mm) | 42.76 / 375.3 | 12.88 / 137.8 | 11.74 / 131.7 | 34.30 / 299.5 | **34.22 / 299.4** |
| 27 Oct 1994 peak (m³/s) / 7d (mm) | 22.12 / 181.2 | 1.66 / 25.2 | 1.00 / 20.8 | 2.21 / 30.8 | 1.35 / 25.6 |
| Annual ET (mm/yr, 1982–2002) | — | 688.7 | 688.6 | 652.0 | 650.5 |
| Annual Surface / Lateral / Deep (mm/yr) | — | 1059 / 1431 / 514 | 946 / 1494 / 565 | 1206 / 1369 / 456 | 1091 / 1442 / 499 |
| 284 dry Aug–Sep weeks median Q (m³/s) | 0.272 | 0.499 | 0.506 | 0.197 | 0.184 |
| Max 5-ledger daily peak (m³) | — | 4.71×10⁻¹⁰ | 4.71×10⁻¹⁰ | 4.77×10⁻¹⁰ | 5.00×10⁻¹⁰ |
| Total Apple M4 CPU (hills + route) | — | 4,078.7 s | 4,805.2 s | 3,615.1 s | 4,898.0 s |

**Tradeoffs & remaining gap:** Scaling `ul` by `cpm` cuts Cedar's dry-week low-flow median below observed (`0.499 → 0.184` vs `0.272 m³/s`), lowers ET by `−38.2 mm/yr` (volume bias `+2.03% → +3.04%`), and still leaves dry early-October floods (27 Oct 1994 opening at `202 mm` vs `578 mm` cap) heavily underpredicted (`1.35` vs `22.12 m³/s`), confirming that rapid dry-opening runoff requires a separate bypass/infiltration mechanism beyond bulk pore capacity.
