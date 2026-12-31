# D6 in the distributed hillslope driver

28 December 2026 UTC · [Package and D7 handoff](../package.md#current-handoff) · [Mechanism and field results](../d6/lateral-flow.html) · [Run-file migration](../../../run-files/v1/README.md#distributed-hydrology-migration)

**Decision.** Starting at `71ab126c`, every hillslope with `distributed_hydrology = true` uses D6. At that revision omission selected standard hydrology. [From `e2b06c0a`](defaults.md), omission selects distributed D6 and hourly snow. Request standard hydrology explicitly with `distributed_hydrology = false`. There is no drainage selector. Use `dc39d2d6` to reproduce the previous distributed implementation. Rebuild all participating passes from the first day before watershed routing.

## What the driver does

The [driver](../../../../src/continuous/driver.rs) keeps one soil column per original OFE. Each OFE supplies its own slope, area, vegetation and soil. Surface strips retain the 2 m target. At each hour the surface calculations submit accepted infiltration in slope order. The [D6 calculation](../../../../src/continuous/d6.rs) advances all columns through eight equal intervals, then the driver publishes soil return and updated infiltration room. The last hour retains the daily evaporation and uptake order. Single-OFE peaks and water quality retain full hydraulic histories. Multi-OFE erosion without chemistry keeps the outlet water and timing it consumes.

The [soil calculation](../../../../src/continuous/soil.rs) uses the prepared bottom up to 1,800 mm, including any partial cell. Two adjacent half cells in series set vertical conductivity. Mobile liquid above ice-adjusted field capacity feeds vertical and lateral losses together. The lateral capacity uses the layer conductivity, frost adjustment, thickness, OFE grade and length. Older 2006.2 and 7777 soils supply anisotropy in the footer. The analytical cascade operates everywhere the bounded integrated face correction lacks identical neighboring properties or exceeds its Courant limit. This check selected the cascade at [all 1,179 opening layer positions](../d6_speed/opening.csv) in the research panel.

Water crosses an OFE boundary as volume distributed by depth overlap. Deeper flow goes into a shallower receiver’s bottom cell. Daily chemistry uses the same overlap for incoming mass. A separate [surface-ice check](../d5_thaw/README.md) supports thaw from above when no lower frost front exists. These changes belong to the distributed model. Earlier producers may already have extended a profile. Read the [soil migration notes](../../../run-files/v1/soil.md#computational-depth) before comparing depths or preparing chemistry.

## Verification

The [75 individual hills](panel.csv) reproduce the [D6 archive](../d6/records.csv) on original geometry. Start in January 1980 with the [fixed calibration](../controls.md#development-panel). Run 44 Cedar hills through 2003 and 31 Blackwood hills through 2025. No network routing or fitting enters this comparison.

| Check | Result |
| --- | --- |
| Archived WAT, pass table and HBP hashes | 225 of 225 verified |
| HBP and pass tables | All 75 pairs byte-identical to experimental D6 |
| Surface, soil, surface link, lateral link and whole-hill balances | All 375 records identical. Largest absolute whole-hill drift 4.25 × 10⁻⁸ m³ on Blackwood 141 |
| Distributed output files | 615 of 825 byte-identical. All other differences limited to two reporting fields and manifest hashes |
| [Standard controls](standard.csv) | All 55 files identical to the parent on Blackwood 101, 561 and 581 and Cedar 381 and 741 |
| [Repeat with the final release build](repeat.csv) | All 825 files and all five balances per hill matched the integration build |

**Why two fields differ.** The archived experiment reported pore capacity as the sum of the liquid upper limit plus wilting-point water. The production writer uses each layer’s current porosity times thickness. These can differ after consolidation and through rounding. On Blackwood 481, OFE 1, January 1, 1980, `ProfilePorosityCap` was 146.289855 mm in the archive and 147.567712 mm in production. The 1.277857 mm difference equals the panel maximum. `TSMF` uses total water divided by that capacity, bounded to [0, 1]. The largest fraction difference was 0.008479 on Blackwood 501, OFE 5, January 12, 1980 (0.997460 versus 0.988981). The replay checks that ratio in each differing table, verifies manifest hashes, and compares all remaining columns exactly. Water stocks, flows, snow and sediment outputs agree.

**Runtime.** Summing the 75 single-worker elapsed times gives 1,871.18 s with 1,866.64 CPU s and maximum individual RSS 94.9 MiB. The [previous compact experiment](../d6_speed/README.md) used 1,874.76 s and 94.6 MiB. Those panels ran at different times. Their sums describe work under concurrency and cannot predict watershed wall time. The final repeat took 1,824.94 summed seconds and 94.9 MiB peak RSS.

In the [matched comparisons](paired.csv), Blackwood 581 took 63.56 s and 93.0 MiB with original D6 and 56.51 s and 70.8 MiB after integration. Cedar 741 used 250.98 versus 185.33 CPU s and 209.2 versus 70.9 MiB. The original Cedar run briefly shared a core with a preliminary replay, so avoid comparing elapsed time for that pair. Three trials on the shorter Blackwood hills gave median elapsed times of 5.02 versus 4.67 s on 101 and 6.02 versus 6.20 s on 561. The faster implementation varied across trials on both hills. Treat those differences as unresolved.

The workspace suite passed 733 tests with five ignored. The four clock tests and seven subhourly checks passed. The subhourly harness needed an updated soil-reader patch and separate checks for two McKenzie storms. Both the parent and integrated standard builds generated exactly the same 366-day CSV. The three-OFE chemistry regression compares lateral mass across unequal areas for 3,294 daily species records. The isolated-ice regression varies the lower temperature and checks conservation across the fine soil cells. A two-OFE CLIGEN test exposed a subnormal evaporation overdraw on day 72 of 2020. Clamping the distributed debit to the available liquid prevented a negative stock of about 1.5 × 10⁻³²³ m.

## Reproduction

Use the project Python environment, Linux CPU affinity, GNU time and the local [original D6 archive](../d6/README.md). Run the commands from the repository root at the evidence commit. The parent executable can be built in a scratch copy. The archived D6 binary is a separate research executable. Only that binary receives research control files. Each destination must be new. The release binaries used rustc 1.92.0. SHA-256 for the initial panel and matched trial 1 was `0f9090937191e5288c673b10c75eccad5d86339f9389980d966a4dfca828d7a5`. After adding tests the rebuilt executable `e08db8e0dda99ced8c94b7b32fc5c4293a36094ca346030bf009fe1b91d8d947` produced the repeat, standard checks and short trials 2 and 3. The parent hash was `f6dfd1da2f9a9d4d5eb59ed1c1981c681fbc40f7ec64c41002ff094bf46ddaa8`.

```sh
p=docs/work-packages/20261227_subsurface_hydrology/integration
a=/workdir/scratch/forest-d6.jbgPoGgb
w=$(mktemp -d)
mkdir "$w/old"
git archive dc39d2d6 Cargo.toml Cargo.lock src third_party examples docs/run-files tests/fixtures | tar -xf - -C "$w/old"
cargo build --manifest-path "$w/old/Cargo.toml" --locked --release --bin wepp-forest-rs
cargo build --locked --release --bin wepp-forest-rs
old="$w/old/target/release/wepp-forest-rs"
bin=target/release/wepp-forest-rs
taskset -c 4-19 .venv/bin/python -B "$p/replay.py" "$a" "$w/panel" "$bin" "$old" panel
taskset -c 0,3,20,21,22 .venv/bin/python -B "$p/replay.py" "$a" "$w/control" "$bin" "$old" standard
taskset -c 0,2,3,20,21 .venv/bin/python -B "$p/replay.py" "$a" "$w/paired" "$bin" "$old" check
for trial in 2 3; do
  taskset -c 0,20 .venv/bin/python -B "$p/replay.py" "$a" "$w/short$trial" "$bin" "$old" short
done
```

[The runner](replay.py) writes a checks.csv in each destination. CPU assignments are examples for this host. Timings include I/O. Keep long replays manual. Verify with `cargo test --workspace --locked`, `cargo test --locked --test subhourly_clock` and `.venv/bin/python -B tools/test_subhourly.py -v` on committed source.

D7 will evaluate routed Blackwood and Cedar. Neither the performance test nor output agreement establishes observational skill, sediment accuracy or applicability to fire treatments.
