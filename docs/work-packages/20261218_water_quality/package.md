# Daily hillslope water quality · revision 3

**Verified locally, 18 December 2026.** Implementation
`0677c6a97c88a5574029bd4f851e0e3623c1ca24` on `water-quality`.
The fetched remote HEAD was main at
`2420c25982133021a8a15c4aaa4d2c090f797ee6` (PR #16).
The [schema and measure inventory](../../run-files/v1/water-quality.md)
is the consumer contract. See the [editable selection](../../../examples/wq/outputs.toml),
[qualification script](verify.py), [input hashes](inputs.sha256) and
[compact comparisons](results.txt).

**Recommendation** — Ready for Forest review. Before release, qualify
the consuming software against the schema and mixed batches. Preserve
the [production CLI](../20261218_production_cli/package.md) selector
`water_quality.config`. The old proposed `inputs.wq` key and inherited
variables are unsupported. Planning references are WEPPpy
`8e219dd16cacfe284026b2d828b03a29dce4755c`, decisions R6/R9, ADR-0163
and the GL Dashboard contract. No downstream launchers, projects,
presets, binaries or releases were changed.

## Execution and boundaries

1. `runfile::Hillslope` selects one optional schema-1 manifest. Its
   `outputs` table selects native fields and levels. The run control
   continues to own diagnostic paths. Batch preflight reads selections
   in numeric ID order, checks paths including implicit budgets and
   builds the field union. The chemistry loader validates species and
   applicability in every command. A changed selection fails the batch.
2. `Simulation::add` uses the model geometry in f64 hectares, one area
   per OFE. The host validates a complete Gregorian forcing sequence.
   Crop stress feeds growth as before. The report reads the finished
   states after all OFEs have advanced on that date. The only additional
   observations inside transport are the actual limited donor withdrawals
   by layer. No pool differencing, rate change or special treatment
   of small fluxes was used.
3. Pinned Forest `4c46152ccd91a7de8a55fc417b9dbc20814c527e`,
   `src/wepp_wq/forest_wq_budget.f90`, assigns organic sediment N,
   sums organic and mineral sediment P and takes bottom loss at numsl.
   Rust `exchange_bound` moves fresh, active, stable, sorbed and fixed
   pools. Both the daily and source-tracked timed paths already total
   sediment P once. Rust `Flux.vertical` contains only internal movements.
   `Flux.bottom` supplies the two below-profile measures. The pinned
   openWEPP tree at ce22bcd2 had no matching Rust report.
4. `wq::report` requires the complete set of sites and layer shapes,
   finite applicable values and consecutive host day indices through the
   last date for every enabled hill. It passes typed observations to
   `Table<Wq>` in the existing staged dataset. Memory for observations
   depends on one day's layers and the projection width, with 4,096 rows
   per Arrow batch and at most 16,384 per row group. The serial driver
   holds each hill's selection for preflight. No old reports are read.
   CSV diagnostics remain outside the dataset transaction. Preserve
   them and supply new paths on retry if an earlier hill completed.
5. The next batch implementation must retain the schema union, coverage
   checks, per-hill selection, stable ID order and no-clobber publication.
   Consumers must filter levels, validate version, expected measures and
   calendars, and resolve pesticide IDs using the hill's own database.
   Keep legacy phosphorus separate. Neither pollutant routing nor annual
   outlet phosphorus can be inferred here. Parallel scheduling, failure
   policy, TotalWatSed3 and WEPPpy integration remain separate work.

## Reproduce

From this branch with a clean build, the adjacent Forest Git objects,
Python 3.12 and PyArrow 16.1.0, use a fresh scratch directory. The
parent here was built at clean checkout before editing and copied out
of target. The archive below reproduces it without changing the checkout.

```sh
set -eu
scratch=$(mktemp -d)
mkdir "$scratch/src"
git archive 2420c25982133021a8a15c4aaa4d2c090f797ee6 | tar -xC "$scratch/src"
(cd "$scratch/src" && cargo build --release --locked --bin wepp-forest-rs)
PARENT="$scratch/base"
cp "$scratch/src/target/release/wepp-forest-rs" "$PARENT"
cargo fmt --all -- --check
cargo test --locked --test run_files --test parquet
cargo test --workspace --locked
cargo build --release --locked --bin wepp-forest-rs
python3 -B -m unittest discover -s tools
bin="$PWD/target/release/wepp-forest-rs"
sha256sum "$PARENT" "$bin"
forest=/home/workdir/wepp-forest
python3 -B tools/replay_wq.py "$forest" "$scratch/parent" --binary "$PARENT" --washington
python3 -B tools/replay_wq.py "$forest" "$scratch/candidate" --binary "$bin" --washington
pkg=docs/work-packages/20261218_water_quality
py=/home/workdir/wepppy/.venv/bin/python
"$py" -B "$pkg/verify.py" "$scratch/parent" "$scratch/candidate" "$PARENT" "$bin" "$scratch/checked" > "$scratch/check.log"
awk '/^inputs /{print $3"  "$2}' "$scratch/check.log" | diff "$pkg/inputs.sha256" -
"$py" -B "$pkg/reference.py"
```

The last command uses the retained /home/workdir/wq-output-evidence
tables. [Reference arithmetic](reference.py) reproduced both six-value
2009 agriculture examples 221/222 and the 2000 three-OFE vertical N
0.06766666666666667 and P 0 kg/ha from WEPPpy's verify_annual.py
within its 1e-9 tolerance. These older observations test arithmetic only.
The current replay uses archived Forest inputs independently for each
Rust binary. The helper's historical --baseline expects a retired CLI.
No new Fortran equivalence or field validation is claimed. The
[rotation comparison](../20261212_wq_rotation/package.md) documents
remaining differences with native Forest.

## Build and history evidence

Linux x86_64, Rust/Cargo 1.92.0, package version 1.2.0 on both development
builds. SHA-256 values identify the measured local binaries.

| Artifact | Parent | Candidate |
| --- | --- | --- |
| Release binary | ea4b644b63f754e0d2dd8d729d0084c99e3d6956fc93c08d805cfb837699ad66 | 91ec95acb7932b851ab9bb89d404383b206597c71cf190c774742d208521b8d2 |
| Explicit manifest selection | Unknown field outputs | Validated and emitted |
| All-off batch | Seven standard tables, no WQ | Byte-identical, no WQ |
| Indian Head 2017, daily / ledger / layers CSV records | 365 / 730 / 7,300 | Identical |
| Indian Head native daily summary | Absent | 365 rows, 8,367 bytes |
| 22 complete replay histories | 100,414 species rows | All 48 daily, ledger and applicable layer files byte-identical |
| Six rotation controls | Same ledger histories | Plant, mineral N and full-period species budgets passed |
| Matched Parquet runs | Existing reports and requested HBP | Identical bytes, plus WQ |

Input hashes use SHA-256 over sorted lines of file digest, two spaces,
basename and newline in each runs directory excluding generated TOMLs.
The script also hashes the paired files by relative path. Large artifacts
stay in scratch. Indian Head H2.hbp SHA-256 was
`2c46147cb41d66dd7f856cee33c97c447c3e80fdbcd40c20f3acbd454cd27b10`.
Its WQ summary SHA-256 was
`ea0772e8be77de511d885b56edecf3b9896bf742ad3a202f990c982bcab55b41`.

Formatting, locked release build, 14 focused CLI/Parquet tests, 577
workspace tests and 46 Python tests passed. Four workspace tests
remain ignored for external agricultural and tile traces. The separate
P11 tile run below exercised chemistry. No manual peakflow campaign ran.

## Independent checks

Compare existing data byte for byte. CSV budget quantities have 17
significant digits. For independent f64 sums use relative 1e-12 or
absolute 1e-13 in reported units to allow accumulation and cancellation.
Use the existing audit's absolute 1e-10 kg/ha daily budget bound and
1e-12 scaled bound, and 1e-15 kg absolute or 1e-12 relative for links.
For whole-hill kg scale the local absolute bound by summed hectares.
The solubility comparison allows two f32 relative roundoffs for accepted
water depth. No model cutoff depends on any of these checks.

The verifier reads the complete ordered keys, physical dates, units,
descriptions, null masks, layer depths, pools and amounts. It checks
internal withdrawals against ledger vertical and actual lateral and tile
losses against layer sums. It reconstructs annual summary fluxes three
ways where detail is available, using summary dates, ledger OFEs and
independently selected top and deepest rows. It checks both directions
of mixed input order against single-hill output, inactive hills, a
two-pesticide deck, stale files and obsolete variables. Rust tests
cover malformed requests, duplicate diagnostic paths, a late missing
chemical file, retry and destination safety. The coupled spray pair
also preserved the carbon and surface CSVs.

The largest daily difference among the six fields was
1.734723475976807e-18 kg/ha. P11 (hourly 9002, KSFLAG 0, PMET,
groundwater and snow overrides) on 2000-01-03, Julian 3, gave
`vertical_n` 0.010099309899604576 against 0.010099309899604577
by independent summation. Existing parent vs candidate daily gaps
were zero. Full-period values follow in default column order, kg N/ha
or kg P/ha. See results.txt for unrounded values.

| History | runoff_n | sediment_n | vertical_n | runoff_p | sediment_p | vertical_p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Indian Head and spray, 2017 | 3.897508 | 0 | 0 | 0.046169 | 0 | 0 |
| P11, 2000–02 | 0.0033564 | 0 | 0.1843764 | 0.0635462 | 0 | 0.0041962 |
| P11 late, 2000–02 | 0.0033565 | 1.72372e-10 | 0.1843769 | 0.0635392 | 1.14338e-9 | 0.0042351 |
| Annual P1 storm, 2005–07 | 0.479702 | 0.080579 | 0.179815 | 0.002305 | 0.966484 | 0.001093 |
| Pullman soiln, years 1–30 | 77.937376 | 0.704476 | 5.016883 | 0.643878 | 0.489539 | 0.131392 |

Maximum absolute local residual in the 22 histories was 1.456e-11
kg/ha rounded up. Maximum scaled magnitude was below 6.64e-16.
The largest whole-hill daily absolute residual among the extra runs
was 1.905e-10 kg rounded up on Pullman soiln. Rotation period residuals
were below 4.781e-11 kg/ha. The upper OFE in the depth case used
six layers above two five-layer OFEs. Equal-area, unequal-area and
daily-balance controls also passed.

### Internal transfers

P11 has areas 0.024336, 0.012168 and 0.012168 ha. On 2001 day 350
the second OFE accepted 0.00021315385 kg dissolved pesticide and
exported 0.00037174641 kg. Its outgoing 126.117546 mm exceeded incoming
79.58534 mm on the same area, so the daily through fraction was one.
Local mobilization supplied the difference. Including both departures
as external sinks would double-count the passed mass.

The [MR-13](../20261216_mr13_operations/package.md) 72 mm pulse
ending at midnight on 2000 day 180 gives the following active ingredient
amounts in kg. Both links to OFE 2 opened empty.

| Path | OFE 1 departure | Accepted on June 28 | Pending at midnight and accepted June 29 |
| --- | ---: | ---: | ---: |
| Dissolved | 2.238692712073e-6 | 3.564764631794e-10 | 2.238336235609e-6 |
| Attached | 4.241764130415e-14 | 2.526489496323e-14 | 1.715274634092e-14 |

On June 28 OFE 2 exported neither load. It retained 2.90947344e-10 kg
in routed dissolved stock, leaving 6.55291190e-11 kg for soil intake.
Accepted attached mass settled, with zero closing suspension on OFE 2.
OFE 1 still held 8.16338138e-12 kg suspended. Both local stocks are
already in closing. After counting pending once and cancelling
internal transfers, peak whole-slope residuals were 4.28e-16 kg N,
6.51e-15 kg P and 7.04e-17 kg pesticide, rounded up.
The tile control exported 0.07184418 kg N, 0.00668402 kg P and
0.00156206 kg pesticide through drains across all three OFEs separately
from bottom and lateral loss. The P1 80 mm storm starting at 23:30 on
day 236 crossed into the application and harvest date, preserving day
237 grain 0.02842667 kg/m² and delivered N, P and spray of 4, 1 and
1 kg/ha.

### Size and timing

P11, 1,096 dates, same budget and layer CSVs. Seconds are single local
release batch wall times. Query ms are the median of ten PyArrow
reads after one warmup projecting and summing the six summary columns
with a level filter. Machine load and caches vary.

| Selection | WQ rows | WQ bytes | Batch s | Query ms |
| --- | ---: | ---: | ---: | ---: |
| Parent | 0 | 0 | 0.355 | — |
| Omitted | 1,096 | 27,085 | 0.355 | 2.320 |
| Explicit six | 1,096 | 27,085 | 0.359 | 1.860 |
| sediment_p only | 1,096 | 9,998 | 0.362 | — |
| Six + OFEs | 4,384 | 72,718 | 0.375 | 2.092 |
| Six + layers | 17,536 | 76,607 | 0.401 | 2.930 |
| Six + both | 20,824 | 84,897 | 0.390 | 2.774 |
| Expanded selection + both | 20,824 | 2,807,738 | 0.563 | 5.135 |

In results.txt, multi-0 through multi-6 follow the candidate rows above.
Annual and period series use default order, restricted to selected fields.
Peak kg uses ledger species IDs. Link kg lists date, receiving OFE,
dissolved input/output, attached input/output, routed, suspended, then
dissolved and attached incoming pending amounts. Largest daily pairs
give native then independent values.
