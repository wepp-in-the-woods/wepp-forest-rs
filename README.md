# WEPP-Forest

Use the [recharge project guide](docs/run-files/recharge.md) for the new source candidate. Hillslope v2 defaults to HBP 3.0 with watershed v3. The v1 examples retain the historical groundwater calculation.

WEPP-Forest simulates runoff, erosion and sediment delivery from hillslopes
through a watershed. This Rust implementation of the Water Erosion Prediction
Project (WEPP) supports hillslopes with one or more overland flow elements,
hourly water and sediment routing, and optional hillslope nutrient and
pesticide transport. Channels can store deposited sediment and remobilize
it during later flows.

**WEPP-Forest 1.3.3** · [Native downloads and checksums](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261222) · [Corresponding Source](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/download/wepp_forest_rs_261222/wepp_forest_rs_261222_source.tar.gz) · [Release notes](release/wepp_forest_rs_261222_release_notes.md)

Watershed Parquet runs include a daily record of channel sediment export
and bed exchange. Enable [hillslope tracing](docs/requirements/watershed-sediment-outputs.md#annual-hillslope-delivery-at-the-outlet)
to measure annual delivery at the outlet. Cite [version 1.3.3](https://doi.org/10.5281/zenodo.25460665)
when using these builds. Both JSON sidecars and `capabilities --json`
advertise daily reporting, tracing version 1 and the event threshold.
Tracing stays off by default.

Precompiled binaries for versions 1.1.1 through 1.3.1 have been withdrawn
from GitHub Releases. The [release records and source revisions](release/DOIS.md#builds-before-zenodo-enablement)
remain available. [Build from source](#run-it) with Rust and Cargo.

**[WEPP-Forest 1.3.1 release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261220) · [Release notes](release/wepp_forest_rs_261220_release_notes.md).**
Watershed routing reads compressed years from the original hillslope passes
without creating temporary pass files.
The [pass memory target](docs/run-files/v1/watershed.md#pass-memory)
defaults to 1,024 MiB. Large runs may need a higher setting.

**[1.2.0 release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261218) · [Release notes](release/wepp_forest_rs_261218_release_notes.md) · [Five-minute peaks and erosion comparison](docs/release-notes/wepp_forest_rs_261218/README.md).** Eligible hillslopes now report a rolling five-minute direct peak alongside the existing hourly rate.

**[1.1.1 release](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261217) · [Release notes](release/wepp_forest_rs_261217_release_notes.md).** The Cedar patch accepts physically valid small transport ratios. See the [midnight rollover comparisons](docs/work-packages/20261216_midnight_review/package.md)
and [channel and furrow evidence](docs/work-packages/20261216_science_110/package.md).
Regenerate hourly passes for 600 s timing. Furrow transport defaults to mixed.

## Run it

**Source builds on this branch** use [smoothed hourly winter air](docs/run-files/v1/README.md#hourly-air-temperature)
for daily climates. [Climate Parquet v3](docs/run-files/v1/README.md#climate-parquet-v3)
provides hourly air directly and requires omitting `hourly_temperature`.
To replay earlier daily runs, set `hourly_temperature = "legacy_hrtmp"`
under `[inputs]` on both hillslopes and watersheds. Hillslopes default to distributed routing with
D6 drainage. Both roles default to hourly Harder–Pomeroy with the
single-layer hourly snowpack. See [migration](docs/run-files/v1/README.md#snow-migration)
for legacy snow, standard routing and required settings for daily or irrigated runs.

**[WEPP-Forest 1.3.0](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261219-1.3.0)** corrects sediment supply on hillslopes and adds optional pollutant panels. Three versions share 261219 filenames. Check `--version` and allow space for temporary files with those builds. Read the [approved scientific report](docs/release-notes/wepp_forest_rs_261219/wepp_forest_rs_261219_release-notes-r1.2.pdf) and [operator notes](release/wepp_forest_rs_261219_release_notes.md). When upgrading from 1.2.0 or earlier, regenerate passes before comparing watershed peaks or sediment yields. Review the [CLI migration table](docs/work-packages/20261218_production_cli/package.md#migration).
Model settings and report selections now live in the run files. Legacy
environment variables are ignored. Add `[water_quality]` to each hillslope
that needs chemistry. Its manifest selects [daily Parquet measures and detail](docs/run-files/v1/water-quality.md).

With Rust and Cargo installed, run the bundled three-year hillslope from
the repository root.

```sh
cargo build --release --locked
work=$(mktemp -d)
target/release/wepp-forest-rs run examples/delicate-game/p1.run.toml > "$work/daily.csv"
head -2 "$work/daily.csv"
wc -l "$work/daily.csv"
```

Expect 1,095 daily records plus a header. The CSV includes precipitation,
runoff, lateral flow and soil water in millimeters. Rainfed single-OFE
hourly runs also report a [rolling five-minute peak](docs/user-guide.md#five-minute-hillslope-peaks)
in `peak_5min_mm_h`. To route hillslope runoff
and sediment through a channel, try the [connected watershed example](docs/run-files/v1/README.md#run-the-included-storm).

To estimate hillslope-derived loads, [add a pollutant panel](docs/run-files/v1/README.md#add-a-pollutant-panel).
Connected routing requires matching Rust binaries.

## Documentation

| Topic | Guides |
| --- | --- |
| Running the model | [User guide](docs/user-guide.md) · [Optional reproducibility container](release/README.md#optional-reproducibility-container) |
| TOML inputs | [Hillslope](docs/run-files/v1/hillslope.md) · [Watershed](docs/run-files/v1/watershed.md) · [Climate Parquet v2](docs/run-files/v1/README.md#climate-parquet-v2) · [v3 hourly air](docs/run-files/v1/README.md#climate-parquet-v3) · [Snow and precipitation phase](docs/run-files/v1/README.md#snow-and-precipitation-phase) |
| Processes | [Hourly runoff and erosion](docs/work-packages/20261214_hourly_event/package.md) · [R3 channel parameterization and bed storage](docs/usersum/channel-parameterization.md) |
| Storms across midnight | [Rollover requirements and defect register](docs/requirements/midnight-rollover.md) · [Reproduction cases](docs/work-packages/20261216_midnight_rollover/package.md) |
| Management and chemistry | [Agriculture and irrigation](docs/user-guide.md#agricultural-management) · [Water quality](docs/user-guide.md#water-quality-on-continuous-hillslopes) |
| Outputs | [Annual water and TotalWatSed3](docs/run-files/v1/reporting.md) · [Hillslope passes and Parquet tables](docs/user-guide.md#direct-wepppy-parquet) · [Large watersheds](docs/user-guide.md#large-watersheds) |
| Diagnostics | [Subhourly runoff and erosion guide](docs/subhourly.md) · [Five-minute study](docs/work-packages/20261217_five_minute/package.md) |
| Python tools | [Set up uv and select analysis, plotting, geospatial or release tools](docs/python.md) |
| Testing | [Release test governance](docs/release-test-governance.md) · [Fortran comparisons](docs/replays/README.md) · [Archived hillslope inputs](diagnostics/hillslopes/README.md) |
| Development | [Roadmap](ROADMAP.md) · [Development infrastructure](docs/dev-infrastructure.md) · [Work packages](docs/work-packages/README.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) |
| Source and citation | [Versions and DOIs](release/DOIS.md) · [Corresponding Source and archival specification](docs/requirements/release-framework.md) |
| Releases | [Build history](change-log.md) · [Scientific reports](docs/release-notes/README.md) · [Build and verification](release/README.md) · [Software management and public release plan](docs/software-management.md) |

For a side-by-side precipitation check on Linux x86-64 with Python 3 and
a [Forest checkout containing the reference build](docs/replays/hillslopes.md#compare-with-the-running-fortran-model),
run `python3 tools/replay_p1.py ../wepp-forest "$(mktemp -d)/p1"`.

## License, citation and acknowledgments

Copyright © 2026 Roger Lew, University of Idaho. This project uses the
[GNU Affero General Public License, version 3 only](LICENSE)
(`AGPL-3.0-only`). See [NOTICE](NOTICE) for the scope of the grant and
the rights retained by contributors.

WEPP-Forest builds on USDA WEPP, Anurag Srivastava's WEPP-UI work and
the WEPP-Forest Fortran contributions of Anurag Srivastava and Roger Lew.
The hillslope chemistry translates and adapts Ryan P. McGehee's
WEPP-WQ Fortran, including contributions from Reza Savabi and routines
adapted from SWAT 2012. The imported openWEPP components retain their
[Apache-2.0 terms](third_party/openwepp/LICENSE).

The [project DOI](https://doi.org/10.5281/zenodo.25455424) covers all archived
versions. Use [CITATION.cff](CITATION.cff) for authorship and find the
[version DOI or exact commit](release/DOIS.md) for the release you ran.
Cite the [relevant model sources](docs/attribution.md) for the processes used.

### Funding acknowledgment for [I-CREWS](https://idahocrews.org/)

This project, "RII Track-1: Idaho Community-engaged Resilience for Energy-Water Systems (I-CREWS)," was funded under National Science Foundation grant No. OIA-2242769. The total amount of federal funds for the project is $20 million, while the total amount of non-federal funds for the project is $4 million.
