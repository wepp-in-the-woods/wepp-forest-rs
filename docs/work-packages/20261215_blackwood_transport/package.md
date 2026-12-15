# Blackwood channel transport after the forest assignment

**Keep combined discharge, K = 10⁻⁶ and 19 Pa for the Blackwood reference.** Lateral drainage strongly affects simulated erosion. Baseflow has little influence in this basin. Neither a uniform bed transmissivity nor removing the lateral share from sediment hydraulics improved the observed event count. The next test should separate sediment available on the bed from the water's ability to transport it.

This study uses the [five forest assignments](../20261215_blackwood_sources/forest/README.md), corrected Bieger widths, 586 hourly hillslope histories and 306 channels with daily sediment routing. All 17 Rust trials start in January 1980 and end in December 1992. The interventions run only in a scratch build. No additional water loss, channel calibration or change to WEPPcloud defaults was made.

## Where the excess occurs

The comparison period is 1 January 1986 through 29 September 1992. A hit is a simulated load within ±50% of the measured suspended load on an observed event. The model reports total sediment. The same gauge data informed earlier choices, so these are sensitivities. Observed and simulated windows each use the [existing 95th percentile and one-day padding](../20261215_blackwood_sources/orders/README.md).

* On 1,614 days outside observed events with **zero new surface input anywhere** from hillslopes or channels, the model exported 1,392 t versus 182 t measured. Lateral drainage contributed 31.42 million m³ and baseflow 0.34 million m³. Combined outlet volume was 31.43 million m³ versus 39.31 million m³ measured. Excess water volume cannot explain the excess sediment there. Previous channel storage can still contribute water.
* On the [eight unmatched windows](unmatched_days.csv), channels detached 486.2 t and hillslopes delivered 263.5 t. Just 71.8 t of the channel detachment occurred where the upstream network and local reach had no same-day surface input. The rest occurred under mixed inputs. A simple surface-runoff switch still allows most detachment.
* Across the 17 observed events the bias reversed. WEPP exported 1,371 t against 6,655 t measured. February and March 1986 accounted for 5,228 t measured and only 444 t simulated. The original all-day totals of 6,621 t simulated and 7,486 t measured obscure both errors.

## Transport tests

[Group totals](groups.csv) use the same dates for each experiment. Masses below are metric tonnes. The eight original unmatched windows cover 52 days. The no-surface column uses the 1,614 days above. Both are subsets of the 2,375 days outside observed windows. The spring window is part of the eight. [Scores](scores.csv) also redetect unmatched windows independently for each trial, which can split or merge events.

| Trial | No surface | Eight windows | Spring 1991 | 17 observed windows | Hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| USGS 10336660 | 182 | 107 | 57 | 6,655 | — |
| Forest assignment | 1,392 | 750 | 322 | 1,371 | 8 |
| Soil input scale | 1,392 | 750 | 322 | 1,371 | 8 |
| T = 0.001 m²/s | 1,365 | 749 | 321 | 1,369 | 8 |
| T = 0.01 m²/s | 1,178 | 739 | 317 | 1,353 | 7 |
| T = 0.1 m²/s | 600 | 665 | 281 | 1,248 | 7 |
| T = 1 m²/s | 147 | 394 | 139 | 824 | 3 |
| Exclude baseflow share | 1,378 | 749 | 321 | 1,370 | 8 |
| Exclude lateral share | <0.01 | 410 | 135 | 889 | 3 |
| Exclude both shares | <0.01 | 409 | 135 | 889 | 3 |
| Disable detachment without surface input | 0 | 678 | 281 | 1,261 | 6 |
| Critical shear rising from 19 to 50 Pa | 656 | 609 | 243 | 1,144 | 6 |
| No channel detachment | 0 | 264 | 36 | 584 | 1 |
| 400 mm initial erodible depth | 84 | 317 | 66 | 735 | 1 |

The first hit lost as T increased was [event 24](events.csv), 21–23 April 1986. The reference was already at 51.3% of observed. The strongest capacity test deposited 68.5 t on the eight windows, including 65.5 t where no appreciable transporting flow remained. This is a consequential assumption. At T = 0.1 m²/s deposition on these dates was only 14.5 kg. The main change at that setting was reduced detachment.

## A timing check on the largest unmatched event

![Combined daily discharge and alternative sediment histories during the 1991 spring event](spring.png)

On [27 May–17 June 1991](spring.csv), combined modeled flow was 4.95 million m³ against 4.78 million m³ measured. The daily mean peaked on 11 June at 4.84 m³/s, eight days after the gauge maximum of 3.28 m³/s. The sediment maximum also arrived eight days late. On 11 June the model exported 31.0 t against 2.18 t measured. Of the 31.0 t, 24.9 t came from channel detachment. On 3 June, when modeled discharge was low, export was already high at 13.2 versus 7.35 t. Check the timing of snowmelt separately.

Over the 22 days, lateral input was 3.50 million m³, hillslope surface runoff 1.46 million m³ and baseflow just 6,267 m³. Excluding the lateral share from sediment hydraulics cut export by 187 t. But this also suppressed export on other observed spring events. The 1991 reference detached 93.3 t from fourth-order reaches alone. Raising T to 0.1 m²/s reduced that to 92.5 t, while the shear gradient reduced it to 41.6 t.

