# Blackwood lateral flow and soil anisotropy

[Interactive comparison](lateral.html) · [Outlet scores](scores.csv) · [Hillslope water](water.csv) · [Earlier anisotropy study](../../20261214_anisotropy/package.md)

The historical lateral withdrawal error helped 260430 match the gauge. Restoring that single rule in a scratch standard Rust build closes **25.6% of the April–July NSE gap**. Raising the inherited conductivity ratio from 10 to 25 in the affected horizons closes **23.4%** with the corrected code. These are separate comparisons against the same control. They cannot be added.

**The response carries over to distributed S7.** In D25, April–July daily squared error fell in 36 of 44 years and the seasonal center moved earlier in 43. The seven-day volume deficit for the 20 largest spring events shrank from 44.31% to 42.08%. The November–December NSE fell from 0.4924 to 0.4847. Retain the corrected code and the original inputs for the historical comparison. Revisit anisotropy during calibration alongside the surface fraction. This experiment does not select a new default.

See the [Coweeta column tests](coweeta.md) for an independent check against Boll et al. (2015). At fixed 200 mm receiving depth and 1 mm/h soil input, moving one internal boundary shifted first lateral drainage from hour 70 to hour 307. Both Rust modes showed the effect. The published onset and drainage volumes remain unresolved.

The [full hourly percolation experiment](availability/README.md) now follows the same histories at both anisotropy settings. The [H572 trace](availability/event.md) separates the prior day's wetting from the May 19 pulse. Both Rust modes now use the [corrected hourly limit](availability/adoption.md). The timing improvement in spring comes with lower daily flow on major winter floods.

## Discharge results

All 16,071 days enter the full-record scores. The spring scores cover 5,368 days. Lag is the mean across 44 years of the difference in discharge-weighted mean day within April–July. Positive means later than the gauge.

| Run | Full NSE | Full KGE | Spring NSE | Spring KGE | Spring lag, days |
|---|---:|---:|---:|---:|---:|
| F · 260430 | 0.5775 | 0.5923 | 0.4889 | 0.6161 | 3.78 |
| S · Standard | 0.5230 | 0.5629 | 0.3693 | 0.5796 | 6.42 |
| D · Distributed | 0.5227 | 0.5614 | 0.3623 | 0.5765 | 6.55 |
| U · Uniform soil entry | 0.5275 | 0.5531 | 0.3725 | 0.5803 | 6.40 |
| B · Historical donors | 0.5351 | 0.5702 | 0.3999 | 0.5917 | 5.83 |
| UB · Both | 0.5361 | 0.5606 | 0.4026 | 0.5923 | 5.79 |
| K1 · Standard, ratio 1 | 0.5085 | 0.5295 | 0.3204 | 0.5399 | 7.71 |
| K25 · Standard, ratio 25 | 0.5351 | 0.5773 | 0.3972 | 0.5976 | 5.87 |
| D25 · Distributed, ratio 25 | 0.5352 | 0.5760 | 0.3919 | 0.5952 | 5.97 |

The [annual comparisons](years.csv) show that K25 moved the spring center earlier in 43 years and reduced spring squared error in 36. Excluding historical peak flags and USGS estimates leaves 5,226 spring days. NSE still improves from 0.3946 to 0.4227. Removing October 2021 from the full record leaves the improvement intact. November–December NSE fell from 0.4857 to 0.4772.

Nearly three quarters of the spring squared-error improvement in K25 comes in April–May. With the same 565.95 mm of liquid, K25 increased April–May lateral delivery by 34.98 mm and reduced surface delivery by 26.89 mm relative to S. Soil gain fell by 7.39 mm and atmospheric ET by 0.69 mm. Total delivery rose 8.06 mm to 280.44 mm, still short of the 295.61 mm delivered by F. B reached a similar 279.29 mm with **82.42 mm surface delivery**, compared with **54.12 mm** in K25. Similar discharge scores can hide a large shift in the water available to drive erosion.

On [May 19, 2005](outlet-event.csv) K25 raised mean daily flow from 6.865 to 7.680 m³/s against 16.707 observed. On January 1, 1997 it lowered flow from 28.372 to 27.276 m³/s against 56.634 observed. For the 20 largest observed spring events, seven-day volume bias improved from −43.86% to −41.69%. The largest 20 events across all months still had a −61.14% volume bias in K25. These are original-weather comparisons. The earlier precipitation and temperature fits used different forcing.

