# Interval channel sediment on Blackwood Creek

**Implemented and tested, 15 December 2026. Keep the daily default.** Interval routing improved the number of events within ±50% from 7 to 9 of 17. It increased the all-day validation bias from +26.6% to +51.6% with HBP timing. Both interval modes gained the same two hits. The hourly mass array changes the shape of individual sediment pulses substantially, with little effect on validation scores.

![Modeled to observed event ratios and total tonnes for the two floods, the other 15 events and the days outside events.](validation.png)

## What changed

[Scores](scores.csv) are for modeled outlet export. Bias and mean absolute error (MAE) below cover validation. The observed 17-event load was 6,654.5 tonnes, and the 2,464-day total was 7,485.7 tonnes.

| Channel treatment | Fit within ±50% | Validation within ±50% | Low / high | Event tonnes | Event bias | Event MAE (t) | All days (t) | All-day bias |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A · Daily | 5/19 | 7/17 | 6 / 4 | 2,253.7 | −66.1% | 311.3 | 9,474.4 | +26.6% |
| B · Interval by runoff | 6/19 | 9/17 | 4 / 4 | 2,470.7 | −62.9% | 318.0 | 11,382.2 | +52.1% |
| C · Interval by HBP sediment | 6/19 | 9/17 | 4 / 4 | 2,472.2 | −62.8% | 318.0 | 11,349.1 | +51.6% |

* **Two events crossed the lower bound.** January 15–18, 1986 rose from 48.7% to 52.6% of observed. April 16–18, 1992 rose from 48.9% to 67.9%. Median absolute log error improved from 0.681 to 0.642, while mean absolute error increased.
* **The two floods still dominate the shortfall.** February and March 1986 together produced 602.6, 624.2 and 624.5 t against 5,227.8 t observed. The simulations captured 35.9% of observed water volume and C delivered 11.9% of observed mass. The remaining 15 events together already ran high at 1,651 t daily and 1,848 t in C versus 1,427 t observed.
* **88.3% of the added export in C occurred outside the windows.** On [1,730 days with no surface EVENT](partition.csv) outside windows, C exported 2,331 t versus 1,463 t daily and 177 t observed. Even restricting this to [952 days with modeled flow at or below observed](slow.csv), the interval modes exceeded observed export on 944 days, totaling 1,130 t versus 153 t observed.
* On [1 May 1987](days.csv), element 892 received no hillslope sediment anywhere in its upstream network. With 117,550.94 m³ modeled against 190,832.89 m³ gauged, A exported 7,647.31 kg and both interval modes 10,124.00 kg against 1,360.78 kg observed. The entire interval load came from channel detachment. The excess persists without hourly surface sediment input.

**Next action.** Use 1 May 1987 to rank contributing reaches. Trace local slope, wetted width, shear, capacity, available bed and lateral inflow using the entering state from January 1980. Check physical constraints on erodibility and armoring before recalibration. Separately verify February and March 1986 flood forcing and runoff. The current comparisons cannot identify a unique parameter correction or validate within-day transport against daily observations.

## Timing and closure

Over the [full history](totals.csv), the hills supplied 15,419.36 t. Outlet totals were 29,417.77, 34,130.59 and 34,051.76 t. C detached 19,323.72 t and deposited 691.32 t. Using the HBP mass shares in place of water shares reduced export by 78.83 t (0.23%) through 80.57 t more deposition and 1.73 t more detachment. The [largest daily differences between modes](changes.csv) include warm-up. On 27 October 1981 A and C exported 147,458.89 and 87,639.86 kg. On 24 September 1986 B and C exported 28,908.56 and 22,172.08 kg.

[Peak outlet sediment timing](timing.csv) changed on 122 days at 10-minute resolution and on 97 days by hour of the maximum step. At 12:30–12:40 on [10 June 1983](pulse.csv), the largest step difference was 5,322.27 to 8,646.79 kg. Daily loads were 221.981 and 222.034 t.

![The same discharge hydrograph accompanied a narrower, taller pulse with HBP sediment timing.](pulse.png)

