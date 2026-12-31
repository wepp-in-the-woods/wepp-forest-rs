# Which soil layers supply lateral flow, and how fast does it move?

27 December 2026 UTC · [Hourly snowpack](../package.md) · [Experiment plan](plan.md) · [Receiver and segmentation study](../lateral/README.md) · [Reproduction](#reproduction)

**Neither withdrawal order nor immediate transfer explains Cedar’s missing October flood.** On 26–27 October 1994, the sampled hillslopes received 266.63 mm of liquid. All four treatments delivered about 2.08 mm to channels. Changing the layer supplying that water can substantially change the path it takes. The experiments also show why a one-hour delay at every boundary would make a poor travel-time model.

## What we changed

The [control](../lateral/README.md) uses partial bottom cells, the prepared water limits, existing pore volume and a same-layer receiver. A deeper withdrawal enters the last available layer. It is already experimental. We crossed two more changes in a [scratch build](build.py) of Rust 69ba651b.

| [Treatment](arms.rs) | Withdrawal | True lateral inflow enters |
| --- | --- | --- |
| same | First eligible layers, top down | Same hour |
| share | In proportion to layer transmissivity | Same hour |
| wait | Top down | Next hour |
| both | In proportion to layer transmissivity | Next hour |

1. The [donor](../../../../src/continuous/soil.rs) computes one column demand. On ice-free hours an eligible layer contributes its lateral conductivity times thickness times the fraction of storage filled between the drainage threshold and the upper limit, bounded to 0–1. The bottom is eligible. Higher layers require full liquid storage in the layer immediately below. For a fixed state, [share](draw.rs.in) preserves total demand and eligibility, caps each contribution by available liquid and allocates residual demand in the original order. Each treatment evolves its own subsequent stocks.
2. Wait stores only true lateral withdrawals by layer. It releases them before percolation in the following hour, including across midnight and year end. A parcel can cross one internal boundary per hour. The terminal OFE still exports directly. The experiment leaves surface returns on their original clock. An hour per boundary tests processing order. It has no measured relationship to travel distance.

## A matched test of the support condition

Use a uniform 80 m plane at 20% gradient with two wet 200 mm layers and 32.4 mm/h horizontal conductivity. Hold the penultimate layer full. Vary the bottom stock by one representable step in either direction around saturation. [Both precisions](support.csv) give these hourly withdrawals in mm.

| Bottom stock | Total | Top-down upper / bottom | Shared upper / bottom |
| --- | ---: | ---: | ---: |
| Just below saturation | 0.01589 | 0 / 0.01589 | 0 / 0.01589 |
| At saturation | 0.03177 | 0.03177 / 0 | 0.01589 / 0.01589 |
| Just above saturation | 0.03177 | 0.03177 / 0 | 0.01589 / 0.01589 |

The discontinuity comes from eligibility. Changing the withdrawal order leaves it intact. At saturation the upper layer alone supplies the entire top-down draw even though the two layers contribute equally to transmissivity. This matters when the next OFE receives water at the withdrawal depth.

## What limits the October response?

[Reconstructed transfers](draws.csv) sum hourly draws over all sampled OFEs and divide by total sampled area. Internal crossings count each time water moves. Terminal lateral export counts only the final link. The four event days are ice-free. Values below use distributed **same**, in mm.

| Date | All withdrawals | From first 200 mm | From bottom | Reassigned at fixed stocks | Terminal lateral | Terminal if support were always available¹ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cedar 26 Oct 1994 | 0.271 | 0.007 | 0.071 | 0.141 | 0.133 | 2.190 |
| Cedar 27 Oct 1994 | 0.783 | 0.130 | 0.137 | 0.357 | 0.410 | 3.036 |
| Cedar 25 Nov 1999 | 7.321 | 4.389 | 0.003 | 5.273 | 3.900 | 6.488 |
| Blackwood 1 Jan 1997 | 91.883 | 85.845 | 4.290 | 75.571 | 27.533 | 27.812 |

¹ This additional diagnostic recomputes demand at each recorded hourly stock with the support condition removed. All other limits remain. The next hour starts from the original trace, so the sum can reuse water. It is neither a coupled forecast nor an upper bound on the response of a different model.

On 27 October, supported layers accounted for just 20.1% of Cedar’s area-weighted potential transmissivity summed over the day. There were 120 changes in support status between consecutive hours for layers above threshold at the later hour. The corresponding fraction at Blackwood on 1 January was 99.3%. The support condition clearly separates the events. Even granting support everywhere at the recorded states produced only 5.23 mm of terminal lateral demand over both October days.

The [independent calculation](diagnostics.py) reconstructs post-redistribution stocks by adding draws and surface spill to the reported remaining liquid. It integrates the slope files and evaluates the gradient factor as slope divided by the square root of one plus slope squared. The largest hourly difference from the reported lateral withdrawal was 0.00000157 mm. Using the reported column total, independent layer allocation differed by at most 5.21 × 10⁻¹⁵ mm. Reassigned volume is half the sum of absolute differences between the recorded and shared withdrawal vectors at the same state.

## Flood response and compensating changes

[Daily accounts](events.csv) report surface plus lateral plus baseflow delivered to channels over the sampled area, in mm. No channels were routed here.

| Day | Same | Share | Wait | Both |
| --- | ---: | ---: | ---: | ---: |
| Cedar 26 Oct 1994 | 0.913 | 0.913 | 0.913 | 0.913 |
| Cedar 27 Oct 1994 | 1.164 | 1.163 | 1.164 | 1.163 |
| Cedar 25 Nov 1999 | 30.064 | 30.081 | 30.023 | 30.039 |
| Blackwood 1 Jan 1997 | 228.106 | 229.366 | 227.395 | 228.700 |

On 1 January at Blackwood, share reduced withdrawals from the first 200 mm from 85.84 to 20.32 mm and raised bottom withdrawals from 4.29 to 51.65 mm. Surface export rose by 1.65 mm while terminal lateral export fell by 0.39 mm. The fall in total delivery under wait partly offset the increase under share. The paired standard changes in daily delivery were +1.90, −0.90 and +1.02 mm for share, wait and both. The [earlier routed control](../recharge/README.md#what-separates-the-basins) already overshot the gauge. No treatment resolves the flood risk associated with reduced soil depth.

In [50 observed windows per basin](peaks.csv), Cedar validation and Blackwood all-season, only distributed wait moved a peak relative to same. For the window centered 2 December 2012, Blackwood’s maximum moved from 30 November to 1 December. [Shifts](shifts.csv) use the historical N5 archive instead. [ASO means](flights.csv) over 1,340 sampled cells changed by less than 0.000001 mm SWE at every close. The 9 April 2022 deficit remains, 61.21 mm simulated versus 239.80 mm observed.

[Complete years](windows.csv) cover 1995–2002 at Cedar and 1982–2025 at Blackwood. Both versus same changed annual ET by +0.004 and −0.020 mm, summer delivery by −0.049 and −0.014 mm and October–November delivery by +0.138 and +0.021 mm. Full-history changes in delivery were +0.33 and +1.51 mm. The largest daily changes were 16.210 → 14.853 mm at Cedar on 17 January 1997 and 17.781 → 18.741 mm at Blackwood on 9 March 1986. [All paired contrasts](effects.csv) and [seasonal masks](seasons.csv) retain separate treatment comparisons.

## One pulse and a fixed slope

The [isolated pulse](pulse.rs) uses an 80 m by 1 m slope, one active bottom layer, no other losses and no rain. Start every bottom at its drainage threshold and add 0.08 m³ to the first OFE. This is 1 mm over the whole slope. Compare 1, 2, 4 and 10 equal segments. In this linear case the fraction released each hour, r, is proportional to the inverse of segment length. The [independent solution](impulse.py) is the probability of at least n successes in h trials for the delayed chain, with n segments and h elapsed hours. Same-hour forwarding gives the chain n − 1 more trials. Thus the delay shifts the response by exactly n − 1 hours. Segmentation also changes the shape of the response.

| OFEs | Distributed median exit hour, same | Median hour, wait | Fraction out by day 30, same |
| ---: | ---: | ---: | ---: |
| 1 | 1,515 | 1,515 | 28.08% |
| 2 | 1,833 | 1,834 | 14.19% |
| 4 | 2,003 | 2,006 | 4.53% |
| 10 | 2,104 | 2,113 | 0.23% |

The [distributed pulse](pulse.csv) matched the analytic cumulative fraction within 9.14 × 10⁻¹⁰ at the sampled times, with a maximum water discrepancy of 1.72 × 10⁻¹³ m³. The long residence times describe this constructed bottom layer. They are not storm travel times. With ten OFEs, introducing a nine-hour delay is small beside the 589-hour median change from splitting the slope itself.

The [full uniform histories](uniform.csv) repeat the prior 80 m by 160 m Cedar plane with real weather and all vertical processes active. Distributed means in mm/year over 1982–2002 show the partitioning effect.

| OFEs and treatment | Surface | Lateral | Baseflow | Total | ET |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 same | 322.51 | 1,618.84 | 413.43 | 2,354.78 | 977.71 |
| 10 same | 255.30 | 1,768.55 | 378.52 | 2,402.37 | 927.38 |
| 10 share | 293.66 | 1,730.12 | 378.55 | 2,402.33 | 927.43 |
| 10 wait | 246.94 | 1,776.85 | 378.57 | 2,402.37 | 927.45 |
| 10 both | 284.11 | 1,739.60 | 378.61 | 2,402.32 | 927.50 |

At ten OFEs share increased surface runoff by 38.35 mm/year in distributed and 8.91 in standard. The annual totals barely changed. No tested substitution removes the approximately 50 mm/year ET decline between one and ten OFEs. That decline warrants tracing root uptake and the depth distribution of summer water across the uniform slope.

## Standard-mode numerical finding

At [hour 11,773](precision.csv) on the single-OFE pulse, the standard column held 0.04061859846115112 m above the dry reserve. The drainage threshold was 0.0406145304441452 m. A positive draw of 1.86153548 × 10⁻⁹ m was smaller than half the spacing between adjacent single-precision stocks, 3.72529030 × 10⁻⁹ m. The routine exported water and left the same stored value. Subsequent isolated steps repeated the export. After 17,520 hours the standard control exported 100.66% of the initial pulse and still held 0.000325 m³. The combined discrepancy was 0.000854 m³, equivalent to 0.0107 mm over the 80 m² slope.

A [bounded reproducer](stock.rs) on unmodified Rust soil code at 69ba651b, identical in this file to 76ea16ec, recovered the same one-step behavior. The distributed stock fell to 0.0406185965996158 m. This test isolates the drainage routine. A continuously forced profile also undergoes percolation, uptake and new inputs. We have not established the frequency or cumulative effect in the two watersheds or verified a native Fortran discrepancy. Keep a numerical repair separate from the donor choice. Do not add a tuned minimum flow.

## Verification and next decision

The [panel](replay_panel.py) reused the archived same-layer runs. Three new treatments, two modes and 75 hillslopes gave 450 histories. Cedar covers 44 hills and 75 OFEs from 1980–2003, Blackwood 31 hills and 103 OFEs from 1980–2025. Keep the original N5 Both meteorology, calibration, active frost, corrected percolation, prepared retention, H–P zero offset, smoothed temperatures, single-layer snow and albedo 0.50, including Blackwood precipitation ×1.20. All 84 wait passes without an internal link were byte-identical to same. All eight new uniform control passes matched their archives. The [history table](history.csv) uses active as the reference for same and same as the reference for the three substitutions.

The first scratch ledger included held water in the soil balance and missed it in the whole-hill inventory. On Cedar D-wait hill 441, 1 January 1980, the four links held 0.2213588894 m³, matching the rejected residual. We included it in both inventories and restarted. The original runtime checks passed. Peak distributed hill and soil residuals were 2.94 × 10⁻¹⁰ and 8.29 × 10⁻¹¹ m³. The greatest local snow and fast-water reporting discrepancies were 0.00137 and 0.00000518 mm.

[Transit checks](transit.csv) cover each day and link, including year boundaries. The maximum opening plus sent minus received minus closing discrepancy was 2.28 × 10⁻¹² m³ or less. Distributed wait ended with 0.087 mm still in transit at Cedar and 0.445 mm at Blackwood. The separate reported land remainder includes this inventory change and still lacks some mobile surface and thaw stores. No queue was emptied into the outlet to close a year.

**Recommendation.** Retain the existing production controls. Check whether water accumulates above a low-conductivity horizon while the soil below is still unsaturated. Test effective connected soil thickness and summer water access using independent soil moisture, rooting and ET evidence. Track the vertical profile and uptake on the uniform slope before interpreting the OFE-count effect. Quantify the small standard-mode debits in forced histories separately. Hold any change to saturation support, routing, sediment or calibration for review.

## Reproduction

Start from the [previous lateral workspace](../lateral/README.md#reproduction) and the original N5 inputs. The prior model directory must contain the instrumented sources. The following commands use the [project Python environment](../../../python.md), Cargo and scratch outside the checkout. They run the [crossed panel](arms.rs), [uniform slopes](uniform.py), [pulse tests](pulse.sh), [stock check](stock.sh) and [matched comparisons](contrasts.py).

```sh
set -eu
g=docs/work-packages/20261226_hourly_snowpack/donor
sp=docs/work-packages/20261223_blackwood_snow/spatial
archive=/home/workdir/blackwood.snowpack.1000/n5
previous=/workdir/scratch/forest-link.074jg3
black=/wc1/runs/gr/graceful-ratification
work=$(mktemp -d /workdir/scratch/forest-donor.XXXXXX)
py=.venv/bin/python
sha256sum --quiet -c "$sp/aso.sha256"
(cd "$black" && sha256sum --quiet -c -) < "$sp/terrain.sha256"
mkdir "$work/model"
for item in Cargo.toml Cargo.lock src examples third_party; do cp -R "$previous/model/$item" "$work/model/"; done
"$py" -B "$g/build.py" "$work/model"
sh "$g/pulse.sh" "$work"
sh "$g/stock.sh" "$work"
"$py" -B "$g/impulse.py" "$work" "$work"
"$py" -B "$g/uniform.py" "$previous" "$work"
"$py" -B "$g/replay_panel.py" "$archive" "$previous" "$work" 42
"$py" -B "$g/diagnostics.py" "$previous" "$work" "$work"
uv run --offline --locked --isolated --group analysis --group geo python -B "$g/contrasts.py" "$black" "$work" "$work"
for file in "$g"/*.csv; do cmp "$file" "$work/$(basename "$file")"; done
```
