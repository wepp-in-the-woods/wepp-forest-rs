# N4 · Nine SNOTEL stations

26 December 2026 · Forest `3fe2067c` · cligen-rs `b63800b` · [Hourly pack](../package.md) · [Interactive station histories](stations.html) · [Plan frozen at a83e1196](plan.md)

**Keep the single layer experimental.** The combination of hourly
Harder–Pomeroy (H–P) and the new pack improved Tahoe peak timing.
It stored too little water on the five additional station records.
Three of those sites had distributed water-balance failures. The two
complete distributed comparisons support the same direction of error.
The existing default stays in place. This study includes no fitting,
new physical processes, precipitation changes or watershed simulations.

## How large was the change?

Daily SWE mean absolute error (MAE) in mm, with each water year and
then each station weighted equally. Each row uses identical dates across
the four treatments. D is distributed hydrology and S is standard.
The interval is the paired 95% bootstrap interval on both minus legacy.
Negative changes favor the candidate.

| Smoothed daily air | Sites | Legacy | Phase only | Pack only | Both | Change [interval] |
|---|---:|---:|---:|---:|---:|---:|
| Tahoe D | 4 | 117.6 | 326.7 | 120.2 | 116.7 | −0.9 [−10.5, +8.4] |
| Expansion D | 2 | 145.1 | 145.5 | 390.6 | 296.2 | +151.1 [+127.0, +172.2] |
| Expansion S | 5 | 135.7 | 129.2 | 294.1 | 238.0 | +102.3 [+90.5, +113.7] |

[All summaries](summary.csv) · [Sites](sites.csv) · [Each winter](years.csv) · [Paired intervals](intervals.csv) · [Leave one site out](exclude.csv)

The four Tahoe sites were used during development. The five additional
sites have prior model studies. Their weather products, treatment
thresholds, warmup periods and observation coverage differ. The groups
answer separate questions. Do not extrapolate a regional skill estimate
from a single mountain station or pool these as nine interchangeable
validation sites.

| Station | Mode | SWE days | Depth days | Legacy SWE MAE | Both SWE MAE | Both SWE bias | Legacy → both depth MAE (m) |
|---|---|---:|---:|---:|---:|---:|---:|
| Ward Creek #3 | D | 15,706 | 8,080 | 126.4 | 149.8 | +137.6 | 0.451 → 0.396 |
| Tahoe City Cross | D | 15,706 | 8,080 | 32.5 | 26.3 | −4.6 | 0.093 → 0.075 |
| Rubicon #2 | D | 15,706 | 8,080 | 156.9 | 181.8 | +179.5 | 0.621 → 0.521 |
| Palisades Tahoe | D | 15,706 | 8,444 | 154.7 | 108.9 | −63.9 | 0.315 → 0.234 |
| Mica Creek | D | 6,294 | 4,354 | 63.2 | 106.5 | −105.3 | 0.222 → 0.280 |
| Paradise | D | 10,219 | 3,531 | 227.0 | 486.0 | −479.8 | 0.946 → 0.848 |
| CSS Lab | S | 7,010 | 3,869 | 120.6 | 187.7 | −182.6 | 0.355 → 0.448 |
| Snowbird | S | 6,428 | 4,752 | 232.5 | 328.0 | −327.9 | 0.397 → 0.687 |
| Niwot | S | 9,798 | 5,873 | 35.2 | 82.1 | −81.9 | 0.114 → 0.212 |

* Tahoe peak-date MAE fell from 21.6 to 10.0 days and first-zero MAE
  from 17.3 to 13.6 days across 172 complete winters. Mean peak lag
  moved from 11.1 days late to 3.7 days early. First zero remained
  5.6 days late on average. April 1 SWE MAE **rose** from 248.3 to
  253.8 mm and signed error grew from +5.3 to +91.0 mm. Dropping
  Palisades changes the daily comparison to +14.0 mm. Dropping
  Rubicon gives −9.5 mm. Embedded hourly air changes the Tahoe leader
  to pack only (113.8 mm versus 122.4 both and 124.9 legacy).
