# WEPP-Forest 1.3.1 release rehearsal

**December 20, 2026** · [Runbook](../../../release/source-distribution.md) · [Tracker](tracker.md)

The test used the tag `wepp_forest_rs_261220`, commit
`47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b`, Rust 1.92.0 and
[the original native run](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50568867412).
We retrieved and verified all three original candidate artifacts. No
binary release, replacement attachment, DOI or agency submission was made.

## Source evidence

| Item | Observed result |
| --- | --- |
| Vendored source | 239,153,835 bytes, 118 locked registry crates plus workspace sources. Preparation took 33.55 s locally. |
| Vendored archive SHA-256 | `69e28df6dfff89df1b9d35b55b651ee80f27da86afee410bdef348bb8d1db212` locally and on the hosted source job |
| Repository ZIP SHA-256 | `c59fe17080fd37eaf9fc8f7d478053f6a7b39c445c57b2076c51ed1187465d3c` from the GitHub commit archive |
| Snapshot comparison | All 12,633 tracked files matched the commit. Adding the verified Cargo configuration and vendor tree to this ZIP allowed an isolated rebuild in 69.59 s. Its 1,095-day CSV matched the native reference byte for byte. |
| Local Linux | Empty Cargo home and target directory, frozen commands in `unshare -Urn` with only loopback down. Optimized build 70.56 s, tests 86.56 s. 608 passed and four external-history tests skipped. |
| Rebuilt Linux executable | `26db88e97cc0d94aeb20ba9727070708d462b3b746839ebd6187e9ca8d4e434b`. The original starts with `52fd021e`. The outputs agreed. The release tools keep the original executable bytes. |

The first archive preserved host account metadata and caused ownership
errors on rootless extraction. Normalizing owners, modes and timestamps
resolved this. The pinned flatbuffers 25.12.19 and r-efi 7.2.0 packages
omit standalone license texts. The inventory records their declared
Apache-2.0 option and the bundled full text for those exact versions.
Review them again before distribution.

## Native checks and limits

The [three-host reconstruction](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50637606275)
used the same source archive on Linux GNU x86-64, Windows MSVC x86-64 and
macOS Apple Silicon. Each rebuilt program matched the daily, water,
event and sediment datasets across 1,095 hillslope and 365 connected
days. The harness checked 21 Parquet tables and both executable roles.
All hosted builds used empty caches and Cargo frozen mode. Only the
local Linux run demonstrated OS-level network isolation.

The local distribution rehearsal at `efe94b3` took 18.07 s and wrote
three rehearsal bundles, six JSON files and three shared notices.
All five entries in the staged checksum list passed. The extracted Linux
programs matched the candidate hashes, capabilities and example outputs.
The separate [native pair rehearsal](https://github.com/wepp-in-the-woods/wepp-forest-rs/actions/runs/50638251970)
passed both the rebuilt and repackaged role checks on all three hosts.
Each host logged two matches against all four datasets and the identical
vendored source digest.

## Failure checks and remaining work

In a disposable extraction remove `vendor/chrono-0.4.46` and run
`cargo metadata --format-version 1 --frozen`. Cargo stopped on the missing
crate. Restore it, remove `examples/p23-day94/p23.cli` and run
`cargo check --frozen --target x86_64-unknown-linux-gnu`. The compiler
identified the missing embedded input at `src/event.rs:423`.

The record command rejected the real rehearsal directory before network
access. The [release tests](../../../tools/test_release_framework.py)
exercise a delayed DOI followed by successful readback, conflicting
uploads, archive traversal, identity mismatches and index preservation
with local fixtures. At `1a7cce1` the full Python suite passed 57 tests against
the rebuilt CLI in 4.56 s, including interrupted vendoring and public
source checks before upload preview. The public tag API returned the
tested commit with read credentials. Anonymous API quota was exhausted
during this last tag check. Live verification still requires anonymous access. Use the [runbook](../../../release/source-distribution.md)
for the command sequence. Retained local evidence includes the run receipt,
both source archives, logs, native results and staged checksums under the
private recovery directory recorded in [withdrawal](withdrawal.md#outcome).

The GitHub ZIP substituted for a Zenodo snapshot in this rehearsal.
The actual Zenodo metadata, DOI resolution, tagged 1.3.2 sources, public
downloads, native final bundles and institutional decisions remain open.
