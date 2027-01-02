# Cedar Creek Watershed Evaluation · `hsb_semi_implicit` Prototype

2 January 2027 · Branch `feature/hsb-pressure-gradient-prototype` (off `198559ce`) · [Interactive HTML report](cedar-hsb.html) · [Parent HSB work package](../package.md) · [D7b Cedar baseline](../../20261227_subsurface_hydrology/d7b/factorial/README.md) · [Work packages](../../README.md)

**Decision: Retain `subsurface_solver = "d6"` as the production default and keep `hsb_semi_implicit` opt-in.** Across all 864 Cedar Creek hillslopes (1,904 OFEs, 19.258 km²) and 371 channel reaches over 24 years (1980–2003), `hsb_semi_implicit` closed every five-ledger mass balance (`4.71 × 10⁻¹⁰ m³`) at modest total CPU cost (`+17.8%` end-to-end) and shifted **113.6 mm/yr** out of forced saturation-excess surface return into lateral (`+62.8 mm/yr`) and deep (`+50.9 mm/yr`) drainage. However, it **does not resolve Cedar's autumn flood deficit**: all 23 October–November flood peaks declined slightly (`−48.3% → −51.4%` aggregate ±1d bias; 27 Oct 1994 `1.66 → 1.00 m³/s` vs `22.12` obs; 25 Nov 1999 `12.88 → 11.74 m³/s` vs `42.76` obs).

## Experiment Configuration & Hardware

| Parameter / Component | Specification |
| --- | --- |
| Input deck & digest | D7b Cedar Control A (`map/runs`, rsynced from `forest:/workdir/scratch/forest-d7b-83519a07/map/runs`, SHA-256 `bf91df743cbaf4584337ebdd82bd842e27b040ab2c5308b2250a64815c35b24e`) |
| Domain & period | 864 hillslopes, 1,904 OFEs, 371 reaches, 19.258 km² hillslope area (USGS 14139700 gauge 20.54 km²); 1980–2003 (8,766 days; 1980–1981 spin-up; 7,942 scored days `1982-01-01` to `2003-09-29`, 304 estimated; complete years 1982–2002 for budgets) |
| Hillslope geometry | **Equal-width (rectangular)** hillslopes (`97.5` `.slp` format, single width per hillslope; **not** `stage4b` WBT variable-width `G2` terrain) |
| Anisotropy & bedrock | Layer anisotropy **10.0** (4,330 applicable layers) / **1.0** (3,095 isotropic/deeper layers) across 7,425 layers; mapped bedrock `kslast` × **0.25**; `bfcoeff = 0.12 / day` (`gwcoeff.txt`) |
| Physics & forcing | `distributed_hydrology = true`, `water_balance = "hourly"`, `harder_pomeroy_hourly` + `single_layer_hourly` pack (`rst = -2.0`, `newsnw = 100`, `albedo = 0.5`), frost enabled, `Kcb = 0.80`, gridMET precip ×1.00 |
| Controlled contrast | `subsurface_solver = "d6"` (default) vs `subsurface_solver = "hsb_semi_implicit"` on `p1.run.toml`–`p864.run.toml`; identical `pw0.run.toml` routing |
| Binary & host | `wepp-forest-rs` release build (`feature/hsb-pressure-gradient-prototype` off `198559ce`); **both** Matched `d6` Control and Candidate `hsb` ran locally on **Apple M4** (10 cores, 9 workers; `--threads 1` per hillslope, `--threads 9 --pass-memory-mib 4096` watershed). Archived D7b `forest` reference (`ae3db413`, pre-stage-4c optimizations): `32,849.3 s` hill CPU + `1,699.9 s` route CPU = `34,549.2 s` total CPU. |

## Primary Daily Skill (USGS 14139700 · 7,942 days, 1982–2003-09-29)

Both `d6` and `hsb` ran on the identical rsynced D7b Control A deck (`bf91df743cbaf458…`, mapped bedrock K ×0.25, anisotropy 10, `bfcoeff = 0.12`, hourly Harder–Pomeroy + single-layer pack, Kcb 0.80) using the same release binary.

