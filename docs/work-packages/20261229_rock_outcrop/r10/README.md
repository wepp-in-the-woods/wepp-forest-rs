# R10 · Disturbed OSS in Config Builder

30 December 2026 · [Campaign](../package.md) · [Recipe, pins and results](results.json) · [Independent audit](verify.py) · [Release handoff](handoff.md)

**Six fresh projects reproduced the six R9 shared-weather controls through the watershed outlet.** The new preset is available only in WEPPpy's isolated qualification application. Existing installations, executable choices and defaults stay unchanged.

## What a project selects

Config Builder normally opens with the standard controls. In a qualified runtime select **Disturbed OSS** and a daily source, then choose **Daily** (default) or **Hourly temperature**. The fixed recipe uses WBT, multiple OFEs, the Disturbed OSS v1 management map, Forest soil v2, distributed drainage, Harder–Pomeroy with the hourly pack, HBP 3.0 and the GW8 watershed reader. The server checks the CLIGEN generator and both Forest roles, survey builder, catalog and mapping. An unavailable inventory leaves the ordinary Builder usable. A changed recipe requires fresh review.

Daily uses a standalone v2 climate and Forest's smoothed temperature. Hourly uses a v3 climate with 24 bounded temperatures a day. ERA5-Land supplies timing only. The provider still supplies daily weather and humidity. The gridMET fixture provides RH extrema. Daymet supplies vapor pressure and PRISM supplies VPD endpoints for deriving the daily RH extrema. All three use MELODIST H4. A provider or reconstruction change requires a new project in this version.

## What reached the gauge

Total routed water in m³ over 2019–2020, including leap day. These are engineering checks on one Grand Lake example hill and channel with synthetic daily forcing. The three columns use the same daily data within each row. The last two columns use different temperature histories.

| Humidity source | Daily | Hourly with R9 synthetic air | Hourly with retrieved ERA5-Land air |
| --- | ---: | ---: | ---: |
| gridMET | 29,313.2 | 28,485.0 | 30,175.6 |
| Daymet | 25,902.5 | 25,565.1 | 26,764.0 |
| PRISM | 29,109.5 | 28,498.3 | 30,128.1 |

The two synthetic controls for each source reproduce the [R9 results](../r9/results.json) byte for byte for the effective climate and soil, HBP and all 23 recorded output files. Each hourly project then ran again with 17,544 hours from the [cached Tahoe airport donor](../r9/full_air.json), with no network requests. The largest absolute daily basin residual in the nine runs was 0.0000481 m³. The [individual results](results.json) include total sediment in kg. The largest export was 0.0157 kg. This small fixture cannot qualify erosion response.

The sign of the hourly change relative to Daily reversed with the donor in every row. Timing matters even when the daily extrema agree. The donor location, synthetic daily inputs and example model geometry do not describe a single field site. Use observed hydrographs in the later regional tests to assess predictive skill.

### Why the retrieved-air identities differ

The R9 standalone preparation wrote the daily and hourly input tables with Arrow 16.1.0. The WEPPpy qualification runtime used 23.0.1. The corresponding Parquet files have different bytes. CLIGEN includes input hashes in its run identity. The audit checks the pinned R9 climate digest first, compares both decoded input tables, checks the station and YAML bytes and compares every generated column except run_id. All values agree for each source. The audit separately verifies the exact new file digest in both model controls. Preserve both identities in a replay.

## Soil, copies and recovery

The example uses 75% survey unit 61857 and 25% 61825. The 5% exposed fraction coexists with the forest selection (42). The controls use the same Zygore base and Disturbed forest loam specialization as R9. The audit reads the actual per-OFE soils.parquet row, checks the immutable base, evidence, mapping and effective soil digests, then follows the hill and watershed run files. Inspect source components and exclusions before interpreting a representative profile.

Both gridMET projects were forked under independent IDs. Re-admission produced distinct generations with identical inputs, pass and output bytes. Replacing their footprints with unresolved unit 61829 blocked publication. Both retained the previous generation and a failed attempt. ZIP restoration matched the archived inventory. The test also exercised a withdrawn runtime, stale revisions, altered binary pins, linked project files, malformed configuration and ordinary selections.

