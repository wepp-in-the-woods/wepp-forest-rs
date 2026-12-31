# D6 · Water at the divide and toe

27 December 2026 UTC · [Interactive budgets](../d6/lateral-flow.html#toe) · [Earlier diagnostics](../d6_diagnostic/README.md) · [Campaign](../package.md#current-handoff)

See the [subsequent regrouping and return timing tests](../d6_group/README.md) for the paired follow-up.

## Decision

Keep synchronized integrated discharge reconstruction at 1 m and 8 intervals/hour for annual development comparisons. Retain the local analytical cascade where a face cannot be reconstructed. Keep a paired finer grid when interpreting flood peaks, treatment rankings or the groundwater split. Neither the new evidence nor the earlier histories support changing infiltration or tuning a parameter to this storm.

The divide matters. A simple reflected discharge gives a better local result on two idealized planes and a smaller basal drainage gap on two short real profiles. Most of the gap remains. Keep reflection in scratch. The next useful check is whether the same physical terrain and material boundaries give equivalent results when grouped differently, including the standard driver. Review long-profile costs before expanding the panel. D6 remains open. The operator waived D7 and D8.

These are numerical comparisons. The input profiles and modeled fluxes provide no independent observations of subsurface flow. All experimental histories use distributed hydrology, the accepted surface thaw from the first hour and the existing partial-depth soil preparation. Retain Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20. The only production change is the [producer precision repair](#blackwood-61--producer-precision).

## Blackwood 101 · January 1–3, 1997

Run four histories from January 1980 through December 1997. Use 52 surface strips with 26 or 52 soil columns at 8/h. Repeat the two grids with [opening soil liquid exchanged](../d6_diagnostic/README.md) just before January 1. The passive trace exactly preserves all four archived daily series and water and pass file hashes. The [hourly ledger](surface.csv) covers 11,232 column-hours across all four runs. The [toe detail](bands.csv) combines fine pairs within the same physical bands as coarse columns 21–26.

For each hour, surface export equals local liquid plus soil return minus soil intake, the change in retained and mobile water, and the change in water moving between columns. The last term includes both direct water and the one-hour delay before the next column receives returned water. At the toe, local return leaves immediately. Check every internal return against the upstream column's prior release. Sum accepted lateral receipts minus lateral withdrawals separately within each soil depth band.

| Fine minus coarse, hill-average mm | Jan 1 | Hour 9 | Hour 10 | Jan 2 hour 5 |
| --- | ---: | ---: | ---: | ---: |
| Local liquid | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Soil return | +1.1232 | +0.0971 | +0.1079 | +0.0023 |
| Minus intake | +0.6633 | +0.4753 | +0.1599 | −0.5149 |
| Minus surface storage change | +0.0493 | −0.4520 | +0.4001 | +0.4970 |
| Minus transit change | −0.1102 | −0.1459 | −0.0546 | −0.0291 |
| Surface export | **+1.7255** | **−0.0255** | **+0.6133** | **−0.0447** |

Hours are numbered 1–24. The fine grid loses intake room farther upslope. At the end of hour 9 both grids have exhausted surface intake room across bands 24–26. Half of band 23 has also exhausted it on the fine grid. By hour 10 the edge reaches halfway through band 22 there. This describes the surface solver's intake limit. It does not imply that every layer is saturated.

On January 1 bands 23 and 24 account for 1.0602 mm of the extra 1.1232 mm return. Their combined net lateral receipts increase by 1.1530 mm, including 1.3977 mm more in the upper 200 mm. At band 22 the fine grid instead sends an extra 1.5622 mm upward across 200 mm and loses 1.8612 mm more laterally from the top 200 mm. These quantities are linked transfers. Adding them together would count water twice. The location and timing implicate redistribution near the edge of the wet area. They do not identify a unique origin for the water.

**Direct reinfiltration of moving water is zero** in all four histories over these 72 hours. The ponding calculation spends local supply first. Moving water can still enter depressions and later infiltrate as local water. That capture totals 0.203 and 0.100 mm on January 1 for the original coarse and fine grids. The trace does not tag individual water sources. During the first pulse, additional surface storage in hour 9 supplies much of the difference in hour 10. During the larger second pulse, increased fine-grid intake almost cancels a similar release. The peak alone obscures those changes.

[Reduction](toe.py) checks all six layers, inter-column transfers and the surface balance. Worst layer residual is 1.67 × 10⁻¹⁶ m and worst column surface residual is 7.22 × 10⁻¹³ mm. Reconstructed hourly exports agree with the independent pass hydrographs within 4.26 × 10⁻⁷ mm/h. The comparison allows two single-precision epsilons relative plus 10⁻⁹ mm absolute for accumulation and text precision. The daily archive and five distributed ledgers are checked independently.

In the CSVs depths are contributions to the whole hill in mm. The exception is `no_room`, the fraction of hill area with no intake room left. `room` is the remaining allowance just before posting to soil. `space` uses rounded layer limits at opening. `gross` excludes the last column's return, `returned` includes it. `net200`, `net400` and `netdeep` are lateral balances in 0–200, 200–400 and below 400 mm. Within-band sums of direct departures and arrivals include internal crossings. Only their net can be compared across grids. `flux` is the coarse grid, `half` the finer grid and `_cross` denotes exchanged liquid.

## Cedar · isolate the divide

### Analytical control

[The benchmark](divide.rs) takes the first grade and bottom material from D6's prepared Cedar profiles (December 1, 1996, opening hour, column 1, records G, K and W). Hold grade constant on the entire length. At hills 381 and 681 respectively use lengths 5 and 5.5 m, grades 0.039525002 and 0.185, and basal limits 3.5277075 × 10⁻⁸ and 3.5277707 × 10⁻⁹ m/s. Both have a 160 mm layer with 97.0569224 mm of drainable storage and lateral conductivity 2.8 × 10⁻⁵ m/s.

Let W be mobile depth, R constant recharge equal to half the basal limit, λ = 1/24 h⁻¹, and u the lateral conductivity in m/h times thickness divided by drainable storage and multiplied by sin(atan(grade)). The steady solution to u dW/dx = R − λW is

```text
W(x) = (R/λ) [1 − (1 − β) exp(−λx/u)].
```

β gives zero, half or full upstream supply relative to the uniform steady discharge. Initialize with exact cell averages. With zero supply the first cascade cell tends to R/(λ + u/Δx). Its average controls outflow even though the exact outgoing face is wetter. The code checks that equilibrium separately. The length scales u/λ are 0.158 and 0.725 m. Neither plant uptake nor frost enters this one-layer test.

Compare equal physical footprints as spacing shrinks. The first band always covers 1 m on 381 or 0.917 m on 681. At the coarsest spacing and 8/h, the current method overpredicts first-band leakage by 2.51% and 29.14% under zero supply. Substituting the analytical face-to-mean ratio at the first cell removes those local errors. Substituting it only at the outlet leaves both unchanged. Full upstream supply removes the gradient and all schemes match the uniform solution. Whole-plane leakage errors for the current method on the coarse zero-inflow planes stay below 0.008% because downstream differences compensate.

The alternative reflects signed discharge about the prescribed inlet for reconstruction alone. At zero inflow the missing value is −Q₁. Actual inflow stays zero. The adjacent real cell supplies the other side of the gradient and the usual rate and capacity constraints apply. Coarse first-band errors fall to −0.022% and +8.69%. Refinement need not improve every local measure monotonically. On hill 381 the current first-band error changes sign by quarter spacing.

[All 360 cases](divide.csv) run for 48 days at 8 or 16/h. Five spacings, three inlet conditions and six treatments include the cascade, current calculation, reflection and three analytical substitutions. Storage and flux bounds hold and worst per-step balance residual is 1.13 × 10⁻¹⁶ mm. A preliminary 24-day check found some step changes above 10⁻¹⁰ mm. The day-48 maximum excursion from the start of that day is 1.09 × 10⁻⁶ mm for the current method and 4.49 × 10⁻⁶ mm across treatments. Treat the table as finite-time comparisons against a steady target. The tiny motion persists in some fine cases and strict stationarity remains unproven. Leakage is mm/h, outlet flux is mm·m/h per unit width and `l1_mm` is mean absolute storage error.

### Full histories

[Change only the first prediction](edge.py) in the archived distributed experiment. Use ten new 1980–2003 histories and their ten existing controls. [Profile means](profiles.csv), [420 profile-years](years.csv) and [paired increments](pairs.csv) cover 1982–2002. For each hill the 8/h comparison uses 10 or 12 surface strips, the 16/h sequence 20 or 24. Target spacing is rounded to fit the full profile. Each row below is coarse minus fine basal drainage in mm/year.

| Hill | Soil targets | Clock | Current | Reflected |
| --- | --- | ---: | ---: | ---: |
| 381 | 1 → ½ m | 8/h | 29.736 | 26.520 |
| 381 | 1 → ½ m | 16/h | 29.741 | 26.553 |
| 381 | ½ → ¼ m | 16/h | 19.711 | 16.684 |
| 681 | 1 → ½ m | 8/h | 5.334 | 3.663 |
| 681 | 1 → ½ m | 16/h | 5.344 | 3.681 |
| 681 | ½ → ¼ m | 16/h | 3.171 | 2.585 |

At 8/h reflection reduces the discrepancy by 11% and 31%. The coarser grid gives more basal drainage in all 21 years of every pair. At quarter spacing on 381 the total delivery gap even increases slightly in magnitude, from 0.473 to 0.480 mm/year. The largest daily surface change from reflection is +0.02169 mm on December 16, 1999. Basal leakage feeds groundwater. Count its subsequent discharge once in delivery.

[Profile reduction](profiles.py) checks zero divide inflow, identical cell areas, matched surface counts, complete calendars, WAT basal totals, all five water ledgers and hourly pass sums. In these tables `crest` is the first band's contribution to the whole-hill basal depth. The `flux` and `half` grids use 8/h. The `strip`, `halfstrip` and `quarter` sequence uses 16/h. All annual quantities are mm/year. Totals span the 21 evaluation years in mm.

The [nine days with surface export](wet_days.csv) on 381 in the earlier matched quarter and eighth grids have daily liquid-input differences below 0.000001 mm. Three occur in November 1995 with zero SWE. The fine grid opens each of the nine days with less total soil liquid. Daily input alone cannot explain this pattern. Hourly timing and the spatial distribution of wet layers remain possible contributors.

## Blackwood 61 · producer precision

Commit `59eea6c3` changes the distributed Wave-1 producer. It leaves the HBP reader, water routing, sediment physics, calibration and file schema alone.

**First production failure.** A release build at `6f09ce43` on the distributed two-year Blackwood 61 deck stopped on November 14, 1981 (day 318), OFE 318, minute 310. The Wave-1 check compared 2.2358301574495 × 10⁻³¹⁰ kg supplied with 2.23583015744783 × 10⁻³¹⁰ kg spent. The [experimental failures](../d6_coupled/guard.csv) occurred on different days because the drainage histories differ. The production deck still uses the shipped driver. Two repaired release runs completed 731 days with byte-identical output, five water ledgers within bounds and 5,616 event hours accepted by the original reader.

**Roundoff budget.** For the existing 440-operation estimate (four operations per 100 station intervals and eight per five classes), set u = 2⁻⁵³ and γ = 440u/(1−440u). Preserve the usual relative test γ(supply + spent). At underflow each rounded operation can instead incur half the smallest binary64 increment. Allow an additional γ × 2⁻¹⁰²² × max(1, width in metres) kg, accounting for kg and kg/m converted to kg. Scale the smallest normal value by width first. This is an engineering bound under the existing operation model. At 187.3 m it gives 41,206 increments versus previously observed maxima of 93 and 92. Regression tests check below, at and above the allowance, ordinary disagreement, nonfinite values and all three real failures.

**Interval allocation.** When any exported class is subnormal and the first and last chronological packets fall in one ten-minute bin, deposit the unsplit class totals there once. Retain water-weighted splitting across bins, the independent hourly sum and the original downstream packet transfers. At the exact end of an interval the packet belongs to that interval. Tests cover both sides of the boundary. No duplicate summary is overwritten.

[The two experimental replays](writer.csv) pass all 13,008 event hours. On December 21, 1981 hour 2, 73.796338 m³ carried 3.23209564 × 10⁻³¹⁴ kg. The original discharge record summed to 3.2320956 × 10⁻³¹⁴ kg, 81 increments short. The new interval sum equals the original independent hourly value exactly. Across both records 51 and 49 class entries changed, each difference below 8 × 10⁻³¹⁵ kg. All non-event payloads, event bytes outside the interval arrays, interval water, daily water and pass hashes agree with the prior bounded runs. The [original malformed probes](../d6_diagnostic/precision.py) still fail with HbpE015. This verifies serialization and arithmetic only.

The pinned openWEPP grid uses 101 points in `erosion/erosion_continuity.rs`. Its HBP validator checks the redundant payload. Native Forest `b96bfced` uses `fpm-src/hillslope_binary_pass_writer.f90` and `src/sloss.for`. Its older concentration record lacks this Rust distributed class allocation and Wave-1 guard. A native run cannot exercise this failure. No native source changed.

## Reproduction

Run from the repository root with the [project Python environment](../../../python.md). The plane benchmark needs only rustc and the checked-in D4, integrated and discharge sources. The histories require the local [D6 archive](../d6_coupled/README.md), the [diagnostic decks and negative probes](../d6_diagnostic/README.md) and the archived hourly reader from [D6](../d6/build.py). The archive paths are in [replay.py](replay.py). All runs write to fresh scratch. Allow memory for two simultaneous roughly 8 GB hills. The diagnostic build uses the D6 source based on 22a06dae with 0a429a26 face logic, assembled at a9b1dcc5. The two modified builds are separate.

```sh
set -eu
p=docs/work-packages/20261227_subsurface_hydrology
j=$p/d6_boundary
py=$PWD/.venv/bin/python
w=$(mktemp -d /workdir/scratch/forest-boundary.XXXXXXXX)
rustc -O --edition=2021 "$j/divide.rs" -o "$w/divide"
"$w/divide" >"$w/divide.csv"
cmp "$w/divide.csv" "$j/divide.csv"
"$py" -B "$j/replay.py" "$w"
"$py" -B "$j/toe.py" "$w"
"$py" -B "$j/edge.py" "$w"
"$py" -B "$j/profiles.py" "$w"

deck=/workdir/scratch/forest-coupled.JQmX9iGq/two_year/flux/blackwood/61/D/candidate/runs/p61.run.toml
for ref in 6f09ce43 59eea6c3; do
  mkdir "$w/$ref"
  git archive "$ref" Cargo.toml Cargo.lock src third_party examples | tar -x -C "$w/$ref"
  (cd "$w/$ref" && cargo build --release --locked)
done
if "$w/6f09ce43/target/release/wepp-forest-rs" hillslopes "$w/before/61" "$deck" --threads 1 >"$w/before.log" 2>&1; then exit 1; fi
"$w/59eea6c3/target/release/wepp-forest-rs" hillslopes "$w/production/61" "$deck" --threads 1 >"$w/production.log" 2>&1
"$py" -B "$j/verify.py" "$w"
"$py" -B "$p/d6/report.py"
```

The [verifier](verify.py) checks the expected parent failure, production pass volumes, archived file digests, two malformed records and decompressed payloads. The archived study ran in `/workdir/scratch/forest-boundary.no8bmbdr`. Its tracing and edge binary SHA-256 values were `a6afedc67e745d43e6470e5a513627af569c07b5cd0bf0cd5c4aff01edfe213d` and `7564d5b7681aaa8a094752037da697a0a0a8a49fa803402e19f99a17b888f96b`. Binary paths and test-only edits can change build hashes. Compare scientific outputs. All eight CSVs and the standalone HTML reproduced byte for byte on reduction and plane replay. Cargo formatting and the locked workspace suite passed with 724 passed and five ignored. Keep the long trials manual.
