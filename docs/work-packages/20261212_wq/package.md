# Native water quality in continuous hillslopes

Implemented and replayed at Rust `ff611092d9c8c6cffb917356539d0d74dbf2a215` on `d19453883a97b8bea569c4ff98ad297e023f30e1`. The [CLI example](../../user-guide.md#water-quality-on-continuous-hillslopes) runs a complete growing season. This package supersedes the agricultural discrepancy hunt. It establishes a working coupled model and conservation checks. It does not establish field accuracy.

## Reproduce

Use the Rust root, an adjacent Forest clone containing `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a` and an adjacent WEPP-WQ clone containing `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Only the optional native comparison needs WEPP-WQ, gfortran, CMake and make. The [runner](../../../tools/replay_wq.py) reads committed decks and scripts from Git. Use Python 3 with assertions enabled.

```sh
set -euo pipefail
work=$(mktemp -d /home/workdir/weppwq-check-XXXXXX)
export TMPDIR="$work"
mkdir "$work/base" "$work/forest"
git archive d19453883a97b8bea569c4ff98ad297e023f30e1 | tar -xC "$work/base"
(cd "$work/base" && cargo build --locked --release)
git -C ../wepp-forest archive 48e50aa5b3c6bd3d17d820ca565e981163bf1a7a src fpm-src tools | tar -xC "$work/forest"
bash "$work/forest/tools/build_wepp_wq_pair.sh" ../WEPP-WQ "$work/bin"
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_wq.py ../wepp-forest "$work/results" --washington \
  --baseline "$work/base/target/release/wepp-forest-rs" --native "$work/bin/wepp_hill"
```

Omit both optional binary arguments for Rust alone. Remove `--washington` to skip the release archive. The runner stages separate native copies and requires the native completion message. The Rust outputs are `CASE/daily.csv`, `CASE/ledger.csv` and, for the two comparison controls and the three-OFE check, `CASE/layers.csv`. Start each history on January 1. Native controls write their own ledger and daily chemistry text. No inventory resets, substitutions, Forest calls or reference data enter Rust.

## Source and process inventory

The search for nitrification or pesticide code in Rust files at openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` found no reusable chemistry. The host uses its existing input and climate adapters. Scientific references are Forest's `docs/McGehee_2023_WEPP-WQ_Model_Development_Reference.md`, the native tests and the published SRC assembled by `tools/build_wepp_wq_library.sh`. The script applies linear-soiln, forest-coupling, management-schedule, numeric-readers, root-front, cover-bound, cumulative-demand, phosphorus-demand and silage-harvest in order, then replaces the soil reader. Forest's `src/wepp_wq/forest_wq_{state,manifest,toml,budget}.f90` define the host interface. The runtime is Rust with serde and TOML.

| Forest or assembled routine | Rust action |
| --- | --- |
| CONTIN, initializeChemicalSimulation, initializeSoilChemistry, SCON | Allocate one state per OFE with dry density at wilting, active layer thicknesses, organic carbon, rooted plant, residue, snow, N, P and any active pesticides. Initialize temperature from January normals. |
| PURK, WATBAL and WATBAL_HOURLY | Record each actual donor, direction and transferred depth during percolation, upward redistribution and lateral withdrawal. Preserve substep order. |
| GROW, DECOMP, PTGRA, PTGRP, RESUP | Limit growth once by the previous day's N and P stress alongside water and temperature. Preserve the separate water term for harvest index. Capture decay, removal, additions, burial, actual yield, cuts, grazing, roots and heat progress. |
| chemical, computeSoilTemperature, harvestKillOperation and uptake routines | After erosion, update damped temperatures with standing residue, debit harvest, return remaining tissue, calculate cumulative demand and take from rooted layers. Apply legume fixation subject to growth, water, nitrate, remaining demand and 6 kg N/ha/day cap. |
| fertilizerApplication and pesticideApplication | Apply every matching operation after uptake. Partition product between the first two layers or split delivered pesticide between canopy and surface soil. Independent products on one date accumulate. |
| computeNutrientMineralization, computeNitrogenVolatilization and computePhosphorusMineralization | Exchange active/stable humus N, mineralize active and fresh N/P, immobilize mineral nutrients, denitrify nitrate, partition ammonium loss between nitrate and gas, and exchange labile, active and stable mineral P. |
| computeAtmosphericDeposition, computePesticideWashoff and computePesticideDecay | Credit dry and wet N, release snow-held N, wash foliage at 2.54 mm liquid precipitation and degrade foliage and soil parent separately. |
| computeEnrichmentRatio, computeSediment* and computeSoluble* | Route bound and dissolved mass, including internal vertical transfers, bottom drainage and lateral flow even on zero-runoff days. Use net sediment entrainment and deposition at each boundary. |
| summarize, writeChemicalOutput and budget_finish_day | Write daily local balances and optional layer inventories. Check finite nonnegative pools, residuals and write failures. Only fluxes reset at midnight. |

## Input contract

* Use a schema-1 manifest with `[files]` entries for crop, fertilizer and pesticide databases and atmospheric deposition as in the staged fixtures. Use `[denitrification]` with model `stock` or `soiln`. Nonnegative stock_rate and soiln_rate default to 0.8 and 0.0006 respectively. Give each one-based `[[ofe]]` a management file, soil_chemistry and buried_residue_fractions. Order is immaterial. Fractions must match the host layer count and sum to one within 1e-6. Accepted decimal weights are normalized before allocation.
* Paths are relative to the manifest directory unless absolute. Provide `cropReferenceNumbers.dat` there. Exact management names take precedence over the eight-character Forest key. Database records follow ten header lines, with ID, single-token name and the native numeric columns. Crop class, yield N/P fractions, three tissue fractions per element and decomposition rate drive chemistry. Fertilizer fractions are elemental mineral N/P, organic N/P and the ammonium fraction of mineral N. Pesticide properties include Koc, wash fraction, foliage and soil half-lives in days, delivery efficiency and solubility in mg/L.
* Each soil schema requires `[parameters]` rtn and rtof. Optional parameters and defaults are cmn 0.0003, ubn and ubp 20, nperco 0.2, pperco 10, phoskd 175, pai 0.1, percop and anion_excl 0.5. Optional `[initial]` nitrate_n, ammonium_n, organic_n, labile_p and organic_p arrays are **mg element/kg dry soil**. Multiply by dry soil kg/ha and divide by one million. Omitted profiles or individual −1 values use the published depth, carbon and pool defaults. Pesticide soil_kg_ha and foliage_kg_ha are already inventories. Each `[[pesticide]]` needs a unique database ID, soil profile, foliage and enrichment_ratio. Zero enrichment selects the event equation.
* Atmospheric method 0 disables wet deposition, 1 uses constant concentrations, 2 interpolates endpoints by simulation year and 3 selects annual values. Supply both ion blocks including annual arrays covering the run. Dry rates are kg N/ha/day, wet values mg N/L. One mm of precipitation at 1 mg/L supplies 0.01 kg/ha.
* Use six header lines, operation count, three header lines and one 15-field dated record per operation. Columns 1–5 are calendar year, month, day, zero heat trigger and kind. Kind 3 uses column 6 for top fraction, 7 for product ID and 8 for kg product/ha. ID zero reads mineral N/P percentages in 9–10, organic N/P percentages in 12–13, ammonium percentage in 14 and compost flag in 15. Kind 4 uses column 8 for nominal kg active ingredient/ha and 11 for compound ID. Only delivered mass crosses the modeled boundary. Unsupported kinds including automatic fertilization, bad dates, unknown IDs, invalid fractions, nonfinite active values, unknown TOML fields and mismatched profiles fail the run.

## Ledger and limits

Dates use calendar year, month, day and Julian day. The host CSV retains simulation years. Species 1 and 2 are elemental N and P. Each active pesticide has species ID 2 plus its database ID. The species union spans all OFEs. Amounts are kg per local hectare, temperatures °C, depths mm and stress a growth multiplier from 0 to 1. Operations counts fertilizer rows for both elements and spray rows for the corresponding compound. Soil fields in the ledger are profile sums. The optional layer CSV repeats the soil fields by layer with bottom depth and temperature.

```text
closing = plant + surface + snow + mobile + ammonium + fresh
          + active_organic + stable_organic + sorbed + fixed
sources = applied + wet + dry + fixation + residue_added
          + surface_in + sediment_in + lateral_in
sinks   = residue_removed + runoff + sediment + lateral_out + bottom
          + gas + decay + harvest + grazed
residual = opening + sources - sinks - closing
scaled_residual = residual / max(1 kg/ha, opening + sources)
```

Mobile represents nitrate N, labile P or total soil parent available for equilibrium partitioning. Sorbed and fixed are active and stable inorganic P. Plant includes foliage pesticide. Surface is residue nutrients. Gas includes denitrification and volatilization. Harvest excludes grazed mass. Burial, returned tissue, uptake, mineralized, immobilized, nitrified, signed sorption, washoff and gross internal vertical movement are diagnostics. Do not add them again to boundary terms. Demand is the target tissue inventory. Decay measures parent converted to untracked products. No metabolite chemistry or pesticide gas pathway is active in the assembled call graph.

The ledger checks each daily element and parent against 1e-12 scaled error, allowing accumulated f64 summation roundoff across layers and hourly transfers. A 1 kg/ha denominator floor avoids division by traces. The independent replay reconstructs stocks and fluxes from printed fields, also requiring absolute error below 1e-10 kg/ha. Neither calculation balances a discrepancy by changing a pool.

At OFE boundaries use kg, m³ and kg sediment. Convert QOFE mm over the local area to through volume once. Pass the fraction of incoming dissolved and particulate load supported by continuing water and sediment. Retain the rest in surface soil. Charge only net extra sediment to local stocks. Lateral input joins the first two receiving layers as in host infiltration. Sum bottom leaching over all local areas. Count runoff, sediment and lateral delivery only at the final outlet. This is a daily, mixed control volume. Reactions precede transport, and recorded subsurface withdrawals are replayed in occurrence order. It does not resolve intrastorm application times, channel routing or simultaneous gross scour and deposition. The host supplies no tile drainage or irrigation. Deep percolation leaves the chemistry domain without groundwater reactions. HBP remains a physical pass file. Watershed, pond and single-event chemistry are unsupported.

## Decisions and follow-up

* Use the labeled pesticide kg/ha directly. Forest converts the soil values as concentrations. Three 1 kg/ha layers plus 1 kg/ha foliage open at 4 in Rust and 7.013630 in Forest. The one-day half-life check and parent balance include transformation products only as an outgoing flux.
* Count snowfall deposition when it falls and delay entry to soil until liquid release, using a mixed snow inventory. Forest passes rain. Surface and buried residue stocks persist separately. New residue starts at 0.0015 N and 0.0003 P by mass. Track incorporation as a transfer, restrict exports to donors and avoid creating a minimum nutrient stock. Split compost using declared elemental totals. Limit P uptake by the same root front as N and cap total P demand at 1.5 times the deficit. Root returns use rooted thickness and grazing is a removal without modeled excreta. Immobilization uses the decomposing carbon deficit at C:N 25 and C:P 200. These choices preserve mass but require field evaluation.
* Test saturated and dry limits, exchange reversibility, competing ammonium sinks, half-lives, withdrawal limits, carrier absence and unequal areas independently. For the legume nitrate response, interpolate from unrestricted at 100 to zero at 300 kg N/ha. Temperature, cover and uptake retain empirical relationships. These tests cannot validate the resulting rates against observations.
* Next investigate the snow contribution to the year-three N gap with matched physical forcings, then compare layer transport and residue turnover with identical entering inventories. Keep the labeled pesticide initialization as a separate experimental factor. Verify gross sediment and dissolved mixing assumptions on additional monitored slopes before field use.

## Verification at ff61109

[Replay results](verification.txt) cover 15 histories with 79,609 species/OFE/day records. Largest absolute residual was 1.456e-11 kg/ha and largest scaled magnitude 6.64e-16. No deficits were written off. The replay checks complete calendars, stock continuity across years, layer sums, nonnegative inventories, transport carriers, cross-OFE kg identities, application dates, thermal response, fertilizer controls, grain and silage cuts, legume fixation and malformed inputs.

* Indian Head uses V7778, hourly UI, the original sidecars, ordinary initialization and soiln 0.0006. Both May 5, 2017 events executed on day 125, supplying 150.000003 kg N/ha from urea and 13.092 kg P/ha. The top 10 cm averaged 16.946 °C over the 117-day temperature check against 17.87 ± 3 °C. Day 241 removed 38.014624 kg N/ha and 6.272413 kg P/ha.
* Control uses V9003, hourly UI, the P1 sidecars and stock 0.8. The pinned validation control changes climate years to 2005–07, sets wet nitrate to 2 mg/L and puts all three operations on 2007 day 59. Two fertilizer operations together supply 4 kg N/ha and 1 kg P/ha. One spray delivers 1 kg/ha. The split replay preserves February 12 and 13, days 43 and 44. Both have two quiet years. The daily variant removes wepp_ui.txt. Separate method 0, 2 and 3 replays set air line 10 accordingly, splitting line 19 across two lines for method 3. Daily wet N matched precipitation mm × 0.01 × concentration (zero or 1, 2 and 3 mg/L in successive years).
* Peak Indian Head biomass including roots was 5470.4 kg/ha with or without the original applications. Zero initial soil N profiles without applications reduced it to 363.8. Restoring the applications to this N-depleted profile raised it to 2869.1. Zero initial P profiles without applications yielded 271.1. Default residue and atmospheric inputs remain active throughout.
* The P11 variant uses three V9002 profiles, reversed manifest IDs, a doubled first length, a persistent pesticide and upstream-only treatments. It checks intermediate surface and lateral loads and unequal-area outlet routing. The bound-load unit test covers deposition without downstream erosion. The mixed case uses inline compost and a second compound at 75% efficiency. Pullman stock and soiln ran all 10,957 days each with sediment P export. Wilke ran 731 days. These are Rust conservation and response cases.

[Side-by-side data](comparison.csv) match native and Rust by OFE, calendar year, Julian day and species. All values are kg/ha. Period columns sum fluxes, take the first opening and the last closing. The remaining columns identify the largest absolute daily gap and both values, taking the earliest tie. Both ledgers print 17 significant digits for mass. Forest uses mixed precision, Rust f64 chemistry with host f32 inputs. For example, Indian Head runoff nitrate totals are 3.112834 Forest and 3.092485 Rust. The largest gap is 0.021904 on OFE 1, 2017 day 165 (1.658011 and 1.636107). For the three-year control wet N totals are 9.626 and 19.144. The largest closing N gap is 8.739486 on OFE 1, 2007 day 65 (11.879493 and 20.618979).

### Host regression

Cargo release build succeeded. Workspace tests passed 267 with the staged sediment test run separately and passing. The original and WQ-disabled release executables produced byte-identical daily and harvest CSVs on all 25 agricultural rotations and on the runner's five baseline checks. The [paired sediment procedure](../20261212_sediment_delivery/package.md) passed the contour and pass-class checks and all 213 peak events within 0.01 mm/h. Run the commands below after the reproduction above. The water balance comparison reproduces the [archived 19,349-day result](../20261212_daily_balance/thaw/comparison.csv) byte for byte.

```sh
ag=docs/work-packages/20261211_agricultural_management
python3 "$ag/replay.py" "$work/original" --check-harvest --binary "$work/base/target/release/wepp-forest-rs"
python3 "$ag/replay.py" "$work/current" --check-harvest
diff -qr "$work/original" "$work/current"
balance=docs/work-packages/20261212_daily_balance
bash "$balance/replay.sh" "$work/water" ../wepp-forest ff61109
cmp "$work/water/comparison.csv" "$balance/thaw/comparison.csv"
```

The extra `cargo clippy -p wepp-forest-rs --locked --lib` check still fails on three approximate FRAC_PI_2 literals in annual.rs and perennial.rs. The same three errors and 87 warnings reproduce on d194538. The port retains the Forest growth constants.