[Event scores](floods.csv) and [individual windows](events.csv) use the S8 ranking by observed daily discharge, at least seven days apart. Select event centers within the stated months, then use the complete daily record for the maximum daily mean within one day and the centered seven-day volume. Percent bias uses the ratio of sums. No instantaneous peaks enter these scores.

**Implication for S9.** Uniform entry barely improved spring daily NSE but changed subdaily peaks substantially. On October 16, 2016 the [routed peak](peak-examples.csv) dropped from 130.77 to 27.52 m³/s under U. Under B it was 127.88 and under K25 it was 131.83. On January 1, 1997, U reduced the peak from 82.51 to 47.02 m³/s and worsened the low daily mean. Keep the clock fixed in routing tests. Spreading water before it arrives can damp a peak without improving the representation of the storm.

## What changed in the soil

**260430 can keep a deep layer draining by taking the water out of a shallower layer.** The total water budget still balances. The layer profile changes, which changes the next hour's drainage and subsequent root uptake. This is [Forest defect 077, corrected upstream](https://github.com/wepp-in-the-woods/wepp-forest/commit/adac8996a6384dfd2a3f421870d41e504868d8fd). Both Rust modes already apply the correction. Preserve it.

In hourly balance the anisotropy ratio multiplies vertical saturated conductivity when forming lateral conductivity. The model weights the horizons contributing to a computational layer by thickness. The [drainage calculation](../../../../src/continuous/soil.rs) depends on the wet thickness, transmissivity, slope and available excess. A contributing layer must exceed its drainage threshold and either be the bottom layer or have a saturated layer immediately below. Changing conductivity also changes future saturation and which layers participate.

The unmodified native executable demonstrates the problem on **H417, OFE 1, May 19, 2005, hour 1**. In `dac3c950:src/watbal_hourly.for` the calculation of supply checks support but the subsequent top-down withdrawal omits that check. Only the fourth layer had support. The first two layers supplied the entire 3.768 mm flux.

| Layer | Before debit, mm | After debit, mm | Water / capacity in layer below, mm | Debit, mm |
|---|---:|---:|---:|---:|
| 1 | 9.972 | 8.977 | 21.032 / 54.837 | 0.995 |
| 2 | 21.032 | 18.259 | 16.888 / 103.471 | 2.772 |
| 3 | 16.888 | 16.888 | 84.689 / 103.471 | 0 |
| 4 | 84.689 | 84.689 | Bottom | 0 |

Over 24 hours [the native trace](native417.csv) shows that excluded layers supplied 84.934 of 95.035 mm on OFE 1 and 27.915 of 171.875 mm on OFE 2. Each OFE covers half the hill. Count only OFE 2 at the outlet and divide its volume by the **whole** area. That gives 85.94 mm. The full-history standard Rust result is 48.50 mm. The native and Rust histories already differ before this storm. H417 OFE 1 entered with 144.97 versus 200.78 mm of soil water and received 76.39 versus 68.82 mm of liquid. The paired tests below distinguish the effect of the rule from the accumulated difference.

## Two different comparisons

Start all histories in January 1980 using the original [spring study](../spring/README.md) controls for `graceful-ratification`. Each watershed run includes 601 hillslopes, 2,335 OFEs, 315 channels with corrected widths and outlet 916. Keep original weather, Kcb 0.95, hourly soil water, Forest resistance, n = 0.040, MC4 at 600 s and all sediment laws. Score 1982–2025 against USGS 10336660 using daily volume divided by 86,400 s. No holdout or fitting.

| Key | Complete histories |
|---|---|
| F | Archived WEPP Forest 260430, including its historical winter clock and known defects |
| S, D | Standard and distributed Rust with the corrected winter clock and donors |
| U | Standard Rust spreading positive local daily infiltration (FIN) across 24 hours, as in WATBAL_HOURLY lines 471–478 |
| B | Standard Rust using the historical withdrawal rule only, preserving the checks used to compute supply |
| UB | Both substitutions in standard Rust. All other Rust changes including winter timing remain active. |
| K1, K25 | Unmodified standard Rust with the original 10:1 horizons changed to 1:1 or 25:1 |
| D25 | Unmodified distributed Rust with the same soil inputs as K25 |

**Local tests** instead branch from each S soil column on May 19. The opening layers, interception, daily infiltration and actual upstream inputs are held fixed for U, B and UB. R distributes incoming lateral water evenly. Z removes it. Both retain upstream return flow. Each test resets the column and evaporation state before continuing with the real S update. The local tests leave the next receiver's inputs unchanged, so their totals describe separate responses at the 601 toes. Only complete histories propagate changes.