Water volume (305,619,617.56 m³) and every daily peak matched across modes. Both channel water files were byte-identical. All 683,856 interval means matched between B and C. Integrating them reproduced daily volume at f32 precision. Summing the [five classes](classes.csv) reproduced outlet mass. Maximum absolute network daily imbalance was 8.15 × 10⁻¹⁰ kg and the largest per-class discrepancy was 3.90 × 10⁻⁹ kg. Dry deposition was 641 kg in B and 617 kg in C across all 13 years.

The unchanged MC4 grid had negative coefficients on 1,452,824 of 1,453,194 reach-days including dry days and negative raw discharges on 24,727 before correction. The largest absolute summed daily water residual was 1,554.53 m³ on 17 February 1986. The cumulative signed residual was −132.54 m³. The sediment calculation uses accepted outlet rates. These diagnostics warrant further water-grid checks before changing defaults.

## Design

Blackwood Creek, element 892. All three runs used 586 hills, 306 channels and the same 58,968 surface EVENTs over 4,749 days from January 1980 to December 1992. The [rock25 calibration](../20261214_blackwood_hydrology/package.md) retained Kcb 0.65, bedrock conductivity multiplier 0.25, rain–snow threshold 0 °C and groundwater recession 0.04/day. V9002 hills used hourly PM with 584 frost flags off and two on. V7778 channel soil, 19 Pa critical shear, erodibility 10⁻⁶, 900 m channel depth parameter and 0.0001 m side depth were unchanged. No parameter fitting.

After the 1980–81 warm-up, the script rebuilt the [36 observed events](events.csv) from the 95th percentile of daily suspended load with one day of padding on each side. Dates and measured loads match the [previous windows](../20261214_blackwood_sediment/events.csv). The fit period is 1982–85. Validation covers 1 January 1986 to 29 September 1992, already examined in prior studies. Each hit requires a modeled total between 0.5 and 1.5 times observed, inclusive. WEPP total export and [USGS 10336660 suspended load](../20261214_blackwood_hydrology/observed.csv) are different measures. The model covers 26.696 km², the gauge 29.01 km². No bedload or area correction was applied.

## What the executable does

* `--sediment daily` (A) retains the existing Forest triangular event approximation. `--sediment runoff` (B) spreads each hill's daily class loads by its hourly water shares. `--sediment hourly` (C) uses the hourly HBP sediment shares. B and C run the same [interval solver](../../../src/channel_interval.rs) with independent histories. A to B changes the erosion clock, discharge profile, concentration timing, arithmetic and inter-reach transfer together. **Only B to C isolates the effect of the hourly mass array**, including prior bed history.
* The [pass store](../../../src/pass_store.rs) keeps daily class kg as the five concentrations times reported volume. It divides each hourly share evenly among six steps. It checks hourly volume, peak hour-mean, gross exchange and total mass with allowances for serialization and native REAL operations. An EVENT needs paired HBP 2.1 arrays. NO_EVENT supplies slow water only. Both interval modes retain Forest's five classes by index using the receiving reach's particle properties. Different diameters within a functional class remain unresolved. HBP cannot specify within-day sorting.
* Water still runs through MC4. Mean accepted endpoint discharge supplies the step volume and shear calculation. Head and distributed rates set the discharge profile. The side rate follows the chosen water stencil. Withdrawals do not elongate the profile. The CHNERO guard in Forest `chnero.for:103–118` uses constant flow when head/lateral exceeds 100,000. This old crash guard limits virtual length. Its exact cutoff has no known physical basis. A test immediately below, at and above the limit preserves a 6 kg distributed load with spare transport capacity.
* Each step reuses the [CHNRT segments and capacity](../../../src/channel.rs) with openWEPP's `ws26_dcap_interval` rule. When erosion is active, exposure and normalization are both 600 s. Each endpoint advances at most 86,400 s/day, with iterative trials starting from the same state. The daily triangular branch can exceed that exposure, but its rate also divides by twice the equivalent duration. A shorter physical clock alone does not imply less export. The interval path retains deep bed incision in f64 and normalizes lateral load by the difference of the promoted profile endpoints. The daily path retains its original REAL rounding.
* Following openWEPP `ws11_route_interval_sediment`, each upstream load enters the downstream head once in the same step. Sediment has no separate advection delay or suspended store. Arrivals at zero mean outlet flow settle locally. Deposition is a sink, with no simulation of their later remobilization. The erosion geometry persists. Checks enforce inputs + detachment = export + deposition by class, step and reach-day. These are flux budgets. They do not prove closure against a surveyed erodible bed inventory.
* Text output includes the daily network budget and the 144 outlet means and five class masses per day. The detached and deposited columns of `water_events.csv` cover the outlet reach only. `sediment_budget.csv` sums the network and counts reaches with negative MC coefficients or negative uncorrected discharges. The water residual is the signed sum of individual reach balances. The standard Parquet reports remain daily.

