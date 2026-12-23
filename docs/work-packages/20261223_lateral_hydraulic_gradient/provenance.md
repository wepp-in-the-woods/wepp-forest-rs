# Reproduction and evidence

The [constitutive choices](assumptions.md) accompany the [results](README.md). No production integration, change to S9, or watershed recalibration was performed. The report contains its own data. Open compare.html as a local file in a current browser with DecompressionStream. No network is required.

## Commands

The default [replay](replay.sh) uses the archived Blackwood state traces, two compact archive extracts and the Rust repository history. It requires Cargo, Git and the [project analysis environment](../../python.md). From the repository root run

```sh
uv run --locked --group analysis bash docs/work-packages/20261223_lateral_hydraulic_gradient/replay.sh
```

The script prints a fresh scratch location, runs both precision paths, verifies the results against the stored CSVs and generates compare.html there. The full hourly layer files and intermediate tables described below are regenerated in scratch. The branch retains selected CSVs and the original standalone HTML. Timings will vary. Use the original toolchain for byte comparisons. With `--check` the script runs only the hydraulic limits, perched-flow checks and matched Blackwood restarts and compares the limit and matched files.

For the original end-to-end study on forest, including generation of the inputs and comparison against openWEPP, run this from the work-package directory.

```sh
bash run.sh
```

[run.sh](run.sh) creates another scratch directory. It uses the local repositories and the full terrain, climate and management archive, verifies the input hashes, reproduces the two Coweeta CSVs and runs the independent openWEPP probes, six historical observer runs, column tests, analysis and browser checks. PDFs and source decks are excluded.

Python 3.12.3, pandas 3.1.2, NumPy 2.5.5, rustc and Cargo 1.92.0, Intel Xeon E5-2697 v2. Rust column tests use the release profile with LTO disabled and 16 codegen units, one test thread. The observer uses the normal release profile. The optional browser check in run.sh uses a separate installed Playwright and Chromium 1217 browser cache only for offline UI verification. Costs vary by machine and run.

## Source revisions

- wepp-forest-rs `79a14fcfcb8f61d08269d4b95d535eaa257c793a`. The reference script under `docs/work-packages/20261223_blackwood_diagnosis/lateral/` archives `82b081a8c3ad21ff139d1642ecf31bc1d7135fe2`. No diff in src, Cargo manifests/lock, examples or third_party between them. The original probe ran before replacing its appended test with the new scratch tests. Both committed CSV files reproduced byte for byte. The new probe uses soil.rs at 79a14fcf. No flags were added to any shipped binary.
- openWEPP main `6a5da664d206070706752e6764986eb5347bf91e` and pin `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`. The tested percolation and debit equations agree. Both tests compile in separate archives.
- wepppy `ef5fa09bcb5f9050331274dc59f9f7b14ed88259`. Forest checkout `b03b7b644b81e961e775778fec672f6aa5e6e8e7`. Existing 260430 evidence in lateral/README.md refers to `dac3c950d8b16cc73774bf5ce2e7e11f80baac70`. No new Fortran execution or changes.
- Blackwood root `/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration`. For each S or D run, [inputs.csv](results/inputs.csv) identifies the seven inputs under spring/full/{standard,distributed}/runs by SHA-256. Records from January 1980 through December 2025 used the archived hourly balance configuration, unchanged climate and soil overrides. [extract.py](code/extract.py) verifies the checksums of lateral/hourly.csv and lateral/ofe.csv before retaining the relevant S and D fields. The observation code adds logging to driver.rs using the existing Flow records. Actual replay ledgers are in raw/[SD]*.log.
- Local dissertation `/workdir/wepppy/docs/wepp-feature-lineage/references/oztekin-2000-wepp-wtm-dissertation.pdf` SHA-256 `ff8ed70f3f5f7a104439c18444b62d13725df69530a0f82de515a65f5c04ffc9`. Local paper `/tmp/boll2015.pdf` SHA-256 `0b77b7a318ed89d31aa74fd66cb3cdcc16baf368e21387c94b6043faa302ae79`.

## What was recovered

The openWEPP coupled-time package at `docs/work-packages/20260820-coupled-time-authority-implementation-001/package.md` line 169 points back to `093e172c5008f8713f170445dff514e439961dda`. That commit is a draft of persisted restart authority. I could not recover a standalone Richards assessment from that snapshot, main or the pin. The main roadmap (docs/ROADMAP.md line 38) defers SC-RICHARDS-001. SC-COUPLEDTIME-001 under docs/specifications/science-contracts/contracts (lines 41, 218, 537, 553 and 670) describes clock, transactions and restart. The reference step-halving demonstration exercises that machinery. The file references/deepresearch/richard-green-ampt-model-implementations.md surveys methods. None of these supplied an executed Richards exchange equation for this investigation.

