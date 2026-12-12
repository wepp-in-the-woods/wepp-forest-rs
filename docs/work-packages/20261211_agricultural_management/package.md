# Agricultural management coverage

**Status:** Completed at Rust `2c882cf79785d8fb91016e7135bca4bbdd8d1632`. All 25 rotations and their 83 expected harvest operations ran.

Run every file in WEPPpy’s Agriculture management library through the release hillslope executable for one complete rotation. This is preparation for WEPP-WQ. The deliverable covers crop, residue, tillage and contour effects in the hillslope simulation. Chemical transport and ponds are outside this package.

## Reproduce the baseline

From the repository root, give the runner a fresh output path.

```sh
cargo build --release --locked
pkg=docs/work-packages/20261211_agricultural_management
python3 "$pkg/replay.py" /tmp/agriculture-baseline
```

The runner stages ordinary input decks, changes only the management file and requested run length, checks every daily OFE/year/day key and every numeric output for finiteness, and exits nonzero if any case fails. Each case retains its inputs, daily CSV and stderr. To replay native Forest, run its hillslope executable in the staged case’s `runs` directory with `p2.run` on standard input. Check the completion message and inspect the sibling `output` directory.

[Archived inputs](inputs.zip) contain unchanged managements from WEPPpy commit `06a458221f97fb424d6a84ff7024969c3c7a83d3`, directory `wepppy/wepp/management/data/Agriculture`. The eight shared donor files match the same checkout’s `docs/work-packages/20261211_disturbed_palouse_annual/artifacts/receipts.json` entry for station 454338, soil 68497, management 223. The climate begins in simulation year 1. The empty UI and TC sidecars are intentional.

[Per-file baseline](baseline.csv) records Rust `48b222c8bb52ed9c08cee945b795af69f3b09db1` and Forest `273fb50d055d819f6e7a4d523f1edb714845d76a`. Forest finishes 25/25, Rust 20/25. [Earlier harvest measurements](harvest-baseline.csv) cover four corn–soybean files and three separate 30-year disturbed Palouse rotations. The latter rotations are context for future WQ work and are outside the 25-file gate.

## Original assignment and acceptance criteria

1. Start with `alfalfa with cuttings.man`. Exercise the real growth and residue paths. Its established stand has cuts on days 152, 196 and 244 in years 1–4. In year 5 it stops on day 105, replants on 130 and cuts on 248. Verify each cut happens once, harvested dry matter is available above ground, residual biomass and cover stay physical and the stand can regrow. Test root and residue carryover across cuts, termination and establishment with specified initial stocks.
2. Run each of the three seven-year corn–soybean–wheat–alfalfa rotations through all phases. Verify active crop identity and dated operations through annual/perennial switches, including years with multiple phases. Establish where biomass removed, returned to residue or retained by the crop goes. Preserve soil and surface stocks across phase boundaries.
3. Implement the 0.5% contour fallow management on its production path. Inspect the row geometry, grade and applicability conditions. Compare with its un-contoured sibling, controlling other inputs in a focused test. Verify the model responds to the contour where active and conserves routed water and sediment within the chosen control volume. Document any physical limitations of this single-OFE test.
4. Run the full corpus, including the 20 previously runnable cases, and `cargo test --workspace --locked`. Record the tested release revision, results for all 25 decks, operation-level tests and outstanding limitations. Commit verified work.

A successful process exit is the first gate. Use independent stock balances, operation dates, bounds and limiting cases to establish correctness. Compare Forest on the same inputs to localize discrepancies. Explain any consequential disagreement using the model equations, units and entering states. Reject changes that merely suppress an unsupported-mode error or tune results toward Forest. Keep intermediate progress and the next unresolved operation here.

## Verified release

Rust `2c882cf` completed 19,349 OFE-days. The replay checked the full daily sequence and finite outputs. It matched all 34 grain harvests and 49 forage cuts to their scheduled OFE, crop type, year and Julian day. Both fallow cases produced zero harvest rows. All 221 workspace tests and the controlled contour replay passed.

```sh
cargo test --workspace --locked
cargo build --release --locked
pkg=docs/work-packages/20261211_agricultural_management
python3 "$pkg/replay.py" /tmp/agriculture-verified --check-harvest
python3 "$pkg/check_contour.py" /tmp/agriculture-verified
```

[Per-deck results](results.csv) give both models’ full-period runoff and harvested mass, and both runoff values on the date of the largest absolute daily difference. All cases are OFE 1. WAT writes Q in mm in scientific notation, native yield is rounded to 0.001 kg/m² per harvest, and the Rust CSV prints round-trippable single-precision values. [Expected operations](expected-harvest.csv) and the staged `harvest.csv` files can be compared directly. Use `--trace YEAR DAY` on the run command to see the active crop and implement IDs.

- **Crop and residue stocks.** Cutting removes the shoots above the cutter height, reduces the living mass available to intercept rain, and retains live roots for regrowth. Termination moves shoots to standing litter and roots to shallow and deep dead-root pools. The annual harvest test also checks that the exported grain and returned shoots sum to the available biomass, including after senescence.
- **Alfalfa yield difference.** On year 4, day 244 of the standalone cutting deck, Rust exported 0.087450616 kg/m² and Forest reported 0.104 kg/m². An isolated rerun retaining harvested mass in the rainfall interception calculation gave 0.104090825 kg/m². The production implementation debits exported mass from that stock. Across all 13 cuts Rust exported 2.4334065 kg/m² and Forest reported 2.468 kg/m².
- **Crop transitions and tillage.** The seven-year conventional deck exercises a wheat harvest on year 3, day 183, two implements in the alfalfa phase on day 186, and planting on day 187. Implements run in file order and the soil ages once per day. Fifteen of the 20 previously runnable decks retained byte-identical daily output. Each of the five that changed schedules multiple implements on the same day.
- **Runoff sensitivity.** The largest daily difference across the corpus is on year 2, day 1 of `SprWht,WntrWht,Grbz_AS.man`. Rust gives 16.216364 mm and Forest gives zero. The management specifies two chisel passes, 0.076 and 0.178 m deep, on both days 258 and 263 of year 1. Removing the second pass on just those dates reproduced every daily output from the previous Rust revision. This establishes the cause of the Rust change. Field accuracy of the runoff response remains unverified.
- **Contour routing.** A controlled storm checks the response to ridge overtopping and field scaling with positive water and sediment export. This implementation covers undated, single-OFE graded rows and evaluates crest capacity on storm excess. See the [geometry, measurements and limitations](contour.md).

This closes the initial development assignment. The corpus supplies reproducible field-management inputs and harvested dry matter for subsequent WEPP-WQ work. Nutrient uptake, removal in the harvested material, and transport remain future work.