* Expansion had **zero complete SWE years out of 198**, with at least
  one SWE reading in 194 years and 160 measured April 1 values.
  Gaps prevent defensible annual timing scores. April 1 MAE rose from
  227.5 to 416.9 mm on the five S records. Excluding any one site
  still gave +63.2 to +117.1 mm daily MAE. Phase only led in S, but its
  change of −6.5 mm [−20.9, +8.5] overlaps zero. The CSS Lab extrema
  swap left S scores unchanged to 0.01 mm and reproduced both D failures.
* At fixed H–P the hourly pack changed daily SWE MAE by **−210.0 mm**
  at Tahoe D and **+108.8 mm** across expansion S. At fixed local RST
  the changes were +2.6 and +158.4 mm. The phase rule and pack clearly
  interact. The interaction in the table of intervals is both − phase
  − pack + legacy. It measures error changes, not a flux.
* Paradise WY 2011 was the worst daily regression (+530.8 mm on
  328 readings). The same site in WY 1984 favored both by 346.8 mm
  in S. The viewer opens on the 2011 case. Check record coverage before
  interpreting an individual winter.

## Where did the water go?

Paradise D, 1 October 2010 through 1 April 2011 inclusive. The pack
started empty. All fluxes and the closing stock are mm water equivalent.
The April 1 pillow reading was **1,902.46 mm**.

| Treatment | Snow | Rain | Melt | Refreeze | Liquid delivered | SWE |
|---|---:|---:|---:|---:|---:|---:|
| Legacy | 1279.7 | 1117.3 | — | — | 441.3 | 1955.7 |
| Phase only | 1597.8 | 799.2 | — | — | 245.3 | 2151.7 |
| Pack only | 1279.7 | 1117.3 | 378.6 | 132.3 | 1363.6 | 1033.4 |
| Both | 1597.8 | 799.2 | 392.1 | 48.0 | 1143.4 | 1253.6 |

H–P put 318 mm more into snow. At essentially the same H–P arrivals
the hourly pack released 898 mm more liquid than the legacy pack.
The combined run delivered its rain plus about 344 mm net melt.
Phase only retained more water than the total snowfall, so agreement
with the observed stock can depend on how the legacy pack handles rain.
There is no observed phase or release time series here to resolve the
individual terms. Melt and refreeze are internal transfers, already
accounted for in the closing SWE and delivered liquid.

**Depth can conceal an error in mass.** Paradise depth MAE improved
despite the largest SWE regression. Across expansion S on common positive
dates, the combined pack had a −0.799 m contribution to depth bias
from insufficient SWE. Its lower density (mean bias −92.8 kg/m³)
added back 0.235 m. On Tahoe D the two contributions were +0.220 and
+0.280 m. These averages use a stricter mask than daily depth.
For observed density ρ = SWE (mm) / depth (m), mass contribution is
ΔSWE / ρ and the remaining contribution is simulated depth minus
simulated SWE / ρ. The two sum to the daily depth error. Density
derived from the same measurements is a consistency check.

For the [shared weather screens](plan.md) the mean error in **change**
of SWE is modeled minus observed in mm/day. On cold wet days it was
+5.31 for both at Tahoe D and −2.34 at expansion S. On dry days with
prior observed snow the corresponding errors were −0.46 and +3.21.
A positive error can arise when an already depleted simulated pack
has little left to lose. For warm wet days over observed snow the
errors were −2.04 and +1.05. These samples cannot establish a melt rate
or independently identify rain on snow. In [years.csv](years.csv),
`ros` records actual WINTER rain over positive opening SWE, `wet`
counts wet WINTER hours and `winter` counts dispatched days.
Changing the pack can change dispatch. Even at fixed H–P the largest
absolute S water-year difference in snowfall was 100.9 mm. Annual
totals include dates with missing observations. The `to_apr1_` columns
cover October 1 through April 1.

## Forcing and observations

[Original station catalog](../../../../tests/fixtures/snotel_observed/README.md) · [Tahoe weather and plots](../../20261223_blackwood_snow/air/README.md) · [Forcing checks](forcing.csv) · [Soil checks](soil.csv) · [Observation flags](flags.csv) · [Dates and counts](masks.csv)

