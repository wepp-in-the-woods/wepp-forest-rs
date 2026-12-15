# WEPP Forest Rust release notes

**Unreleased draft · 2026-12-14 · for evaluation**

This draft covers the source build at
`93687a36aab36fba91a82f81f704ce1fb09037ac` on `main`, Cargo package
`wepp-forest-rs` version `0.1.0`. No dated bundle or registry package has
been published as part of this draft. This draft has no source DOI.
Future releases will link to the archived source on Zenodo using the
same version DOI recorded in the binary sidecars.

## Run-file change after the tested revision

The current development build requires [TOML v1](../docs/run-files/v1/README.md).
Use the [hillslope](../docs/run-files/v1/hillslope.md) and
[watershed](../docs/run-files/v1/watershed.md) specifications. Move the two
exchange parameters to `[inputs.channel_sediment]` and request CSVs by name
under `[outputs.channel_sediment]`. Hourly passes now carry paired HBP 2.1
events. Daily runs write HBP 2.0. Release sidecars identify both run-file
schemas. WEPPpy invocation support still requires a separate update. See
the [migration checks](../docs/work-packages/20261215_toml_run_files/package.md).
The sections below describe the earlier build named above.

## What to try

Use the CLI to run continuous hillslopes, generate binary hillslope passes
and route supported channel networks. The most recent change lets you choose
1–16 watershed workers. Eight is the default on hosts with at least eight
available CPUs. On smaller hosts the default follows available parallelism.

For a staged project with existing HBP files, use a fresh output directory.

```sh
target/release/wepp-forest-rs watershed runs/pw0.run reports --threads 8 --parquet
```

The [source checkout][build] includes the P1 example.
See the [CLI examples][cli] for generating
passes and combining hillslope and watershed reports.

## Qualification

### Checked on this source revision

The Linux x86-64 build used Rust and Cargo 1.92.0 with the locked dependencies.
The workspace suite passed 408 tests. Three checks were skipped because they
require external agricultural, drainage and tile-pass replay inputs.

The three-year P1 run produced 1,095 daily records. The combined hillslope
command wrote a schema 2.0 HBP file, six Parquet tables and a WEPPpy
interchange 1.2 manifest. This check covers local execution and file creation.
The packaged executables, their sidecars, macOS and Windows remain untested.

### Watershed performance on the preceding implementation commit

The following [measurements][scale]
compare Rust `4f1b1aa` with its parent `fe4f73a` on a shared Linux host.
The archive supplied identical hillslope passes to both runners. The
measurements include validation, routing and Parquet output.

| Network | Workers | Elapsed | Peak resident memory |
| --- | ---: | ---: | ---: |
| 1,349 hillslopes, 560 channels, 21 years, parent | 1 | 15 min 21 s | 2.72 GB |
| Same archive, updated runner | 8 | 2 min 32 s | 0.73 GB |
| Same archive, updated runner | 16 | 2 min 1 s | 0.89 GB |
| Synthetic 50,000 hillslopes, 25,000 channels, one year | 16 | 2 min 26 s | 0.79 GB |

All 14 Parquet tables and the manifest matched the parent byte for byte
on the real network. Both selected reaches had 7,670 dates. The largest
daily changes were zero for runoff volume, peak discharge and sediment
yield. At outlet 1909, total discharge was 3,547,735,868.826172 m³ and
sediment export was 2,870,445,638.0399046 kg.

The synthetic network used repeated P1 histories with distinct hill IDs.
It stayed below the 12 GB target. A multi-year watershed with 50,000
different hillslope histories remains untested. Allow about 1.9 GB of
temporary disk per year at that size, or 3.9 GB with `--forest-sources`,
in addition to inputs and outputs. Set `TMPDIR` to fast local disk.
The [scale test instructions][load] reproduce the load.

## Compatibility and limits

- **Model agreement.** The worker comparison establishes repeatability
  against the previous Rust runner. Separate Forest comparisons still
  show differences. On [M4][timing]
  at year 3 day 121, Rust reported 6.038775 hours and Forest printed
  3.02 hours for outlet time of concentration. The native routine returned
  6.038775 hours with Rust inputs. The entering water histories need further
  investigation. See also the [remaining hillslope peak difference][peak].
- **Routing.** The connected path uses unimpounded parabolic MC4 channels
  at 600-second intervals with stable fallow channel management. Watershed
  chemistry and pond routing are unavailable. Hillslope chemistry has
  [known differences][chemistry].
- **Data exchange.** The Rust writer produces HBP 2.0. The archive test
  also exercised HBP 1.0 input. Direct Parquet includes
  [annual and average LOSS summaries][loss]
  and optional outlet timing. The [WEPPpy readback][readback]
  tested data consumption. WEPPpy's legacy executable launcher still needs
  an adapter for the Rust subcommands.

## Reverting an evaluation

Keep the previous executable, original deck, sidecars and output directory.
Use the previous executable with the original inputs in a fresh directory.
Regenerate hillslope passes from day one before routing if the producer or
input history changed. Set `--threads 1` on the current runner to check a
scheduling concern independently of a version change.

[build]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/README.md#run-it
[cli]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/README.md#direct-wepppy-parquet
[scale]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/docs/work-packages/20261214_watershed_scale/package.md#measured-runs
[load]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/README.md#large-watersheds
[timing]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/docs/work-packages/20261214_watershed_tc/package.md
[peak]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/docs/work-packages/20261213_archive_parity/p580.md#corrected-replay
[chemistry]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/docs/work-packages/20261212_fresh_mineralization/package.md
[loss]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/docs/work-packages/20261214_watershed_loss/package.md
[readback]: https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/93687a36aab36fba91a82f81f704ce1fb09037ac/docs/work-packages/20261214_direct_parquet/package.md#replay
