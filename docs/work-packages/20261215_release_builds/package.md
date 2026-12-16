# WEPP-Forest 1.0.0 candidate builds

**In progress.** Build Linux x86-64 (static musl), Windows x86-64 (MSVC)
and macOS Apple Silicon from one revision. Prepare the four Cargo packages
without uploading them. Stage the dated WEPPpy roles, JSON metadata,
notices, checksums and native test evidence. Defer release notes until
the builds have been reviewed. No GitHub Release, registry upload or DOI
is part of this work.

Use the [release guide](../../../release/README.md) for reproduction and the
[run-file baseline](../20261215_toml_run_files/package.md) for known results.
Keep simulation inputs, physical parameters and processes fixed. Compare
all 1,095 daily hillslope records and the 365-day connected sediment budget
across platforms. Check the sediment sources, sinks and outlet export
independently. Report the existing water residual separately.