| Model | NSE | KGE | Joint | r | α | Volume bias | RMSE (m³/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Matched `d6` control (`198559ce`) | 0.5658 | 0.7507 | 0.6582 | 0.7667 | 0.9145 | +2.03% | 1.527 |
| Candidate `hsb_semi_implicit` | 0.5627 | 0.7385 | 0.6506 | 0.7618 | 0.8940 | +2.05% | 1.532 |
| Archived D7b A (`map`, `ae3db413`) | 0.5659 | 0.7507 | 0.6583 | 0.7668 | 0.9144 | +2.03% | 1.527 |
| Archived D7b C (`half`, K ×0.125) | 0.5838 | 0.7833 | 0.6835 | 0.7861 | 0.9705 | +1.84% | 1.495 |
| Archived D7b G (`both`, K ×0.125, A=25) | 0.6285 | 0.7723 | 0.7004 | 0.7988 | 0.8951 | +1.83% | 1.412 |

Paired-year 10,000-resample bootstrap (`hsb − d6`, 1982–2003): $\Delta\text{Joint} = -0.0076$ (95% CI `[−0.0124, −0.0021]`), $\Delta\text{NSE} = -0.0031$ (`[−0.0082, +0.0019]`), $\Delta\text{KGE} = -0.0122$ (`[−0.0168, −0.0057]`). See [fit.csv](fit.csv) and [uncertainty.csv](uncertainty.csv).

## Autumn Flood Events (23 Fixed Oct–Nov Centers)

| Diagnostic | Observed | Matched `d6` | `hsb_semi_implicit` |
| --- | ---: | ---: | ---: |
| 27 October 1994 daily peak (m³/s) | 22.12 | 1.66 | 1.00 |
| 27 October 1994 7-day runoff / liquid (mm) | 181.2 / 307.9 | 25.2 (soil +274.5) | 20.8 (soil +278.9) |
| 25 November 1999 daily peak (m³/s) | 42.76 | 12.88 | 11.74 |
| 25 November 1999 7-day runoff / liquid (mm) | 375.3 / 351.5 | 137.8 (soil +208.4) | 131.7 (soil +214.6) |
| 23 Oct–Nov aggregate ±1d peak bias | — | −48.3% | −51.4% |
| 23 Oct–Nov 7-day volume bias | — | −44.5% | −46.2% |
| 23 Oct–Nov missed peaks (<50% obs) | — | 12 / 23 | 14 / 23 |
| All 100 floods ±1d peak / 3d tail bias | — | −18.3% / −28.4% | −21.2% / −28.1% |
| 284 dry Aug–Sep weeks median Q (m³/s) | 0.272 | 0.499 | 0.506 |

### Physical Attribution

1. **Pre-storm drying from overburden deep percolation:** Vertical hydrostatic overburden ($J_z > 1$) pushes an extra `+50.9 mm/yr` through Cedar's permeable mapped bedrock (`+92.4 mm/yr` on `K = 0.10–0.25 mm/h` hills), lowering September basin soil storage by `−13.8 mm` (`446.6 → 432.8 mm`) and opening every Oct–Nov storm `1.3–13.7 mm` drier (`−12.3 mm` before 27 Oct 1994).
2. **Surface-to-subsurface routing shift on gentle toes:** On low-Péclet slopes (`0–15%`, 267 hills), HSB's toe seepage face (`h = 0`) eliminates `−284.7 mm/yr` of saturation-excess surface return into `+205.7 mm/yr` lateral flow and `+82.2 mm/yr` deep drainage, cutting surface runoff in all 23 autumn floods (`−8.1 mm` on 25 Nov 1999; `−12.6 mm` on 11 Nov 1995) and drawing down winter toe top-100 mm `TSW` by `−2.1` to `−2.3 mm`.
3. **Root storage bottleneck (`778 mm` drainable pore bucket):** Across Cedar's 1,904 OFEs (7,425 soil layers, mean rock `56.9%`, median `67.5%`, `66.3%` above `50%` rock), `ProfileDepth = 1,588.6 mm`, `FCStore = 236.6 mm`, and `ProfilePorosityCap = 1,014.7 mm` (`778.1 mm` drainable space above FC) because `soil.rs` omits `cpm` on `por` while applying it to `fc`/`wp`. Entering 27 Oct 1994 with `668–680 mm` of empty pore space, both `d6` and `hsb` absorb 89–91% of the 308 mm storm regardless of lateral drainage physics.

## Annual Water Balance (1982–2002) & Compute Cost

| Metric | Matched `d6` | `hsb_semi_implicit` | Delta |
| --- | ---: | ---: | ---: |
| ET (mm/yr) | 688.7 | 688.6 | −0.1 |
| Surface return (mm/yr) | 1,059.2 | 945.7 | −113.6 |
| Lateral subsurface (mm/yr) | 1,431.5 | 1,494.2 | +62.8 |
| Deep percolation / baseflow (mm/yr) | 514.3 (17.1%) | 565.2 (18.8%) | +50.9 |
| September soil water (mm) | 446.6 | 432.8 | −13.8 |
| Max 5-ledger daily peak (m³) | 4.714 × 10⁻¹⁰ | 4.714 × 10⁻¹⁰ | 0 |
| Channel 24-yr solver residual (m³) | +8.95 | −2.35 | — |
| Hillslope CPU (864 hills, 24 yr) | 3,168.9 s | 3,979.9 s | +25.6% |
| Watershed routing CPU (371 reaches) | 909.8 s | 825.3 s | −9.3% |
| End-to-end total CPU | 4,078.7 s | 4,805.2 s | +17.8% |

## Files & Reproduction

- [cedar-hsb.html](cedar-hsb.html) — Self-contained offline interactive report (built by [report.py](report.py)).
- [run.py](run.py), [analyze.py](analyze.py), [verify.py](verify.py), [repeat.sh](repeat.sh) — Replay, reduction, and verification scripts.
- Evidence tables: [fit.csv](fit.csv), [uncertainty.csv](uncertainty.csv), [budget.csv](budget.csv), [cycle.csv](cycle.csv), [dry.csv](dry.csv), [events.csv](events.csv), [floods.csv](floods.csv), [storm_windows.csv](storm_windows.csv), [hills.csv](hills.csv), [closure.csv](closure.csv), [daily.csv](daily.csv).
