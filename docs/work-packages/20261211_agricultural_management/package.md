# Agricultural management coverage

**Status:** Ready for implementation.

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

## Implementation and acceptance

1. Start with `alfalfa with cuttings.man`. Exercise the real growth and residue paths. Its established stand has cuts on days 152, 196 and 244 in years 1–4. In year 5 it stops on day 105, replants on 130 and cuts on 248. Verify each cut happens once, harvested dry matter is available above ground, residual biomass and cover stay physical and the stand can regrow. Test root and residue carryover across cuts, termination and establishment with specified initial stocks.
2. Run each of the three seven-year corn–soybean–wheat–alfalfa rotations through all phases. Verify active crop identity and dated operations through annual/perennial switches, including years with multiple phases. Establish where biomass removed, returned to residue or retained by the crop goes. Preserve soil and surface stocks across phase boundaries.
3. Implement the 0.5% contour fallow management on its production path. Inspect the row geometry, grade and applicability conditions. Compare with its un-contoured sibling, controlling other inputs in a focused test. Verify the model responds to the contour where active and conserves routed water and sediment within the chosen control volume. Document any physical limitations of this single-OFE test.
4. Run the full corpus, including the 20 previously runnable cases, and `cargo test --workspace --locked`. Record the tested release revision, results for all 25 decks, operation-level tests and outstanding limitations. Commit verified work.

A successful process exit is the first gate. Use independent stock balances, operation dates, bounds and limiting cases to establish correctness. Compare Forest on the same inputs to localize discrepancies. Explain any consequential disagreement using the model equations, units and entering states. Reject changes that merely suppress an unsupported-mode error or tune results toward Forest. Keep intermediate progress and the next unresolved operation here.
