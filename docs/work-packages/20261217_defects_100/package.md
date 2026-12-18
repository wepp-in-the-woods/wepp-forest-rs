# Follow-up to the 1.0.0 comparison

**December 17, 2026 · Rust fixes verified on `defects-100`**

[Five deferred questions](../../backlog/20261217-release-comparison.md) · [Approved 1.0.0 report](../../release-notes/wepp_forest_rs_261215/README.md) · [Historical review](../../release-notes/wepp_forest_rs_261215/planning/pre-draft/review.md) · [Reproduction](methods.md)

Three failures reproduced on parent `224205b`. Rust [7a6beff](../../../src/continuous/soil.rs) fixes invalid cropland height, overdrawn soil layers and a deposition endpoint that could create sediment. The Wilke nitrogen and gauge checks support keeping the existing model settings. The 275 records in the report are a history of Forest changes, including repairs, tools and reversals. The approved report and binaries remain unchanged.

The earlier [midnight and pass corrections](../20261216_midnight_acceptance/package.md), [Grand Lake water balance and suspended sediment work](../20261216_science_110/package.md), [1990 Cedar transport ratio](../20261216_blackwood_cedar_110/cedar-298.md), [five-minute peak reporting](../20261217_peakflow_suite/integration.md) and [R3 channel exchange](../20261217_default_r3/package.md) were already on the parent. Differences in supported soil horizon counts, missing features and fit to observations alone do not establish a defect.

## H036 · Maximum plant height

The native management reader now checks every cropland scenario before a hillslope, channel or `inputs` check can consume it. HMAX must be positive and finite after conversion to the single precision used in growth and harvest. The error names the file, crop number, crop name and value. This also covers an initial residue reference or later rotation. The executable reads positional management records. The separate YAML library entry point is outside this path.

In the [Palouse barley control](barley.csv), the parent accepted zero height and eliminated all runoff. At −1 m it wrote 346 days before failing. Both now stop before daily output. The valid 1 m crop still produces 3.1936673 mm annual runoff and 0.76876116 kg/m² of grain on day 227. All 365 daily records match the parent. The historical 6.9348062 mm figure belongs to 1.0.0. The beta rejects both invalid crops despite returning status zero.

## H062 · Hourly withdrawals

[Column withdrawal](../../../src/continuous/soil.rs) now checks the requested amount against liquid water across the profile before updating a layer. Ice is unavailable. An unfunded request returns an error with time and location and leaves the stocks unchanged. The weighted surface share is followed by deeper donors in order, then any liquid remaining in the first layer. The allocation uses double precision until the stocks are written. Positive infiltration and daily behavior are preserved.

With 0.1 and 1.0 mm in the first two layers, a 0.4 mm demand previously left −0.1 and 0.8 mm. Both Rust and Forest now give 0 and 0.7 mm on the matched inputs. A 1.2 mm request fails. The direct tests also cover exact exhaustion, neighboring representable values, deeper donors, the surface revisit, ice and nonfinite inputs. Instrumenting the parent hillside call found zero negative inputs in 438,992 hourly OFE-days across 168 histories. This establishes a routine-level defect. There is no measured effect from that path in this sample.

## Cedar 298 · A small positive rate extended deposition too far

With bedrock conductivity at one eighth and Kcb 1.00, the original Rust executable stopped on OFE 3, day 341 of 1993, hour 19. The current full history finishes because it reaches the hour with different forcing. On the original inputs the parent [continuity solver](../../../third_party/openwepp/erosion/erosion_continuity.rs) still failed. This case has a positive transport ratio of 0.00320088921. The 1990 small-ratio change cannot resolve it.

At the start of the second segment the dimensionless position is 0.1999. The trial at 0.2099 gives a rate of +0.0008775634, within the former absolute tolerance of 0.001. Deposition had ended much earlier. Using the trial implied a load of 0.000570536836073365 against the following available class loads, all dimensionless.

| Class 1 | Class 2 | Class 3 | Class 4 | Class 5 | Sum |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.00004181058943 | 0.00020790428345 | 0.00027083929213 | 0.00002697872967 | 0.00001643562579 | 0.00056396852048 |

The old exit exceeded supply by 0.00000656831559. The enrichment guard correctly rejected it. On increasing flow Rust now bisects the wet bracket to adjacent coordinates on either side of the rate zero. Decreasing flow retains its previous solver. At the corrected exit, 0.2001561316921051, the load is 0.000510381708 against 0.000510646835 available. Native DEPBIS returns 0.2001561373 in single precision. The [full-hour test](../../../src/continuous/erosion.rs) independently bounds every outgoing class by interrill supply and checks that the fractions sum to one.

