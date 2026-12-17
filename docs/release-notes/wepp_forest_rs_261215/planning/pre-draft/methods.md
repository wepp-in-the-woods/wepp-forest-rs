# Reproducing the release comparison

[Findings and figures](README.md) · [Migration](migration.md) · [Review](review.md)

## Identity and scope

The comparison starts with the Linux x86-64 hillslope and watershed programs from [WEPP-Forest 261210 WQbeta6 revision 2](https://wepp.cloud/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/wepp_261210_wqbeta6_release-notes-r1.0.pdf). It ends at the [261215 native Rust job](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49728527931) built from [122577e](https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936). Both Rust roles use the same executable. The analysis used the original binaries throughout. See [basins.py](basins.py) for exact SHA-256 requirements.

[History](history.csv) follows `git rev-list --reverse --topo-order` through the Rust revision. A row number identifies a commit, including the merge. Subjects serve as search aids. A legacy revision identifier in a subject is omitted. Each row has one primary [change group](change-register.csv). The descriptions refer to final behavior. Intermediate attempts, evidence, reversals, tooling and proposed features remain in the inventory. Report section numbers follow the working outline. Each group links to [study IDs](../evidence.csv). The [dependency inventory](dependencies.csv) shows direct requests, requested features and locked packages for each manifest. The original Cargo.lock records transitive dependencies. Local packages use the same source cut.

Use the [ledger](../ledger.csv) for the historical failure and its Forest source location, then [look up the same ID](forest-crosswalk.csv) for its Rust treatment. The cutoff, problem, branch order and scope matter more than name similarity. A source inspection can identify different handling but cannot establish a release-to-release effect by itself. The maintained Forest revision key is separate.

## Check the enclosed evidence

From this directory in a full Git checkout, run the following with assertions enabled. Only the first command is needed to audit the tables. The second regenerates the review PDF. The tests used Python 3.12, NumPy 1.26.0, pandas 2.2.2 and Matplotlib 3.9.0 with DejaVu Sans.

```sh
python3 -B verify.py
python3 -B charts.py
```

[The audit](verify.py) resolves the source lines in the historical tree, checks the 479 assignments and the ledger join, and compares the manifest records with Cargo.lock. It checks the water dates and totals against counts and selected daily series, the pilot overlap, terminal sediment totals from two reports, the irrigation brackets, nitrogen inventories, common pass hashes and reported differences. Its numeric tolerance covers stored decimal precision when comparing summary tables. Agreement checks on the original files use byte comparisons or exact date keys.

## Repeat the hillside tests

Use a fresh scratch location, an authorized binary directory containing `beta_hill`, `beta` and `rust`, and the full Rust repository. Set `BIN` to an absolute path. Run these commands from this directory. Do not use Python optimization, which disables assertions.

```bash
set -eu
: "${BIN:?Set BIN to the absolute binary directory}"
root=$(git rev-parse --show-toplevel)
rev=122577e229dd88acdc4f02e86d008949a79e5936
work=$(mktemp -d)
src="$work/source"
mkdir "$src"
git -C "$root" archive "$rev" | tar -xf - -C "$src"
export PYTHONDONTWRITEBYTECODE=1
python3 hills.py "$src" "$BIN" "$work/hill" 8
python3 analyze.py "$src" "$work/hill" "$work/results"
python3 element.py "$work/hill" "$src" "$BIN/rust" "$work/results"
python3 fields.py "$work/hill" "$BIN/rust" "$work/field"
python3 nitrogen.py "$work/hill" "$work/field"
python3 threshold.py "$work/hill" "$BIN" "$work/sweep"
cp "$work/field/fields.csv" "$work/field/wilke.csv" "$work/sweep/threshold.csv" "$work/results/"
for file in "$work/results/"*.csv
do
    cmp "$file" "data/$(basename "$file")"
done
```

Separately, `cargo test --workspace --locked --offline -j 8` ran from the extracted source with a fresh target directory and cached packages. It gave **456 passed, three ignored**. The paired agricultural delivery, tile inlet states and tile importer tests require external fixtures. This source check leaves the [original platform qualification](../../../../work-packages/20261215_release_builds/package.md) and its distinct comparison against a later Forest build intact.

### Sample and exclusions

[Selection and staging](hills.py) use every inventory row in 11 groups at the source cut. The five lower-boundary trials and three McCall snow densities bring the panel to 195 cases. Each starts from the beginning. The programs share the climate sequence, management, original physical inputs, applicable sidecars and water-quality configuration. Only the stated variants change a test input. Rust uses the supplied converter for the run controls. The harness removes inherited WEPP environment settings. The beta must print its completion message as well as return successfully.

[The panel](data/panel.csv) preserves the original path, calendar, soil format, conductivity flag, water mode, configuration and completion status. The 187 complete pairs include 168 hourly and 19 daily cases, 177 single-section slopes, nine three-section slopes and one five-section slope. One slope section is one overland flow element (OFE). Calendar days across sections total 485,379. The earlier [pilot](../pilot.csv), repeated trials and independent basin work overlap. Do not add them to that total. The controls include artificial stress tests and related settings on the same field.

| Incomplete comparison | Last visible beta water record or stage | Reason and disposition |
| --- | --- | --- |
| Three Cook cases ending in `-coupled` | Day 1, 2010 | Beta accepts only stock or SoilN denitrification. Rust completed the requested coupled calculation. |
| `wq/limited` and `wq/rescue` | Day 9, 2017 | Floating-point exception in nutrient mineralization. Both Rust runs completed. |
| `wq/zero_organic_n` | Day 60, 2005 | Same beta routine, line 107. Rust completed the three years. |
| `forest/srivas42_claustrophobic_shortcut_p26` | Profile initialization | Beta stopped in PROFIL. Rust rejected slope point order. |
| `forest/up_pedantry_h5` | Day 233, 2025 | Beta stopped in EVAPPM. Rust rejected a nonfinite dew point. |

The last printed record can precede the failed calculation. No partial history or substituted setting enters the paired statistics. A second full run from fresh staging reproduced all nine hillside and field result tables byte for byte.

### Water, soil and management

[Daily analysis](analyze.py) requires identical, unique OFE, calendar year and Julian day keys and a complete expected row count. Years starting at 1 denote a simulation calendar. `water.csv` uses mm. Fluxes sum within an OFE. Soil and snow take the closing value. `qofe_mm` is the separate OFE flow field. Never add depths across successive sections. The first printed mismatch includes rounding. The maximum absolute difference retains the earliest tied date, including a first-day placeholder when every value agrees. `focus.csv` gives the daily values for the seven named single-section comparisons. A missing optional tile or irrigation column is treated as zero there only when the corresponding beta column is all zero.

[Terminal sediment](element.py) reads the last section’s SedLeave to 0.001 kg/m. The [separate event comparison](data/sediment.csv) reads Sed.Del to 0.1 kg/m. Those sparse reports have different schedules. Each pairs only its own reported dates with the corresponding Rust daily export and retains Rust mass on other dates separately. No missing beta day is imputed. For section 1 on day 1 of Hoytville, the script also checks periodic precipitation against the water reports.

For the hourly tile test, the last V2006.2 soil record was `1 1 0.01`. The conductivity trials changed the last number to 0.001 or 10 mm/h. The open trial changed only the first flag to zero. The fast daily trial also removed the hourly selector. The pipe trial changed only the depth from 1.0 to 0.99 m. The four hourly conductivity and open-condition beta water files share SHA-256 `34add4b5fb1ac79407ddd2680830b8c5e944ac4b944e54649fd4a66c42485fa3`. Inspect [BottomBoundary](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/src/continuous/soil.rs#L97-L115). A legacy interface uses the harmonic mean of positive conductivities. The daily beta tile field prints to 0.01 mm.

The [furrow sweep](threshold.py) split the original period after day 168. Only the second period varied, from 0.2500 through 0.3050 by 0.0001. For every 365-day run, all daily fields through day 168 matched the original within that version. At 0.3000 the entire history matched. The [decision](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/src/continuous/irrigation.rs#L228-L292) uses the larger eligible fractional depletion, a minimum depth and a separate amount to refill. The test brackets the day of the decision. It leaves upstream causes open.

### Crop and nutrient checks

The three Washington input directories matched every supplied file in `washington-decks.zip` from the [December 10 report directory](https://wepp.cloud/weppcloud/static/reports/wepp/release-notes/wepp_261210_wqbeta6/washington-decks.zip), SHA-256 `14927b64ad5b6fb0f657e38d6d533fcaf05bd6ee66b50ee038dfc60adbeeacfc`. The supplied beta verifier passed yield, profile nitrate and daily and period N and P budgets for both Pullman treatments and Wilke. It requires the original budget checker. The [reference table](references.csv) transcribes the Washington field and regional comparators separately from the simulation outputs.

[Crop extraction](fields.py) aligns grain operations with nitrogen removal. Repeating Rust with harvest and layer reports produced the original Rust daily budgets byte for byte. The beta grain mass comes from its printed yield. Dry kg/m² times 10,000 gives kg/ha. The Washington verifier divides dry kg/ha by 52.2 × 1.12085116 for bu/acre. Soil nitrate is apportioned by the fraction of layer thickness inside the requested band. Beta layer values use the fixed columns of its daily chemical report. The Wilke four-foot total spans 1,219.2 mm. Pullman uses the last five harvests per crop and March 15 in simulation years 17, 20, 23, 26 and 29. Indian Head temperature uses the first 100 mm over 117 days.

[Chemical comparisons](data/chemistry.csv) use OFE, species and date. Inputs and outputs sum in kg/ha for the named species. The opening row is a one-day sample of the initial inventory. Closing is the final stock, with the largest daily stock difference also recorded. Compare like pools. Whole inventories can include different compartments in each version.

[The Wilke calculation](nitrogen.py) independently sums imports and exports from the close of April 19, 2023 through the close of April 15, 2024. It checks continuity daily. The beta treats burial as an input. Rust follows surface residue inside its budget and records imports and removals. Only net terms for the respective boundary are counted. Residuals were +0.0000322 and −3.64 × 10⁻¹² kg N/ha. Summing pools cannot settle the allocation of nitrogen between them.

## Watershed comparisons

Use the archived `old-ref` runs, passes and outlet files described in the [basin replay](../../../../work-packages/20261216_blackwood_cedar_110/replay.md). Set `ARCHIVE` to the parent of `black` and `cedar`. The full basin exercise requires these local inputs, substantial memory for concurrent routes and roughly 40 GB of working disk. The small synthetic case uses the public source archive alone. Continue in the same shell.

```bash
python3 bridge.py "$src" "$BIN" "$work/run" "$work/grand2" grand
: "${ARCHIVE:?Set ARCHIVE to the basin archive}"
python3 basins.py "$BIN" "$ARCHIVE" "$work/run" --jobs 8
python3 bridge.py "$src" "$BIN" "$work/run" "$work/common" black
python3 routing.py "$work" "$ARCHIVE" "$work/results"
python3 events.py "$work" "$work/results"
for file in routes contrasts gauge floods events
do
    cmp "$work/results/$file.csv" "data/$file.csv"
done
```

[The network driver](basins.py) checks the two archive input digests and regenerates all 1,450 passes in each program. Every regenerated study Rust pass matched its archive. The [compatibility runs](bridge.py) add a fresh 586-pass Rust set for Blackwood and the one-hill, one-reach synthetic Grand Lake test. It uses the bundled 80 mm storm, original physical files and a zero-impoundment declaration for the beta. An empty declaration failed during setup. The [unmodified example](migration.md#check-the-installation) independently produced the same paired pass, 19 Parquet tables and the qualification sediment and water budgets.

In [routes.csv](data/routes.csv), the first letter identifies the hillside producer and the second the channel program. B denotes beta and R denotes Rust. BB, BR, RB and RR share the Forest-compatible layout for each basin. Each pair of routers consumed byte-identical files for a given producer. `paired` uses Rust at both ends with hourly water and five-class sediment delivery. The pass-set digest covers sorted file names, each followed by a zero byte and its binary SHA-256. The outlet digest covers the raw daily file.

| Network | Original controls and scoring |
| --- | --- |
| Blackwood Creek, USGS 10336660 | 586 hills, 306 channels, outlet 892. Revised widths, precipitation +15%, crop coefficient 0.65, bedrock conductivity ×0.25 and recession 0.04/day. Fit 1982–85. Score January 1, 1986 through September 29, 1992. Paired settings use settling 0.1 and remobilization 0.5. |
| Cedar Creek, USGS 14139700 | 864 hills, 1,904 sections, 371 channels, outlet 1235. Frost active, temperature −2 °C, crop coefficient 1.1, bedrock conductivity ×0.25 and recession 0.12/day. Fit 1982–94. Score January 1, 1995 through September 29, 2003. Both Rust steps use the Forest layout. |
| Grand Lake | One synthetic year, outlet 2. Default paired exchange. Storm on day 1. No field comparison. |

Both real basins start in 1980 with two warm-up years. The later periods had been examined previously. Blackwood’s compatible comparison omits the interval-only sediment controls and uses `--forest-sources` on the Rust steps. A beta pass with the paired Blackwood controls failed before routing because interval sediment was absent. The beta rejected Rust paired passes at Blackwood for the state representation and at Grand Lake for the source component flag. No failed run was scored. The compatible and paired comparisons are distinct.

Five interrupted routes restarted from day one using the completed passes. Two beta jobs had no completed series. The first 2,084 Blackwood and 7,106 and 3,640 Cedar complete records from the interrupted Rust files matched their reruns byte for byte. No partial file was spliced into a result.

[The scoring script](routing.py) checks 14 full, unique outlet calendars of 365, 4,749 or 8,766 days and finite nonnegative outputs. It checks both Rust study outlet files byte for byte against the archives, then reproduces the published study’s `old-ref` scores. Daily means equal volume divided by 86,400 seconds. The beta event table prints volume and sediment to 0.01 m³ and kg respectively. Rust uses its decimal CSV. Full-history differences use alternative minus reference. Peaks use their own dates and are never added.

Score only dates with observed daily flow. Signed volume bias is 100 times the simulated-to-observed volume ratio minus 100. KGE is one minus the Euclidean distance from perfect correlation, mean ratio and standard deviation ratio. NSE is one minus the ratio of squared error to observed squared deviations from the observed mean. [Flood windows](data/floods.csv) preserve both modeled daily means and within-day peaks. The figure plots the daily means only.

[The sediment check](events.py) reuses the [17 Blackwood event windows and daily suspended load estimates](../../../../work-packages/20261214_sediment_calibration/10336660.csv) on those 2,464 later days. It selects the two largest windows by observed load, sums the other 15 separately and retains every day outside the windows. The script checks the daily model files against the stored hashes and reproduces the earlier [paired event totals](../../../../work-packages/20261216_blackwood_cedar_110/events.csv). The full total includes 16 days in the two largest floods, 73 in the other events and 2,375 outside them.