### Hourly evidence at fixed state

For single-OFE H90 the opening soil stock was 156.929 mm and FIN was 55.616 mm. S posted zero in hour 1. U posted 2.317 mm. The first layer joined the bottom layer in hour 1 under U and in hour 13 under S. The participating thickness rose from 200 to 300 mm. Under S it dropped back to 200 mm in hour 19.

| H90 local test | Lateral, mm | Surface return, mm | Net soil ET, mm | Closing soil, mm |
|---|---:|---:|---:|---:|
| S | 38.036 | 14.326 | 0.439 | 159.744 |
| U | 50.859 | 0 | 0.439 | 161.247 |
| B | 53.600 | 0 | 0.439 | 158.506 |
| UB | 56.101 | 0 | 0.439 | 156.005 |

Across all OFEs, U changed the set of contributing layers on 1,117 columns. B took water from excluded layers on 1,176 columns. Summed across the toes, local lateral discharge increased from 244,798 m³ in S by 19,008 m³ in U, 28,405 m³ in B and 37,083 m³ in UB. Changing incoming lateral timing alone added 1,657 m³ in R. Removing incoming lateral water reduced it by 33,668 m³ in Z. The responses interact.

[Hourly examples](examples.csv) give depths in metres, incoming water in m³, area in m² and a participating layer mask with layer 1 in the low bit. [Daily examples](example-days.csv) include closing stocks after uptake. See also [first changed hour](first-change.csv), [positions](positions.csv) and [matched totals](matched.csv). The net soil ET term subtracts water supplied by interception including carried water. It can be negative when stored water enters the soil. Total atmospheric ET on this date was about 1.37 mm in all models.

### Where the May 19 water went

| Complete history | Opening soil, mm | Liquid, mm | Lateral, mm | Surface, mm | Total delivery, mm | Soil gain, mm |
|---|---:|---:|---:|---:|---:|---:|
| F | 393.13 | 52.89 | 12.37 | 15.75 | 28.15 | 24.25 |
| S | 387.21 | 51.31 | 9.21 | 13.76 | 23.00 | 26.94 |
| D | 386.56 | 51.31 | 9.19 | 12.02 | 21.24 | 28.15 |
| U | 391.98 | 51.31 | 10.60 | 12.79 | 23.42 | 26.52 |
| B | 381.73 | 51.31 | 10.91 | 13.62 | 24.57 | 25.37 |
| UB | 383.70 | 51.31 | 11.60 | 12.61 | 24.25 | 25.69 |
| K1 | 405.36 | 51.31 | 2.51 | 19.72 | 22.27 | 27.68 |
| K25 | 378.19 | 51.31 | 15.14 | 10.78 | 25.95 | 23.99 |
| D25 | 377.35 | 51.31 | 15.01 | 9.51 | 24.56 | 24.99 |

Total delivery includes small baseflow contributions. Depths use 26.579 km². The [independent daily water rows](groups.csv) show a lateral gap of 84,030 m³ between F and S. Single-OFE hills explain 33,866 m³ of it. No inter-OFE transfer is possible on those hills.

From S to D, lateral export fell just 531 m³ and surface export fell 46,235 m³. The additional water retained during the day was **32,178 m³ in soil, 13,624 m³ on the surface and 964 m³ in transit**. The last two stocks explain the 0.55 mm remainder in the original spring comparison. This accounts for the change on this date. It does not imply a permanent loss.

For each Rust mode [the checks](checks.csv) cover 41,616 hourly lateral links, all toe volumes and daily soil stocks. Maximum lateral mismatch was 0.000310 m³ in S and zero in D. The largest S return mismatch was 0.000273 m³. In S, 24 negative FIN values totaled 4,361.68 m³ and were funded by arriving return to within 0.00002 m³ in aggregate. No negative hourly soil input occurred. Maximum soil mismatch was 0.000332 mm. In D, [surface and transit balances](surface.csv) close separately within 6 × 10⁻¹¹ m³ per OFE. Surface receives upstream intake plus local return. Upstream export less intake equals the change in transit.

## The inherited conductivity ratios

The [earlier sensitivity study](../../20261214_anisotropy/package.md) found that raising all ratios from 1 to 10 added 1,045.865 mm/year of lateral export on the McMinnville road and just 47.276 mm/year at Dayton. At Dayton, deeper horizons controlled most of the response. The old tuning belongs to the dynamics used during calibration.