## Finite erodible depth and bed history

The deck specifies 900 m for CHNEDM in every reach. This is the depth available to the [incision calculation](../../../src/channel.rs#L2193), separate from the 400 mm soil horizon in the water balance. A reach whose bed reaches the floor can still widen. The solver retains bed state across days. We tested 400, 40 and 4 mm as sensitivity bounds. The first borrows the modeled soil thickness as a scale and the others reduce it by decades. None is a measured mobile layer.

With 400 mm, [annual channel detachment](annual.csv) matched the 900 m reference at 1,185 t in 1980. In 1991 it supplied only 48.7 t against 677.8 t in the reference. The 1991 spring export of 66.1 t looked promising in isolation. Restoring only the initial 400 mm bed state, including geometry, on **1 January 1991** returned spring export to **321.7 t** and annual detachment to 677.8 t. This is a history effect. A one-time stock can improve a late event through depletion while losing nearly all the observed hits.

**Next action.** Check the June timing error against the snow and runoff histories. For transport, test whether a finite supply of mobile sediment with explicit deposition, storage and remobilization can preserve large-event delivery after prolonged low flow. Require class-by-class mass closure, account for initial stocks and compare early and late years. Avoid an annual reset or a constant discount on lateral discharge. The modeled suspended fraction also needs to be distinguished from total export before fitting to suspended load.

## Methods and checks

[HillDay::decode](../../../src/pass_day.rs) multiplies sediment concentrations by surface runoff only. Lateral drainage (including tile drainage) and groundwater carry no additional hillslope mass. [Channel routing](../../../src/channel.rs#L312) admits both to the water hydrograph. [Daily sediment routing](../../../src/channel.rs#L2649) uses the combined peak and volume, with duration equal to volume divided by peak. Bed detachment responds to shear, available bed and transport capacity. The pinned openWEPP routing kernels at `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` include the sediment hydraulics, detachment and segment routing in files 00–02 of `crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/routing`. The bed split is an experimental addition.

* **Bed capacity.** For each reach, use Qbed = T × corrected channel width × routing slope. T is an assumed transmissivity in m²/s. The scale check uses 0.5 mm/h times 0.4 m, or 5.56 × 10⁻⁸ m²/s. The soil file provides no measured along-bed conductivity. The remaining trials span 10⁻⁴ to 1 m²/s as stress tests. The routing slope approximates a hydraulic gradient. At each 600 s endpoint, the active discharge is max(Q − Qbed, 0). Integrate it with the MC4 trapezoid rule and pass its volume and peak to the daily sediment solver. Preserve the original head-to-side profile ratio and incoming sediment. Count all incoming mass as deposition when active flow is zero or volume does not exceed the existing 0.001 m³ activity threshold. There is no subsequent release of that material in this diagnostic.
* **Source bounds.** Compute a daily mixed fraction of the omitted source from routed parents and local inputs. Multiply both peak and volume by the remaining fraction for sediment only. Input-free days retain the full routed flow. This approximation ignores source-specific residence times and peak composition. The separate no-surface test suppresses local detachment only where the entire contributing network received no new hillslope or local channel runoff that day. It preserves incoming load. These trials test mechanisms without changing the runoff calculation.
* **Water and sediment checks.** All standard water files matched the reference byte for byte. Combined discharge and peaks, source inputs, existing net channel water losses and water residuals were unchanged at every reach and day. No extra transmission loss was imposed. The zero-capacity control also matched the entire outlet sediment series byte for byte. We checked the active volume against the total and the integral bound Qbed × 86,400 s, allowing two single-precision rounding steps, and checked the active peak independently. The [residuals and maximum daily differences](checks.csv) include all 4,749 days. Daily network residual equals HBP input plus local net detachment plus downstream class-transfer rounding corrections less outlet export. The largest absolute residual was below 0.12 kg. The source columns sum local inputs, avoiding double counting of upstream transfers. Blank or zero values in T apply to controls without a bed split.

### Reproduction

Rust `fa2d8a371cdccb4abfd1366c36e5608a3b18e50b`. Input RUN is the [forest replay directory](../20261215_blackwood_sources/forest/README.md) with its HBP files, decoded bw.csv and routed outputs. WORK is a fresh directory. Run from the Rust repository root. The [instrumentation](build.py) replaces the daily sediment call only in the scratch executable and does not support interval runs. [Experiment source](experiment.rs) · [Deck variants](run.py) · [Scoring](score.py). Results use 12 significant digits, with full precision for comparisons.

```sh
pkg=docs/work-packages/20261215_blackwood_transport
py=/workdir/wepppy/.venv/bin/python
"$py" -B "$pkg/build.py" "$WORK"
"$py" -B "$pkg/run.py" "$RUN" "$WORK"
"$py" -B "$pkg/score.py" "$RUN" "$WORK"
"$py" -B "$pkg/supply.py" "$WORK"
"$py" -B "$pkg/plot.py" "$WORK"
for f in "$WORK"/report/*.csv; do diff -u "$pkg/$(basename "$f")" "$f"; done
```