* Compare precipitation totals only where a gauge increment exists.
  The daily climate/gauge ratios were 0.925, 0.916, 0.895, 0.847
  and 0.949 for Mica Creek, Paradise, CSS Lab, Snowbird and Niwot.
  The archived gridMET ×1.20 ratios were 1.282, 1.221, 1.928 and
  1.219 in the Tahoe table order. Ward had one negative increment,
  retained as recorded. Gauge corrections, catch, spatial mismatch
  and missing dates limit attribution. The sign reversal in supply is
  important before assigning a regional explanation to pack behavior.
* The five modeled elevations in that order are 1455, 1575, 2165,
  2969 and 3087 m. Their CLIGEN pattern station headers specify 652,
  1691, 1810, 2651 and 1645 m. Pattern stations do not supply the
  observed daily extrema. Check the spatial revision separately.
  Winter (November–April) minimum temperature biases ranged from
  −0.24 to +1.54 °C at expansion sites. Generated mean wet-day
  durations ranged from 3.8 to 15.0 h. No coincident station record
  of hourly humidity or storm timing verifies the reconstructed
  hours here. Tahoe uses H4 humidity. Expansion retains its own
  climate-file dew points, including values above Tmin. All plots
  averaged 0.90 plant cover. Exposure at the instruments may differ.
* Use the provider date as a closing stock and preserve measured
  zeros, corrections and gaps. For the earlier/later columns shift
  observations one day within the scored record, dropping unmatched
  edges. Tahoe D daily SWE MAE change ranged from −1.47 to −0.18
  mm under these shifts. Expansion S remained worse by over 100 mm.
  Expansion supplied 13,615 positive observed pairs and 13,404
  reported densities after warmup. Retain the provider flags and use
  only dates positive in observations and all four simulations for
  density. The 172 Tahoe peak years all had subsequent zeros. The
  first zero can precede a later storm.
* Of 23,682 soil temperature readings, only 135 were below zero.
  Most were at 0.0508 m. At Snowbird the combined standard run had
  profile ice on 92 of 130 negative shallow readings and 2,569 of
  6,276 total shallow dates. A profile ice stock is not a thermometer.
  Compare occurrence and top-layer frost separately by sensor depth.
  Niwot lacks soil readings. Tahoe has no active frost module here.
* Each metric uses its own available dates and then nonempty years.
  Bias is simulation minus observation. Resample paired whole
  water years within station 10,000 times with seed 20261226.
  The percentile intervals condition on the sites, observation masks
  and weather. They do not include forcing uncertainty, correlated
  regional winters, missing seasons or spatial representativeness.

## Water-balance failures and verification

[First failing inputs and stocks](failures.csv) · [Full snow ledgers](ledger.csv) · [Distributed audits](audit.csv) · [Daily D versus S differences](pairs.csv)

Of 112 histories, 44 of 56 D and all 56 S completed, supplying
1,640,756 simulated days including spin-up and sensitivities. D
stopped for all treatments at Snowbird and Niwot, and for both
legacy-pack treatments at CSS Lab under both extrema choices.
No truncated series enter scores. CSS Lab has two accepted D runs
per forcing, visible individually. S lacks the D balance gate, so
completion alone cannot establish water conservation there.

The unmodified release reproduced all 12 dates and residuals. Parent
`30a13414` reproduced all eight failures using the legacy pack.
A separate scratch probe bracketed `Frost::ingress`, the hourly calls
and `Frost::finish` with soil plus thaw storage. The gain explained
every first residual to within 3.92 × 10⁻¹¹ m³, inside each existing
bound. At Niwot on **14 December 1980** the combined run had no
precipitation, Tmin −9.4 °C and Tmax 6.7 °C. OFE 1 soil plus thaw
storage went from 0.04589914065 to 0.04590925990 m over 98,980.70 m².
The resulting gain of 1.00161 m³ accounts for the −1.00161 m³
hillslope residual. The largest gain was 11.97 m³ at Snowbird.
The probe localizes a Rust conservation failure to the frost exchange.
It does not identify the exact internal operation or establish a
native Fortran defect. No tolerances were relaxed.

* The first Mica Creek D combined history reproduced all 14,245
  release-build rows and the HBP byte for byte under instrumentation.
  All five D audits passed on each completed run. The largest recorded
  absolute daily hillslope residual was below 2 × 10⁻¹⁰ m³.
