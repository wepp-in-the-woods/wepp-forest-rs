# Release documentation

**Draft ready.** Based on Rust `93687a36aab36fba91a82f81f704ce1fb09037ac`.
Document the local build, the planned `wepp_forest_rs_` artifacts and
one shared release note for qualification. Plan for Zenodo to archive
tagged source releases and supply the version DOI for all target sidecars.
Leave packaging, CI, repository linking and publication for later.
Keep [the historical audit](../20261212_release_audit/package.md)
and [the watershed measurements](../20261214_watershed_scale/package.md)
tied to their tested revisions.

Checked the documented Cargo commands and bundled P1 example. Verified the
sidecar naming and paired identity rules against WEPPpy
`32d8efa320e54a017a879e7b6a1c09d670e8b478` and the release notes
convention against Forest `b03b7b644b81e961e775778fec672f6aa5e6e8e7`.

## Evidence

The [guide](../../../release/README.md) contains the commands. On Linux
x86-64 with Rust 1.92.0, the locked workspace suite passed 408 tests with
three external fixtures ignored. The release executable produced 1,095
daily P1 rows and wrote HBP 2.0 plus six Parquet tables and the 1.2
interchange manifest. The local executable SHA-256 was
`a0a0bc6ce721d4968c335c5febcb8d0ad977b1575fb5e47a1d346d550124ee5a`.

The [draft notes](../../../release/wepp_forest_rs_unreleased_release_notes.md)
keep current results separate from historical model comparisons. No release
tag, package, binary sidecars or CI jobs were created.

## Next action

The [TOML package](../20261215_toml_run_files/package.md) subsequently
implemented sidecar generation and checked a staged Linux pair with the
existing WEPPpy metadata reader. Verify the invocation adapter and each
release target before publishing. Test sidecars with and without the
proposed `source_doi`. Check that packaging preserves the final notes
and that both sidecars resolve them after extraction.
