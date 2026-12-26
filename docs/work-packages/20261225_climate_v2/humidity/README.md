# Reconstructing wet-hour humidity from daily VPD

25 December 2026 · Forest `0bb3cd27` · 2015–2025 · [Climate v2 package](../package.md)

**Prefer VPD → RH → H4 for the next PRISM experiment.** It produced smaller
dewpoint errors at all six airports. Both candidates estimated air that was
too dry during precipitation. Using Forest's hourly air curve changed which
method classified more hours correctly. Investigate storm temperature timing
before fitting a phase offset. This diagnostic leaves the climate contract,
production code and Blackwood calibration unchanged.

[Scores](scores.csv) · [Coverage and invalid hours](invalid.csv) ·
[Paired intervals and disagreements](paired.csv) · [Source hashes](inputs.txt)

## PRISM inputs and observed hourly air

Each station contributed hours with measurable precipitation and observed
air temperature from −3 to +5 °C inclusive. Dewpoint mean absolute error
(MAE) uses all these hours. Phase accuracy uses the subset with an explicit
rain or snow report. H4 denotes method 1 and pressure denotes method 2.

| Airport | Wet hours | Phase reports | H4 MAE (°C) | Pressure MAE (°C) | H4 correct | Pressure correct |
|---|---:|---:|---:|---:|---:|---:|
| Lake Tahoe, CA (TVL) | 3,033 | 2,771 | 1.74 | 2.11 | 87.44% | 86.97% |
| Reno, NV (RNO) | 870 | 716 | 1.59 | 1.98 | 89.39% | 90.36% |
| Medford, OR (MFR) | 1,212 | 979 | 0.86 | 1.02 | 93.05% | 92.44% |
| Bozeman, MT (BZN) | 1,385 | 1,078 | 1.62 | 2.09 | 92.12% | 91.56% |
| Salt Lake City, UT (SLC) | 1,836 | 1,472 | 1.10 | 1.37 | 86.55% | 86.62% |
| Burlington, VT (BTV) | 2,327 | 1,855 | 1.66 | 1.85 | 90.24% | 89.76% |
| **Pooled** | **10,663** | **8,871** | **1.48** | **1.79** | **89.22%** | **88.93%** |

| Humidity supplied to zero-offset Harder–Pomeroy | Dewpoint bias (°C) | Vapor pressure MAE (Pa) | Snow hits / 4,938 | Rain hits / 3,933 | Fraction MSE |
|---|---:|---:|---:|---:|---:|
| 1. H4 | −1.25 | 60.0 | 4,373 | 3,542 | 0.0790 |
| 2. Pressure | −1.60 | 71.2 | 4,432 | 3,457 | 0.0818 |
| Current linear VPD | −2.08 | 86.2 | 4,512 | 3,288 | 0.0913 |
| Observed hourly dewpoint | 0 | 0 | 3,997 | 3,850 | 0.0841 |

H4 gained 85 rain hits and lost 59 snow hits relative to pressure. Its
pooled MAE advantage was 0.304 °C (year bootstrap 95% interval 0.291–0.319).
The accuracy advantage was 0.29 percentage points (0.11–0.50). At Tahoe the
MAE advantage was 0.374 °C (0.330–0.417), while the 0.47 point accuracy
advantage was uncertain (−0.16 to +1.20). Relative to measured dewpoint,
H4 gained 376 snow hits and lost 308 rain hits across all sites. Dry bias
can partly offset the phase model's tendency to miss snow in this sample.

Across all 26,664 wet hours, H4 and pressure gave dewpoint MAE of 1.52
and 1.90 °C. Across all 526,200 hours including dry weather the errors
were 1.48 and 1.61 °C. H4's all-hour bias was +0.32 °C, opposite in sign
to its bias on wet hours.

### Temperatures beyond the daily range

Of 10,663 transition hours, 438 fell outside PRISM's temperature range.
H4 held the endpoint RH. Pressure held the endpoint vapor pressure subject
to saturation. Below Tmin (215 hours) dewpoint MAE was 0.43 and 0.49 °C
respectively. Above Tmax (223 hours) it was 1.51 and 1.64 °C. The current
linear VPD rule had slightly lower MAE on this small combined subset
(0.96 versus 0.98 and 1.07 °C).

Both candidates returned physical pressures for all PRISM hours. Current
linear VPD returned nonpositive pressure in 1,366 hours, four wet, all
four above 5 °C. For example at BZN on 2017-10-26 03:56 UTC, PRISM supplied
−5.0 and 22.8 °C, 63 and 2,470 Pa. At 11.11 °C the linear rule yielded
−133.30 Pa. Observed dewpoint was 5.56 °C, H4 gave −1.19 °C and pressure
gave −7.73 °C. A physical pressure alone offers little assurance of accuracy.

## Separating daily forcing and hourly temperature

Each row compares the candidates on identical hours within the row.
The first two rows use days ending at 12 UTC. The last two use local
standard days and exactly the same observed daily extrema and wet times.

| Daily extrema / hourly air | Hours | Air MAE (°C) | H4 dewpoint MAE (°C) | Pressure dewpoint MAE (°C) | H4 correct | Pressure correct |
|---|---:|---:|---:|---:|---:|---:|
| Station / observed | 10,615 | 0 | 1.50 | 1.78 | 88.00% | 87.60% |
| PRISM / observed | 10,663 | 0 | 1.48 | 1.79 | 89.22% | 88.93% |
| Local station / observed | 10,534 | 0 | 1.44 | 1.67 | 87.85% | 87.55% |
| Local station / Forest | 10,534 | 2.39 | 2.13 | 2.32 | 73.92% | 74.37% |

