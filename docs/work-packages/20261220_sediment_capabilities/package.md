# Advertise watershed sediment capabilities in 1.3.3

**Native qualification pending · December 20, 2026**

The [1.3.2 release](../../../release/wepp_forest_rs_261221_release_notes.md)
implements automatic daily channel sediment, opt-in annual attribution
and a configurable event threshold. Both JSON sidecars accurately mirror
the executable, but its capability response omitted all three features.
Keep those issued files unchanged. A consumer should be able to discover
support without inferring it from a release date.

## Verification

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
