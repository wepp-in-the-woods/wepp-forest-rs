# Calibrating high sediment events

**Completed. Retain the original settings for sediment prediction.** The
two-stage fit put 14 of 32 later events within ±50% of observed load
(43.8%), down from 17 (53.1%). Four previously successful predictions
left the band and one entered it. Both fitted watersheds had better daily
streamflow KGE. Neither reproduced its largest sediment event.

![Original and fitted errors for all 32 held-out windows, with the ±50% range shaded](events.png)

## What changed

We used current Rust and the original hourly residue schedule throughout.
The [WEPPpy guidance](https://github.com/rogerlew/wepppy/blob/32d8efa320e54a017a879e7b6a1c09d670e8b478/wepppy/weppcloud/routes/usersum/weppcloud/weppcloud-calibration-guidance.md)
suggests starting with discharge, then channel critical shear. This is
an exploratory sensitivity study because event flows are still low.
No production code, live deck or model default changed.

| Site | Fit dates | Test dates | Flow setting selected | Channel critical shear |
| --- | --- | --- | --- | --- |
| [Blackwood Creek](10336660.csv) | 1982–85 | 1986 to 29 Sep 1992 | Basal crop coefficient 0.95 → 0.75 | 19 → 35 Pa |
| [South Fork Bull Run](14139800.csv) | 1982–84 | 1985 to 29 Sep 1986 | Bedrock conductivity ×0.25 | 160 → 145 Pa |

[Settings](settings.csv) describe the best valid training candidates.
Treat these as tested values. Neither site had independent bed-material
measurements in this study to establish the fitted shear.

### How often was sediment within ±50%?

| Configuration | Blackwood fit | Bull Run fit | Blackwood test | Bull Run test | Combined test |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 6/19 | 7/14 | 9/17 | 8/15 | 17/32 |
| Flow fit alone | 5/19 | 7/14 | 9/17 | 7/15 | 16/32 |
| Shear fit with original flow | 6/19 | 8/14 | 9/17 | 5/15 | 14/32 |
| Flow fit then shear fit | 6/19 | 7/14 | 8/17 | 6/15 | 14/32 |

The shear-only control selected 19 Pa at Blackwood and 170 Pa at Bull Run.
Neither approach increased the number of successful predictions on the
later events. Across all 65 windows, the original settings scored 30/65
and the two-stage fit scored 27/65. The latter includes training data.

### Water and sediment tradeoffs

| Test metric | Blackwood original → fit | Bull Run original → fit |
| --- | ---: | ---: |
| Daily discharge KGE | 0.427 → 0.516 | 0.603 → 0.695 |
| Daily discharge NSE | 0.514 → 0.552 | 0.511 → 0.492 |
| Water volume bias within events | −55.3% → −50.1% | −29.7% → −20.3% |
| Sediment mass bias within events | −78.8% → −81.8% | −83.3% → −72.0% |
| Mean absolute sediment error per event, tonnes | 311.9 → 320.5 | 98.2 → 91.9 |
| Sediment mass bias over all test days | −4.5% → −30.2% | −70.6% → −58.0% |

[Event records](events.csv) give dates, water, mass and errors. Across
the test windows USGS reported 8,424 tonnes of suspended sediment. The
model exported 1,705 tonnes originally and 1,709 tonnes after fitting.
These are sums across two distinct basins. WEPP reports total export,
so the deficit is present even against only the suspended fraction.

* On 6–11 March 1986 at Blackwood the gauge reported 2,854 tonnes.
  Simulated export rose from 142 to 146 tonnes. Mean discharge rose
  from 2.79 to 3.02 m³/s against 8.64 m³/s observed.
* On 3–12 November 1985 at Bull Run the gauge reported 971 tonnes.
  Export rose from 57 to 72 tonnes. Mean discharge rose from 6.23 to
  6.35 m³/s against 10.51 m³/s observed.
* A smaller Bull Run event on 31 March–2 April 1985 shows the risk of
  fitting larger events. The gauge reported 7.53 tonnes. Original export
  was 7.16 tonnes. The flow adjustment raised it to 19.58 tonnes and
  the shear adjustment raised it further to 23.17 tonnes.

## Experiment and checks

* The [previous study](../20261214_residue_validation/package.md) supplies
  the observed daily series for [USGS 10336660](https://waterdata.usgs.gov/monitoring-location/USGS-10336660/)
  and [USGS 14139800](https://waterdata.usgs.gov/monitoring-location/USGS-14139800/).
  The original 65 windows use each site's full-record 95th percentile
  of observed load after warm-up, include ties and one day either side,
  and merge adjoining days. They range from 3 to 52 days, including
  prolonged snowmelt. No window crosses the fit/test boundary. This is
  a temporal split of an already examined census. Only training scores
  ranked parameters. The gauge and model drainage areas differ by about
  8%. We used raw quantities and retained the approved flow estimates.
* [Flow screen](hydro.sh) compared the original configuration to four
  changes per site. We tried Kcb 0.85 and 0.75 for low Blackwood yield,
  1.10 and 1.20 for high Bull Run yield, and hillslope bedrock
  conductivity factors 0.5 and 0.25 for low peaks at both sites.
  Each trial changed one family. Highest training daily KGE won.
  This coarse screen selected a grid endpoint at each site.
* [Shear screen](shear.py) reused each winning set of hillslope passes.
  [Control](control.py) repeated the screen on the original passes.
  Shear values were 10, 15, 19, 25, 35 and 50 Pa for Blackwood and 70,
  100, 130, 145, 160 and 170 Pa for Bull Run. The grids bracketed the
  local defaults and explored lower resistance in response to low event
  loads. The [trial runner](trial.py) matched the shear in pw0.chn and
  pw0.sol, preserving erodibility, cover, routing and other sidecars.
  Discharge and peak series matched exactly within each shear screen.
* [Scoring](fit.py) maximizes the number of event mass ratios in
  [0.5, 1.5], inclusive. Ties favor smaller median absolute natural log
  ratio, then smaller absolute shear change. Zero export has infinite
  log error and counts as a miss. [Scores](scores.csv) separate fit
  trials from paired tests. [Totals](totals.csv) give full-period volume
  in m³, maximum peak in m³/s and export in kg, plus the two daily values
  on the date of maximum absolute change. Daily rates are m³/s. Tables
  use 12 significant digits. [Independent checks](check.py) reconstruct
  the windows and all 260 event classifications from the daily files.

### Invalid Blackwood runs at 10 Pa

Two trials had negative mass in outlet records. We discarded each full
trial and kept [all nine invalid records](invalid.csv). Eight had negative
export. The earliest example is **1984 day 281, 7 October**, element 892,
original hydrology, 10 Pa in all 306 channels, with all 586 original
passes. The inlet was −54.547871 kg, detachment 12.161855 kg, deposition
zero and export −42.386015 kg. The inlet was already negative. This
violates nonnegative mass independently of a gauge comparison. Repeating
the original-flow 10 Pa replay with eight routing workers instead of four
reproduced the entire 4,749-day outlet file byte for byte.

With fitted hydrology the first failure was 1987 day 284. This candidate
would have tied 35 Pa at six training hits and won on median absolute log
ratio (0.849 vs 0.981). We applied the physical check across the complete
run, including the later dates. No invalid mass was clipped. The original
hydrology also fails at 10 Pa during training. This finding concerns the
Rust replay. A cross-engine diagnosis remains open.

## Reproduction and next action

Run `bash docs/work-packages/20261214_sediment_calibration/run.sh` from the
Rust checkout with the two local WEPPcloud archives, Cargo, NumPy, pandas
and Matplotlib. The optional argument is the existing residue-validation
workspace with its current executable and both current baseline runs.
The [runner](run.sh) rebuilds Rust at
`83c9e5d4fbb6ddd6254f8e16d7a3bb4d7bf72dc4` when no path is given.
No native Forest simulation entered the fit. The runner starts all
histories in 1980, warms up for two years and checks seven result tables.

Blackwood uses `throbbing-sylvan`, V9002 and ObservedPRISM through
1992. Bull Run uses `mdobre-accredited-gumdrop`, V7778 and GridMetPRISM
through 1986. Both retain hourly PM, archived snow and frost settings,
zero ponds and the original 600-second channel routing. The preceding
package records the input checksums.

**Next action.** Trace the first negative incoming particle mass upstream
of element 892 on 7 October 1984 before further shear fitting. For the
large observed events, check precipitation, snow release and channel
inflows before changing erosion parameters again.