In `crates/openwepp-hillslope-orchestrator/src/direct_runtime/subsurface.rs` on main, compute_r4m_percolation (around lines 518–544) sweeps bottom up within lane substeps. For interior layers route_percolation_layer (1324–1352) attenuates the daily limited transfer by √(1 − min(lower storage ratio, 0.95)) before dividing by the substep count. In a 30 mm excess test with 24 steps, ratios 0, 0.75, 0.95 and 1 gave 1.2500, 0.6250, 0.2795085 and 0.2795085 mm in both builds. This rule still transfers into a full layer. The separate lateral pass (around 610, run_lateral around 1684 and withdraw_top_down around 2080) exposes the donor error documented in the study. See [probe](code/open.rs) and [main](results/open-6a5da664d.txt) and [pin](results/open-ce22bcd.txt) outputs.

Öztekin (2000), printed p. 113, reports large drainage overprediction and implausible rapid water-table response in a silty clay example. On pp. 137–138, Eq. 5.21 integrates the equilibrium deficit relative to saturation above a water table. Inverting that drained-volume relation gives water-table depth from storage. On pp. 138–139, Eqs. 5.22–23 instead integrate conductivity over matric head, yielding matric flux potential with dimensions of area per time, used for a steady upward flux versus depth. The root-zone and PET treatment on p. 140, optional tabulated retention and depth relations on p. 141 and Toledo soil functions on p. 149 reinforce the dependence on material data. Neither relation gives an hourly exchange law between two arbitrary cells. Only the conductivity integral motivates the secant sensitivity.

[Boll et al. (2015)](https://doi.org/10.1111/1752-1688.12294), pp. 333–338, Eq. 1 gives a linear drainable fraction and the text gives vertical priority and layer-specific anisotropy. The printed equation starts at field capacity. Rust uses an entrapped-air increment above it. The paper leaves the exact connectivity test and debit ordering unresolved. Table 1 and pp. 334–336 describe the covered plot. Fig. 4 on p. 337 describes model wetting with a different soil estimate. Table 3 concerns changing horizontal OFE geometry. It cannot validate a vertical split. Other source and equation locators are in [assumptions.md](assumptions.md).

## Data dictionary

Depths are metres in CSV unless named otherwise. Geometry keys depth and split are mm, n is internal steps per hour, refine subdivides each of the four lower layers, and steps counts vertical sweeps. Hour and layers are one-based. Zero onset means no positive lateral flow in the window. S uses f32 stock arithmetic, D uses f64 stocks. Several input and mapped soil fields remain f32 in both. The face root solve uses f64 in both. The viewer rounds traces to float32 mm, retains full summary values to display precision and computes displayed cumulative curves from those traces. Use the CSV files for balances.

- comparison.csv combines both summary files. Lateral, return, deep and closing are whole-run terms. Initial and closing include wilting water. Recession is lateral during hours 361–480 of steady. Last24 is export in the last day. Max_error is the largest absolute cumulative imbalance at any hour. First5_pct is the fraction of export in hours 1–120. Plot area is 13.5 m².
- layers_S/D.csv contain every six-layer steady budget. Opening, prelat and closing are above wilting, sat is prelat / capacity. Down and up leave the named layer during vertical exchange. Back is upward excess afterward. Deep is a diagnostic subset of down. Overflow is surface return. Direct is the geometric share of the imposed input. Eligible denotes support and threshold before debits. Debit is actual lateral withdrawal. The same_hour files restart from control each hour. first.csv, onsets.csv and snapshots.csv select key rows. check_* are independent maximum layer residuals and precision bounds.
- checks_S/D.csv contain hydraulic limit tests. perch_S/D.csv report closing stocks st1–3, pre-debit pre2–4, net downward face fluxes, first donor and debits above the barrier. blocked_perch counts the stated hydraulic condition in either treatment. time_S/D and runtime.csv report raw seconds and median microseconds per hour.
- blackwood.csv is the reconstructed original profile. Input and return repeat on each layer and count once per OFE-hour. Prelat here is the pre-redistribution state after any soil evaporation. Before_debit includes upward redistribution. Matched files carry one-hour alternatives. d2 and d3 are downward from layers 2 and 3, u2 includes upward exchange plus excess out of layer 2. Eligible is a bit mask with bit 0 for layer 1. Closure parameters are for the first layer only, zero when unused. matched_sums.csv aggregates independent restarts for diagnosis. actual.csv aggregates the sampled historical controls. archive.csv is the all-hill May 19 screen. Shallow here requires mask 1 and positive flow. In the synthetic comparison table the shallow depth instead counts withdrawals entirely from layer 1.
