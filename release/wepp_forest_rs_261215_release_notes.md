# WEPP-Forest 1.0.0 release notes

**Candidate 261215 for review.** The [native builds][build] used Rust 1.92.0
and [source commit 122577e229dd88acdc4f02e86d008949a79e5936][source].
The date in the filenames comes from the source commit. These results
apply to the exact binaries below. Publication and a release DOI are pending.

## What you can run

Simulate continuous hillslopes with one or more overland flow elements,
then route their water and sediment through a channel network. In hourly
mode, hillslope peak runoff is the largest hourly mean rate. Each hourly
surface event in HBP 2.1 carries 24 water volumes and 24 sediment masses.
Channels route those inputs at 600-second intervals. Sediment deposited
in one interval can move again in a later flow. Daily runs write HBP 2.0
and use daily sediment routing.

Use [TOML v1 controls][controls] for both roles. To migrate a project,
convert the legacy controls with `python3 tools/convert_run.py runs/p1.run runs/pw0.run`
from the source checkout. Review the generated paths and water balance mode
and regenerate all hillslope passes from the first climate day. The CLI
expects a subcommand and paths. WEPPpy's legacy standard-input launcher
still needs an adapter.

In the watershed control, `[inputs.channel_sediment]` accepts
`settling_factor` and `remobilization_share`. Both default to 1.0.
Choose budget, storage and interval CSV reports under
`[outputs.channel_sediment]`. Channel files retain version 99.1.
See the [user guide][guide] for parameter ranges, text and Parquet reports,
and the optional hillslope water quality model.

## Choosing a build

Each archive contains a watershed executable and a copy with the suffix
`_hill`. Both support `--version` and `capabilities --json`. Each JSON
sidecar identifies its role, target, source, run-file schemas and SHA-256.

| Platform | Runtime and test host |
| --- | --- |
| Linux x86-64 | Dynamically linked GNU build tested on Ubuntu 22.04. Requires glibc symbols through 2.35 and `libgcc_s.so.1`. |
| Windows x86-64 | MSVC build tested on Windows Server 2025. Uses `VCRUNTIME140.dll` and the Universal CRT. |
| macOS Apple Silicon | arm64 build tested on macOS 26. Uses the system dynamic libraries. |

To try the connected example, unpack the archive and use a clean checkout
of the [matching source][source] for the input files. Run these commands
from the checkout root, setting `bundle` to the extracted directory.
On Windows use the corresponding `.exe` names.

```sh
deck=examples/run-files
"$bundle/wepp_forest_rs_261215_hill" hillslopes "$deck/output" "$deck/p1.run.toml"
"$bundle/wepp_forest_rs_261215" watershed "$deck/pw0.run.toml" "$deck/output"
```

## Results and limits

All three hosts passed 456 Rust tests each. Three additional tests need
external agricultural, drainage and tile replay histories. Linux also passed
13 Python tests. Cargo verified all four 1.0.0 packages in a publication
dry run.

The extracted builds agreed on every compared numerical field for the
three-year hillslope and the one-year Grand Lake channel example. The
hillslope has zero surface runoff. The connected example exercises an
active storm, with a day-one outlet volume of 4,353.637 m³, a peak of
0.93346936 m³/s and 6,442.894 kg of sediment export. The daily sediment
ledger closed to reported precision. These examples check portability
and accounting. They do not establish accuracy against observations.

**The Grand Lake channel water balance remains open.** All three hosts
reported −279.350586 m³ on day one and −280.040218 m³ over the year.
Investigate the initial reach storage and MC4 routing before using this
example as a water conservation benchmark. See the [earlier replay][water].
Tile drainage and furrow irrigation also differ from Fortran on some
days. The [model comparisons][replays] document the scope of earlier
validation. Watershed chemistry and pond routing are unavailable.

Keep the prior executable, controls and results together when comparing
versions. Use a fresh output directory for each run. If reverting, restore
the previous controls and regenerate passes with the previous executable.

## Executable SHA-256

Each digest applies to both role names on that platform. Archive checksums
are in `SHA256SUMS` beside each candidate archive.

| Platform | SHA-256 |
| --- | --- |
| Linux x86-64 | `d96050ce4f91fd5269df6bbd4e10a5ca8a4812ab3eef06d1e8f253b7980d49a6` |
| Windows x86-64 | `b3484823a02b07d5faee5125be7354cd2b77b36fe2ee9eb3bea0ab8ecc18728e` |
| macOS Apple Silicon | `5c3889e15ea7d5a38febd586c171d5d116124aa15c25d5600d83f1377df7d6ec` |

See the included LICENSE, NOTICE, CITATION.cff and dependency notices for
licensing, citation, funding and source acknowledgments.

[build]: https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/49728527931
[source]: https://github.com/wepp-in-the-woods/wepp-forest-rs/tree/122577e229dd88acdc4f02e86d008949a79e5936
[controls]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/docs/run-files/v1/README.md
[guide]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/docs/user-guide.md
[water]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/docs/work-packages/20261215_toml_run_files/package.md#acceptance-evidence
[replays]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/122577e229dd88acdc4f02e86d008949a79e5936/docs/replays/README.md
