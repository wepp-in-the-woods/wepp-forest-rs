# Disturbed hillslope erodibility and peak flow

**Completed.** A change in peak calculation can invalidate the event
behavior of inherited erodibilities even when total runoff barely moves.
Many combinations recover the same cumulative delivery. **Keep the
Disturbed lookup unchanged** while testing [hourly infiltration timing](peaks.md).
The harness cannot establish how the original parameters were chosen
or which simulated peak best matches the field.

![334 slope and parameter combinations match the reference totals in both periods. Halving critical shear on sandy-loam forest misses all 11 reference events.](equifinality.png)

## A controlled peak comparison

[Hill 42](hill42.csv) is low-severity forest on sandy loam. Each row below
uses the same generated soil and management. The [native before-and-after
comparison](mixpeak.csv) isolates the commit introducing MIXPEAK. Its parent
and wepp_260430 give the same printed totals on this hill.

| Model | 100-year runoff (mm) | 100-year delivery (kg/m) | Peak on 12 April 2065 (mm/h) | Delivery that day (kg/m) |
| --- | ---: | ---: | ---: | ---: |
| wepp_260430 | 11,976.078 | 91.682 | 168.552 | 13.005 |
| Forest before MIXPEAK | 11,976.078 | 91.682 | 168.552 | 13.005 |
| Forest introducing MIXPEAK | 11,976.033 | 6.602 | 6.445 | 0 |
| Current Forest | 12,003.735 | 5.325 | 5.437 | 0 |
| Current Rust | 12,003.731 | 5.325 | 5.437 | 0 |
| Rust with April peaks entering erosion | 12,003.731 | 91.864 | 168.552 | 13.005 |

Across 60 distinct cases MIXPEAK lowered total sediment on 51, raised it on
seven and left two unchanged. Summed delivery fell 11.5% from 83,280 to
73,726 kg/m. The pooled change weights high-yield cases heavily. The later
default adds other changes. [Current Forest and Rust](baseline.csv)
sum to 71,242.93 and 71,243.01 kg/m. All three main models preserve
increasing or tied full-record sediment across severities in 24 of 24
soil and vegetation groups.

The [peak substitution](probe.patch) holds current runoff, soil state,
infiltration excess and cover fixed. In a second call to the production
erosion routine it sets duration to depth divided by April's reported peak.
This changes shear, transport capacity and effective duration together.
It retains the current result when either peak is zero or implied duration
falls outside 1–86,400 seconds. No alternate state feeds back. On 58,797
[eligible days with runoff within 1%](swaps.csv) of April, substituting
the peak reduced summed absolute daily sediment differences from 16,547
to 6,621 kg/m. The pooled mass overshoots April. Peak behavior explains a
large part of the difference and does not account for every change.

## How many parameter sets give the same answer?

The [96 WEPPpy cases](cases.csv) have 60 distinct physical inputs because
burned forest types share templates. Both main Forest binaries ran all 96.
Repeated native ELEMENT files matched byte for byte. Rust ran each distinct
input. The [grid](grid.csv) multiplies interrill erodibility Ki, rill
erodibility Kr and critical shear independently by 0.5, 1/√2, 1, √2 and 2.
These are exploratory factors. The 125 triples cover 7,500 case and
parameter combinations. Original Ki is in kg s/m⁴, Kr in s/m and shear in Pa.

We screened on 2000–2049 delivery within ±10% of a simulation target,
then applied the same band in 2050–2099. This is a chronological test
on one synthetic climate. Four inputs lack a positive target in both
periods and remain in the tables without relative scoring.

| [Results on 56 inputs](matches.csv) | Current Rust target | 260430 target |
| --- | ---: | ---: |
| Inputs with multiple training matches | 56 | 54 |
| With multiple training matches at ±5% | 54 | 38 |
| Candidate combinations matching training total | 685 | 560 |
| Also matching second-period total | 569 | 334 |
| Inputs with multiple Kr and shear pairs matching both | 41 | 31 |
| Matching both totals but missing more than half the positive test days | 29 | 70 |

The day score counts a hit within ±50% on dates with positive target
sediment. Extra positive days are recorded separately. The [best shared
triple](shared.csv) by training count matched 16 of 56 April totals and
retained nine. Even choosing retrospectively, no single triple matched
both periods on more than 11 inputs. The default matched both on five.

* **Hill 42** has five April matches in both periods. Each halves critical
  shear from 2 to 1 Pa, leaves Kr unchanged and varies Ki. All give the
  same result. Second-period delivery is 53.73 versus 57.26 kg/m. They
  miss all 11 positive days and add five. Substituting actual April peaks
  gives 57.17 kg/m and hits all 11. That diagnostic uses the target peaks.
* **Hill 4**, high-severity clay-loam forest, shows a tradeoff even against
  Rust itself. Doubling Kr and multiplying shear by √2 with unchanged Ki
  gives 3,432.5 versus 3,462.0 kg/m in the second period. Only 196 of 626
  positive days match. See trial 73 versus 62.

The [Blackwood check](../20261214_blackwood_floods/package.md) finds much
less sensitivity to April peaks in its two winter floods. Use observed
storm peaks and sediment together for a future fit.

## Replay

Run `bash docs/work-packages/20261214_disturbed_equifinality/run.sh` from
the Rust root. Defaults use /workdir/wepppy with its virtual environment
and /workdir/wepp-forest as an object store. See [stage.py](stage.py)
for the WEPPpy tests/disturbed harness, 9002 profiles, shared hourly
sidecars and McKenzie 2000–2099 climate. Hashes omit soil build dates.
[Source timing and plots](peaks.md) use the same runs.

* Rust 20c1661b8a0c6e6513a010e713e9131e36616aa5 and WEPPpy
  32d8efa320e54a017a879e7b6a1c09d670e8b478. The runner checks the
  SHA-256 of WEPPpy's wepp_260430_hill binary.
* Verified Forest remote default 23918d27f54dde8e45ee55b244080f1091fec517.
  [MIXPEAK comparison](mix.sh) uses f24c957e3633898e0fd4cbbea5ae08c781f29dba
  and 803db03292e8145346b4506640b243c845856fec.
* Single-OFE daily keys use calendar year and Julian day. Native ELEMENT
  reports runoff, peak and sediment at 0.001 mm, mm/h and kg/m. Missing
  event rows count as zero reported delivery and peak. Rust uses daily
  output at native printed precision. The [largest current differences](largest.csv)
  were 0.000620 mm on H56, 0.001079 mm/h on H44 and 0.000525 kg/m on H36.
* Both observers preserve release daily output byte for byte. Grid
  evaluations check unchanged rill width and exact central delivery.
  [Independent full-deck runs](check.py) changing Ki, Kr and shear by
  0.5, 2 and 0.5 reproduced all daily water, peak and delivery columns
  used in the check on every distinct input. No model code changed.