* Check climate precipitation minus received P and change in midnight
  queue, P minus partitioned snow, rain and omitted traces, then P
  minus RM, omitted traces and change in SWE. Include pending water at
  the end (2.2833 mm in that pilot). WAT has rounded daily fields.
  Maximum absolute whole-history pack mismatch was 0.00022 mm D
  and 0.050 mm S. Candidate maximum hourly water and heat residuals
  in mm equivalent were 8.9 × 10⁻¹³ and 5.2 × 10⁻¹⁴ D, 0.000120
  and 0.00000492 S. Heat follows the [N3 ledger](../n3/README.md).
  Legacy internal melt, refreeze and hourly residuals are unavailable.
* Each completed D run has a standard pair. The largest daily SWE gap
  was 3.916 mm at Palisades on 15 May 1985 with embedded air and
  legacy physics (306.268 D, 302.352 S). Combined-run SWE gaps
  stayed below 0.014 mm. Pair totals on stocks are sums of daily
  values in stock-days. Depth is m, snow and liquid fluxes are mm,
  and frozen water is mm. The two modes also differ in soil routing.

## Follow-up

The [layer investigation and native reproducer](../frost/README.md)
confirmed a shared Forest and Rust frost-transfer defect. The original
scores and first failures above remain unchanged. [Rust repair and
updated results](../frost/repair.md) cover all 112 complete histories.

## Original next steps

1. Isolate the first frost gain with layer-by-layer liquid, ice and
   reserve balances, starting with Niwot. Keep the first results.
   Verify a conservation repair separately before repeating the failed
   D comparisons with the same masks. Do not waive the audit.
2. Retain the frozen pack for [N5](../qualification.md#watershed-panel).
   Check whether the large differences in winter release affect floods
   and spring flows. Hold fitting, albedo aging and extra physics.
   Separately test matched weather across sites if a common forcing
   becomes available. The existing Tahoe and expansion fixtures do
   not provide a common product across the panel.

## Reproduce offline

Use the [project Python environment](../../../python.md), populated
Git LFS fixtures and a local cligen-rs checkout at `b63800b`.
Run from this repository root with the Forest sources at `3fe2067c`
or the N4 documentation commits with the same source. Use a fresh
scratch directory. The initial run used a separate pilot before the
other 111 jobs. Staging twice reproduced all four manifests byte for
byte. No matching archived full matrix was available.

~~~bash
set -e
q=docs/work-packages/20261226_hourly_snowpack/n4
w=$(mktemp -d)
cl=/workdir/cligen-rs-observed-hourly
py=.venv/bin/python
cargo build --release --locked
(cd "$cl" && cargo build --locked)
"$py" -B "$q/stage.py" "$w/main" "$cl"
"$py" -B "$q/instrument.py" "$w/trace"
exe="$w/trace/target/release/wepp-forest-rs"
release="$PWD/target/release/wepp-forest-rs"
(cd "$w/main/623"
 "$release" hillslopes plain daily-D-both.toml --threads 1
 "$exe" hillslopes daily-D-both daily-D-both.toml --threads 1 >daily-D-both.log 2>&1
 diff -qr plain daily-D-both)
"$py" -B "$q/replay.py" "$w/main" "$exe" 14 > "$w/replay.log" || grep '^completed 100 failures' "$w/replay.log"
"$py" -B "$q/verify.py" "$w/main" "$release"
mkdir "$w/parent"
git archive 30a13414 Cargo.lock Cargo.toml src examples third_party | tar -x -C "$w/parent"
(cd "$w/parent" && cargo build --locked --release)
"$py" -B "$q/verify.py" "$w/main" "$w/parent/target/release/wepp-forest-rs" parent
"$py" -B "$q/frost.py" "$w/main" "$w/trace"
for script in collect score report; do "$py" -B "$q/$script.py" "$w/main"; done
~~~

The replay intentionally returns failure if any job failed.
[Runs](runs.csv) and [input digests](inputs.sha256) identify each
deck. Scripts write the CSVs and standalone report beside this file.
The viewer rounds daily values to four decimals before compression.
Scores use full precision. Inspect the graph offline with a modern
browser supporting gzip decompression.