## Independent checks

1. [M4 and road](controls.csv). The sediment deck uses P23 (V9003) in M4 slot 3. On year 2 day 219, moving 796.655 kg from hour 1 to 2 left water and daily class inputs fixed. Daily and runoff-weighted outputs were unchanged. HBP-timed export moved from hour 1 to 2, increasing from 738.484 to 794.068 kg. Deposition fell by 55.584 kg. Three copies of the three-OFE McMinnville road (V9002) delivered 352.289 kg in each mode over 1,096 days. No exchange occurred on that control.
2. [Native passes](native.csv). Forest `a5f02931ca89433b8d3fd4cb1b79784edaabffb1` generated three M4 HBP files for the Rust router. H3 year 1 day 138 sums to 362.663357125 kg hourly, 362.663360596 kg in the gross balance and 362.663384543 kg from five concentrations. Native `hourly_route.for` and `sloss.for` round those independently. A regression retains the actual values. All three modes completed 1,095 days with identical water for these passes. C exported 6,185.955 kg versus 6,185.958 kg on Rust-produced passes. This checks the producer boundary only.
3. [Dry arrivals](dry.csv). A scratch C variant held arrivals separately at head and sides until the first wet step. In 1980 this affected four days, with zero suspended mass at every midnight. Standard C settled 148.972 kg on dry steps. Holding it raised export by 35.564 kg out of 4,369,929 kg. The largest difference was day 251, from 1,371.807 to 1,421.289 kg. The trial covers the first year only.
4. [Resolution](grid.csv). On the unchanged M4 pulse, refining ten profile segments to forty at 600 s changed 738.484 to 738.742 kg. Recomputing both MC4 and sediment at 600, 300, 150, 75 and 60 s gave 738.484, 743.951, 751.284, 758.170 and 759.319 kg with ten segments. Full-history export was nonmonotone, spanning 6,164–6,282 kg. This does not establish time convergence. Temporal refinement also changes the water solution.
5. The workspace suite passed 442 tests, with three external-fixture tests ignored. It covers deep-bed changes against analytical constant shear at 300 and 600 s, critical shear neighbors, two tributaries, midnight, a dry front, class errors, pass rejection, parallel output, leap days and LOSS reports.

## Reproduction

The [prior review](../20261215_watershed_hourly_review/package.md) compared Rust `2549e849934af550738982611190af3abd980d36` and openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. This implementation is Rust `2253390f9bca47c7867ddfce1b04148e03235908`. The Blackwood interval runs used the development release binary with SHA-256 `03427e0dafa0c943e0c83dc0bdb651cb2a81629a51c520d8aefd0e8f0d6734e1`. The subsequent native rounding allowance, CLI refactor, shared profile guard and tests left interval arithmetic unchanged. The final build reproduced the original M4 and road controls byte for byte. The first 181 Blackwood outlet days and more than 26,700 step rows also matched byte for byte in each interval mode. Its complete daily Blackwood output also matched the prior review byte for byte.

Run from this checkout with the mounted `/wc1/runs/th/throbbing-sylvan` archive, WEPPpy Python environment and Forest fixture revision `b96bfced25b7388e930100693f5549df93375a99` accessible in the Forest checkout. Set `FOREST_HILL` to a WQ-enabled native HBP executable for the optional producer check. Each run creates a fresh scratch directory. The two 13-year interval runs are computationally expensive.

```sh
cargo test --workspace --locked
bash docs/work-packages/20261215_interval_channel/replay.sh
```

[Staging and commands](replay.sh) · [Scratch variants](sensitivity.py) · [Control checks](controls.py) · [Scoring and balance checks](analyze.py) · [Figures](plot.py). The scripts retain full daily output in scratch. CSV evidence uses 12 significant digits. Discharge and daily volumes originate as f32, class loads and reported sediment totals as f64.