A separate fork attempt exposed an existing path-rewrite problem. When the destination was the source ID plus `-fork`, the saved working directory ended in `-fork-fork`. The shared fork owner should cover this case before live rollout. Use distinct IDs for this replay. The campaign leaves the shared fork implementation in place.

The isolated application runs the three authenticated Builder handlers with substituted test identities, reservations and disposable project roots. The project controllers, generator, survey kernel, Forest runs, copy and archive operations are real. The verified export comes from the paired job. Live authentication, normal report browsing and unrestricted regional source preparation remain open.

## Reproduce the checks

Use an isolated WEPPpy checkout at `8e98321b9` on feat/r10-disturbed-oss. Contract checkpoint 3964fe399 precedes the implementation. See docs/work-packages/20261226_forest_rs_soils/artifacts/r10.md in that checkout. The [pinned R9 inventory](../r9/fixtures.sha256) identifies the binaries and survey responses. The [handoff](handoff.md) records the companion revisions.

1. Follow the [R9 instructions](../r9/README.md#reproduce-the-checks) for the isolated runtime, disposable Redis and fixture mounts. Verify the fixture checksums. Retain the pytest temporary root. Keep the result directory writable and separate from the immutable assets.
2. Preserve the R9 full_air.py workspace as air, including the original hourly/job results for each provider. Verify those baseline files against [full_air.json](../r9/full_air.json). Mount only its three cached blocks at /opt/air read-only for WEPPpy. Missing fixture mounts can skip manual coverage. Require both fresh exports and the R9 controls.
3. From WEPPpy run the manual tests. Use the same paired extension and interchange reader as R9. The test invokes the real paired worker directly. No public endpoint submits work.

```sh
wctl run-pytest --profile python -- tests/microservices/test_disturbed_oss.py tests/nodb/test_forest_inputs.py -xqs
```

From the Forest-RS root, set tmp to the host copy of the receipt's pytest basetemp, out to the host mount for /opt/receipt and air to the R9 air workspace. Use [Forest Python](../../../python.md). The audit reads the saved generations even after the retrieved-air replacement. The working directory, IDs and elapsed time do not enter the summary.

```sh
k=docs/work-packages/20261229_rock_outcrop
p=$PWD/.venv/bin/python
"$p" -B "$k/r10/verify.py" "$tmp/test_recipe0" "$out/r10.json" "$out/retrieved.json" "$air" > "$out/checked.json"
cmp "$out/checked.json" "$k/r10/results.json"
"$p" -B "$k/r9/audit.py" "$tmp/test_qualification0" "$out/results.json" > "$out/controls.json"
cmp "$out/controls.json" "$k/r9/results.json"
"$p" -m json.tool "$out/multi.json" > "$out/five.json"
cmp "$out/five.json" "$k/r9/multi.json"
```

## Verification record

All 11 fixture checksums passed. The isolated manual suite ran five tests in 433.88 seconds with six warnings. WEPPpy receipt `1bad4e2d8b364d149e1957158b0e5926` covers the six creations, two copies, three retrieved-air replacements, the 12 prepared-project controls and the five-OFE check. The separate audit reproduced all 12 R9 rows and the five-OFE summary. The two gridMET copies matched the parent output digests after restore.

The affected-domain suite passed 2,189 tests, skipped 53 and reported 30,548 warnings in 439.58 seconds. Receipt `1b4bb45f43c143d4b961c886eeeb36c6` covers the affected Python domains. Both checkout and runtime checks passed. The JavaScript suite passed 1,218 Jest tests and 12 Node tests. ESLint passed. The WEPPpy tracker records review scope and regression details.

The broad WEPPpy check identified two historical publication inventories that track the management lookup. The only new branch in that file handles the exact Disturbed OSS v1 name. The three map files have identical contents. The 96 Disturbed cases reproduced all 768 output digests and the report. All 516 Roads profile summaries, management readbacks, 3,612 output hashes and 1,032 template hashes agreed with publication. The existing Roads warning about stale full-project routing remains in force. WEPPpy revisions `6069f7395` and `35a4d9c2c` record those independent reviews.

At `35a4d9c2c` the final isolated broad suite passed 14,936 tests with 578 skipped, 1,154 deselected and 31,415 warnings in 2,311.84 seconds. Receipt `341b65ff431b4a0eb048064492fdff10` passed checkout and runtime validation. The regular suite omits the private mounts. Keep the separate manual test evidence above.