Here, 6,901 version 7778 soil horizons have ratio 10 and 3,085 have ratio 1. Of the 601 hills, 194 have only 10, 403 are mixed and four have only 1. Vary only the 10 group in the fourth horizon field. Leave the existing 1 group, the profile footer and all channel soils unchanged.

The [five-hill study](panel.csv) has 120 histories crossing four models with six settings. H417 and H90 have the largest positive F minus S lateral volumes on May 19 among multiple and single OFE hills respectively. H72 and H341 have the largest opposite differences. H7 is a layered control. These selections illustrate mechanisms and cannot estimate their prevalence.

| H417 lateral depth | F | S | D | B |
|---|---:|---:|---:|---:|
| May 19, original ratio 10 | 85.94 | 48.50 | 48.15 | 79.64 |
| May 19, ratio 25 | 87.31 | 67.39 | 64.78 | 64.71 |

On H417, raising the ratio produced opposite event responses in B and S. Mean annual S lateral depth only rose from 1,200.22 to 1,204.72 mm. On H341 S already exceeded F on May 19 and raising the ratio increased the gap. All 20 original-ratio controls reproduced their corresponding complete daily pass arrays exactly.

## Evidence and checks

[Run checks](runs.csv) include the warm-up years, model and routed history digests, water and sediment budget residuals. The [hillslope inventory](hills.csv) records the soil and pass hashes and May 19 volumes for each new run. [Monthly means](months.csv) and [period totals](water.csv) use the full hillslope area. [Daily contrasts](contrasts.csv) include the largest absolute changes and cumulative differences in both outlet discharge and lateral delivery. The self-contained HTML downloads all models for the selected dates.

## Reproduction

Use the [existing spring archives](../spring/README.md#reproduction) on forest. F is the April 30 build at `dac3c950`. Native daily PASS fields have five significant digits and WAT depths typically have two decimals in mm. The native layer trace samples the binary's single-precision stocks directly. S and D use the same release executable at `535a3bf2`. Rust source is unchanged through `82b081a8`, the base for all scratch builds. Rust histories use HBP and Parquet. Published tables retain up to 12 significant digits, and the HTML rounds plotted hillslope depths to six decimal places. The archived scratch directory is `/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration/lateral`.

Run manually from the Rust repository in fresh scratch space with the project Python environment. The replay script regenerates the hillslope passes before each route. The instrumented build stops after all OFEs on May 19. Run GDB with the original executable and a matching source directory to resolve the line numbers. Its SHA-256 is `3b2fdd2b7a9e264b84f1e7b161dfb0730d49d3cb652218139efeb3ba17d7a160`.

```bash
set -eu
p=.venv/bin/python
d=docs/work-packages/20261223_blackwood_diagnosis
lp="$d/lateral"
cal=/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration
w="$cal/spring"
l=$(mktemp -d "$cal/lateral.XXXXXXXX")
out="$l/results"
native=/workdir/wepp-forest/release/wepp_260430_hill
mkdir -p "$out" "$l/native/output"
for m in U B UB trace; do
    "$p" -B "$lp/build.py" "$l" "$m"
done
for m in U B UB; do
    "$p" -B "$d/spring/replay.py" "$cal/final/p100_t0" "$l/$m/full" standard --workers 13 --threads 13
done
for k in 1 25; do
    "$p" -B "$lp/ratios.py" "$cal" "$l" "$k"
    "$p" -B "$d/spring/replay.py" "$l/K$k/base" "$l/K$k/full" standard --workers 11 --threads 10
done
mkdir -p "$l/D25/full"
cp "$w/full/model" "$l/D25/full/model"
"$p" -B "$d/spring/replay.py" "$l/K25/base" "$l/D25/full" distributed --workers 42 --threads 16
"$p" -B "$lp/panel.py" "$cal" "$l" "$native"
cp "$l/panel.csv" "$out/"
cp -r "$cal/../260430/hills/417/runs" "$l/native/"
git -C /workdir/wepp-forest archive dac3c950 src | tar --strip-components=1 -x -C "$l/native"
file=$(realpath "$lp/h417.gdb")
(cd "$l/native/runs" && gdb -nx -q -batch "$native" -x "$file" > ../trace 2>&1)
"$p" -B "$lp/event.py" "$w" "$l"
"$p" -B "$lp/trace.py" "$l" "$w" --workers 24
"$p" -B "$lp/local.py" "$l" "$out"
"$p" -B "$lp/series.py" "$l" "$w" "$out"
"$p" -B "$lp/score_routes.py" "$l" "$w" "$out"
"$p" -B "$lp/report.py" "$l" "$w" "$out"
```
