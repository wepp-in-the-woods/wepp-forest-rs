# Advertise watershed sediment capabilities in 1.3.3

**Published and verified · December 20, 2026**

The [1.3.2 release](../../../release/wepp_forest_rs_261221_release_notes.md)
implements automatic daily channel sediment, opt-in annual attribution
and a configurable event threshold. Both JSON sidecars accurately mirror
the executable, but its capability response omitted all three features.
Keep those issued files unchanged. A consumer should be able to discover
support without inferring it from a release date.

## Acceptance checks

Both executable names share one program. Check the [four declarations](../../run-files/v1/README.md#release-metadata-and-wepppy)
against each executable and reject missing fields, false flags, numeric
booleans and any tracing version other than integer 1. Preserve prior
rehearsals. A positive capability does not turn on tracing.

Run `cargo test --workspace --locked --no-fail-fast` and Python discovery
with `WEPP_FOREST_TEST_BIN` set to that build. Run the [native matrix](../../../release/README.md#native-build-and-comparison)
on the candidate commit. For each target, replay the connected pass
with default settings and with a 1 kg tracing threshold. Require daily
channel output by default, annual output on request and identical daily
sediment budgets. Check final archives again before promotion.

This is a metadata correction. The [routing and memory measurements](../20261220_optional_hillslope_tracing/results.md)
remain the relevant performance evidence because the routing code and
defaults did not change. Retain the verified 1.3.2 pair for rollback.
Follow the [source release procedure](../../../release/source-distribution.md)
for publication. Downstream selection and deployment are separate.

## Qualification results

[Native run 50665514350](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50665514350)
qualified commit `65990305d76f8aa5065e3ba4a43a6e104ea957c2` on Linux,
Windows and Apple Silicon. The [approved notes](../../../release/wepp_forest_rs_261222_release_notes.md)
record the target hashes and model checks. Compared with 1.3.2, all six
sidecars added exactly the four fields, and all twelve example CSVs
matched byte for byte. The accepted numerical baseline is unchanged.

The local source package SHA-256 was
`d8a19b9433c3d0dd4ef136eee6440e0bbb3a7b83e385da20e8d47946c791a797`.
Its 118 locked dependencies and license inventory matched 1.3.2.
The extracted Linux source built and passed 612 tests with empty caches,
frozen Cargo and networking disabled. Four external-history tests were ignored.
The GitHub commit ZIP matched the tracked tree. A local rehearsal checked
the three bundle digests and replayed both extracted Linux roles.
Keep the rehearsal archives separate from public releases.

## Public release

The operator authorized the full release on December 20, 2026 UTC.
[Release 261222](https://github.com/wepp-in-the-woods/wepp-forest-rs/releases/tag/wepp_forest_rs_261222)
and [version DOI 10.5281/zenodo.25460665](https://doi.org/10.5281/zenodo.25460665)
identify the tested commit. The Zenodo snapshot matched the tracked tree
and reproduced the Linux example offline with the vendored dependencies.
All three platforms [rebuilt the source](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50666573689).

The [hosted qualification](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50667573403)
provided the final archives. Independent local packaging preserved different
timestamps, owners and file modes. All 14 file contents per platform matched.
Use the hashes of the hosted archives in the [release record](../../../release/records/wepp_forest_rs_261222.json).
The [anonymous download replay](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50668106847)
matched all four datasets on Linux, Windows and Apple Silicon. Both
1.3.2 programs per platform remain available in their original bundles.
All six 1.3.2 asset IDs and digests were unchanged.
