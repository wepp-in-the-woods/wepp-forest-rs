# S7 · Blackwood multiple-OFE replays

**22 December 2026. All 15 previously failed hillslopes completed
1980–2025 in the corrected S7 build.** This check covers the failed
subset only. Watershed routing and evaluation against observations remain
pending. [Full-period results and input hashes](blackwood.csv)

## Three failure cases

WEPPcloud job `3316ad3e-8915-43c4-a8d8-ccf871618ef3` used the standard
Rust 1.3.3 hillslope model (`65990305`). Of 601 hillslopes, 586 completed.
Fourteen stopped on export without water and one on ENRICH class supply.
Three of the four 19-OFE hillslopes succeeded. The job published no
hillslope batch, so no watershed comparison is available.

The [fixtures](../../../diagnostics/hillslopes/cloud/gr/graceful-ratification/wepp/runs)
preserve the production TOML, climate, slope, soil, management and shared
sidecars. Each uses hourly water balance from January 1980 through December
2025. Only the scratch copies enable distributed hydrology.

| Hill | OFEs | Standard Rust 1.3.3 | S7 before correction (`845105ec`) |
|---|---:|---|---|
| 169 | 19 | 1981/353 hour 2, OFE 16. Export of 4.804333156541403e-6 kg/m without flow | Completed |
| 513 | 7 | 2005/356 hour 10, OFE 6. ENRICH required 1.2333350469236664 normalized load from 1.226812727273891 | Completed |
| 202 | 17 | 1996/138 hour 15, OFE 2. Export of 2.012195800860242e-7 kg/m without flow | 1982/175 minute 0, OFE 11. Rate integral failed |

All three standard failures reproduced from day one. The S7 failure is
distinct from both production failures. The correction applies only to
distributed hydrology. The original WEPPcloud job and default solver are unchanged.

## Why H202 stopped

In the first minute of June 24, 1982, OFE 11 received 0.0023206869780191047 m²/s
of clear runon. Only 9.674830752034194e-8 m²/s left. The normalized
load rose steeply near the inlet, then declined through deposition.
The exact mass balance passed. Independently integrating the rates over
eligible station intervals gave an error above the 0.5% limit at every
spacing allowed by [S2](../20261222_s2_wave1/methods.md#spatial-check-at-fixed-sediment-time).

With identical inlet and forcing, the original RK4 step at 100, 200
and 400 intervals hit the interrill floor on the first step in both
Rust and Forest. At 3,200 intervals, Forest `b03b7b64` `src/runge.for`
gave a first normalized load of 9,991.99121 in single precision and Rust
gave 9,991.99271635. The focused test retains this comparison. Its
operands omit enrichment to isolate the spatial solve. The complete
replays include enrichment and class routing.

| Intervals | Relative rate error | Gross detachment (kg/m) | Outlet (kg/m) |
|---:|---:|---:|---:|
| 100 | 0.006024 | 6.65201e-6 | 2.05297811e-9 |
| 200 | 1.1891 | 7.99524e-6 | 2.05297828e-9 |
| 400 | 7.5784 | 1.07872e-5 | 2.05297847e-9 |
| 800 | 0.39109 | 3.02354e-5 | 2.05297872e-9 |
| 1,600 | 0.0090062 | 3.03983e-5 | 2.05297872e-9 |
| **3,200** | **0.00057900** | **3.03999e-5** | **2.05297872e-9** |
| 6,400 | 0.000036740 | 3.04018e-5 | 2.05297872e-9 |
| 12,800 | 0.0000023058 | 3.04021e-5 | 2.05297872e-9 |
| 25,600 | 0.00000014427 | 3.04021e-5 | 2.05297872e-9 |

Only a failed rate check at 1,600 intervals now starts a second set of
four halvings. This reuses the existing refinement rule and bounds the
work on exceptionally steep profiles. Choose the coarsest passing
solution confirmed by every finer trial in that set. A failure at 25,600
or any unrelated error still stops the run. Both tolerances, erosion laws,
hydraulic mesh, water clock and 100 reporting intervals are unchanged.

## Verification

An instrumented replay of H202 extended every retry through 25,600
intervals. Three calls needed refinement over 46 years. Only the first
needed the second sweep. All H202 files from the release build matched
this diagnostic replay byte for byte. All H169 and H513 files matched
the parent S7 results, as did the 90 outputs and two chemistry budgets
of the [eight original qualification histories](package.md#paired-wall-times).
The maximum daily difference and the change in period totals were zero
on these completed controls. The parent produced no complete H202 series.

The corrected executable had SHA-256
`4c4c4dc9095ff26e3c1913806e4d520d0e00a6bad65a9957ffbdfc1fbee1bff5`.
Each hill ran in a separate process. Strict HBP decoding passed on all
15. The [comparison reader](comparison/build.py) checked 252,030
hill-days and 1,965,834 OFE-days for complete coverage. Runoff, peak
and sediment values were finite and nonnegative. The CSV sums daily
pass runoff volume and volume times the five summed concentrations.
Input hashes use the [archive convention](../../../diagnostics/hillslopes/README.md#provenance)
before enabling distributed hydrology.

The focused test failed on the parent with `erosion.wave1.flux_closure`
and passed in 0.07 s in the debug build. The locked Rust workspace
suite passed 658 tests with five ignored. All 59 Python tests passed.
The full-history checks remain manual.

## Manual replay

From the repository root, use fresh scratch space. To reproduce a
standard failure, run the unmodified staged control with the
[1.3.3 release](../../../release/records/wepp_forest_rs_261222.json).
For the previous S7 stop use the distributed control with `845105ec`.

```bash
set -eu
cargo test --locked --lib h202_steep_inlet
cargo build --release --locked
w=$(mktemp -d)
decks=cloud/gr/graceful-ratification/wepp/runs
for id in 169 513 202; do
    deck=$(.venv/bin/python -B tools/stage_hillslope.py "$decks/p$id.run.toml" "$w/$id")
    sed -i '1i distributed_hydrology = true' "$deck"
    target/release/wepp-forest-rs hillslopes "$w/$id/result" "$deck" --threads 1
done
```