Station extrema include the hours being predicted. Restricting the first
row to 7,738 hours strictly inside both observed temperature and VPD ranges
gave 1.57 versus 1.90 °C. Pairing the extrema implied reversed RH bounds on
32 station days, excluding 48 transition hours from both methods in row one.
No PRISM day had this problem. Station and grid results are separate
checks. PRISM can also incorporate station observations.

**Compensating errors.** The local temperature substitution cut H4
accuracy by 13.93 percentage points. Pressure recovered 62 reported snow
hours that H4 called rain under Forest air. In these hours Forest air was
2.65 °C too warm on average and pressure dewpoint was 1.95 °C too low.
At Tahoe alone the corresponding 26 hours had biases of +3.55 and −2.68 °C.
Extra evaporative cooling moves Harder–Pomeroy toward snow. The small
phase gain with pressure coexists with larger humidity error. The next
diagnostic should compare observed and reconstructed air by storm hour,
especially during frontal temperature changes. Keep the phase offset fixed.

## Methods and limits

- [Iowa Environmental Mesonet routine ASOS reports](https://mesonet.agron.iastate.edu/request/download.phtml)
  from 2015-01-01 through 2025-12-31 UTC. The six airports span the Tahoe
  region, Pacific Northwest, interior West and Northeast. Use the last
  temperature/dewpoint pair per UTC hour and retain days with all 24 hours.
  Coverage differs by site. Require positive one-hour precipitation, exclude
  traces, and weight each hour equally. TVL reported 128.02 mm at 2023-03-10
  10:53 UTC, a reason to avoid weighting by gauge amount.
- [PRISM Climate Group, Oregon State University](https://prism.oregonstate.edu/explorer/),
  retrieved 2026-12-25. Requested 4 km daily stable time series with inverse
  distance interpolation at each IEM coordinate. Use the [PRISM day ending
  at 12 UTC and multiply VPD in hPa by 100](https://prism.oregonstate.edu/documents/PRISM_datasets.pdf#page=12).
  No daily dewpoint adjustment. Station VPD uses the same Forest liquid
  saturation curve S as the reconstruction, S(air) − S(dewpoint).
- Let C, W and H be saturation pressures at Tmin, Tmax and hourly air.
  Set a = C − VPDmin and b = W − VPDmax. Both endpoint pressures were
  positive and all daily temperature spans were positive. Bound interpolation
  weights to [0, 1]. Method 1 uses [Daly et al., Table 5](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0141140)
  to estimate daily RH fractions a/C and b/W, then [MELODIST H4, Eq. 9](https://gmd.copernicus.org/articles/9/2315/2016/gmd-9-2315-2016.pdf#page=5)
  to interpolate them linearly in temperature. Multiply by H. Method 2
  is experimental. Use g = (H − C)/(W − C) and pressure min(H, a + g(b − a)).
  The control interpolates VPD linearly in temperature and subtracts it from H.
  Invert each positive pressure to liquid-water dewpoint.
- [Scratch probe](probe.rs) checks H4 and linear dewpoints against
  [Forest](../../../../src/continuous/phase.rs) on wet hours, then calls
  its phase solver with zero offset. Only single explicit RA or SN codes
  with optional intensity, showers or thunder count. Classify snow at
  fraction ≥ 0.5. Fraction MSE compares the continuous prediction with the
  binary report. Reports describe weather at observation time and cannot
  measure an hour's snow water fraction. No inference about snowfall volume,
  SWE or runoff follows directly.
- Local sensitivity uses fixed UTC−8, −7 or −5, mapping the first hourly
  bin to Forest hour 1. Use flat terrain, Forest solar geometry and HRTMP,
  and mirror [winter temperature averaging and smoothing](../../../../src/continuous/winter.rs#L182)
  assuming continuous winter operation, resetting at gaps. This isolates
  hourly air. Storm generation, winter activation and pack evolution are
  outside the experiment.
- Bias is estimated minus observed. Pooled scores weight hours equally.
  Paired intervals use 10,000 draws of whole years with replacement,
  keeping stations together. The CSV differences are pressure minus H4.
  The 11 years provide limited information on rare events. Intervals
  describe sampling variability conditional on these stations and inputs.

## Reproduction

From the repository root with Rust 1.92 and the locked Python analysis
group, use a fresh scratch directory. The [script](evaluate.py) caches the
source responses there along with wet-hour results. [Hashes](inputs.txt)
are the IEM CSV bytes and sorted JSON of PRISM result data per site.
Upstream revisions can change these. Inspect differences before comparing
scores. The invalid table counts failures before pairing. The linear control
uses its finite subset and all transition scores have common coverage.

```sh
set -e
p=docs/work-packages/20261225_climate_v2/humidity
tmp=$(mktemp -d)
uv run --locked --group analysis python -B "$p/evaluate.py" "$tmp" > "$tmp/inputs.txt"
for file in inputs.txt scores.csv invalid.csv paired.csv; do
    diff -u "$p/$file" "$tmp/$file"
done
```