Replacing only `wave1_depend` in a scratch copy of 1.0.0 allowed all 26,298 OFE-days to finish. That hour delivered 1.24680222 × 10⁻⁷ kg/m. The entire day delivered 0.2541611743 kg/m on OFE 3. On the current history the day received 30.555557 mm instead of 55 mm and exported zero sediment. The full current daily output and Forest-layout pass matched the current parent byte for byte. A completed current history alone would have missed the defect.

### Confirmed native Forest defect · Investigation halted

On the Forest remote default `wepp_260430_negmeltfix_comparator` at `75d31795e07b82c3b991dbe50c8bbc3a792fe76f`, the [matched driver](cedar.f90) for that same 1993 hour reproduces the violation in `src/depend.for`. DEPEND accepts x = 0.2099000067 with positive rate 0.000877563586. The implied exit load 0.0005705368694 exceeds the available 0.0005639685490 by 0.0000065683204. The native DEPBIS helper on identical inputs instead leaves 0.0005103817321 from 0.0005106468588 available. These are dimensionless segment calculations. No full native watershed impact is inferred.

The Rust correction is verified. No Forest files were changed. The next action is an owner decision on a separate Forest repair. See the [commands and source revision](methods.md#cedar-segment-and-full-histories).

## Replay impact

All 187 previously completed paired hillslope histories ran from the first day. Of 485,379 OFE-days, nine rows changed in three hourly road histories, all in `sed_leave_kg_m`. The [largest daily changes and full-period sums](roads.csv) include each affected OFE. The largest magnitude was 2.44078 × 10⁻⁷ kg/m on road-cap OFE 2, simulation year 16, day 356. The beta ELEMENT precision is 0.001 kg/m. No other daily field changed. All 19 daily-mode histories were byte-identical.

## Wilke · Where the nitrogen went

The [nitrogen balance](nitrogen.csv) separates the 1,800 mm profile from the 1,219.2 mm sample. Between harvest close on August 15, 2023 and April 15, 2024 the full-profile nitrate gap grew from 0.82 to 19.30 kg N/ha. Rust nitrate fell by 15.30 kg N/ha while the beta gained 3.18. The accounting below is in kg N/ha.

| Change or transfer after harvest | Forest beta | Current Rust |
| --- | ---: | ---: |
| Fresh organic N in soil | −13.47 | −2.98 |
| Active organic N | −2.73 | +12.86 |
| Stable organic N | −0.91 | +0.76 |
| Surface stock | No separate report | −5.43 |
| Gas loss | 14.17 | 10.67 |
| Nitrate loss from bottom | 0 | 0 |
| Change in total N inventory | −13.81 | −9.86 |

Rust harvested 49.26 kg N/ha and returned 12.316, of which 3.355 went to roots and 8.961 to surface shoots. There was zero further uptake through April 15. Net immobilization exceeded mineralization by 5.23. Gas losses were smaller than the beta's and neither model exported N through the bottom. The contrasting organic pool changes explain how less nitrate can coexist with more retained total N.

A controlled rerun placed all returned plant N in the first soil fresh pool at harvest. The sampled April nitrate **fell** from 31.98 to 23.05, further from the beta's 51.03. Immobilization rose from 18.57 to 30.54. Moving the N alone cannot reproduce the beta. The full two-year ledger closed within 10⁻¹¹ kg N/ha per day in both Rust runs.

[Sampled depths and cross-checks](field.csv) show lower spring nitrate in both Pullman variants and lower December nitrate at Indian Head. They have different crops and management. Keep the existing chemistry. A useful next investigation would compare mineralization and immobilization on identical daily residue carbon, moisture, temperature and pool states.

## Blackwood and Cedar · Estimated gauge dates

[Gauge scores](gauges.csv) use the historical evaluation windows and unchanged settings. Routing the archived 1.1.0 passes through the updated water path matched all 13,515 daily outlet volumes from 1.1.0 exactly at text precision.

| Basin | Full sample bias | Excluding estimates | Estimated dates | October–March bias, full → unflagged |
| --- | ---: | ---: | ---: | ---: |
| Blackwood | −6.02% | −7.50% | 322 of 2,464 | −29.96% → −38.43% |
| Cedar | −2.20% | −2.79% | 145 of 3,194 | −4.83% → −5.50% |

All excluded Blackwood dates were in October–March. Cedar lost 86 dates in that season and 59 in April–September. Retain both samples and report the season. Model areas are smaller than gauge areas in both basins. No parameters or area factors were fitted.
