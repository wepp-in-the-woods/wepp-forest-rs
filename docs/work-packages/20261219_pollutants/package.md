# Multi-constituent pollutant export

**Requirements drafted · 19 December 2026** · [Model specification](../../requirements/pollutants.md) · [Annual channel columns](../../requirements/pollutants.md#pollutantchannelparquet)

**Next action** — Start P-01 with the two-constituent hillslope example.
Coordinate the HBP layout for P-02 and verify a pass round trip.
The model, WEPPpy adapter and release declarations remain unimplemented.
This package leaves the 1.0.0 candidate and prior releases unchanged.

## Outcome

**Decision · 19 December 2026.** V1 estimates delivery from hillslopes only.
The target applications have sparse hillslope data and rarely have channel
concentration measurements. Keep channel runoff, erosion and storage physics
intact. Channel runoff and fresh erosion supply zero pollutant mass. Stored
hillslope material keeps its load through deposition and remobilization.

A hillslope run can select a fixed-concentration panel. A watershed run reads
the coefficients once per hill and routes the associated masses. A user can
map annual hillslope yield, see how much hillslope sediment each reach
holds at year-end and inspect daily outlet loads. WEPPpy can select the
correct input and reports for a verified binary pair.

| Report | Frequency | Primary measures |
| --- | --- | --- |
| [Hillslope](../../requirements/pollutants.md#pollutanthillparquet) | Annual | Pollutant loads by pathway and yield per hectare |
| [Channel](../../requirements/pollutants.md#pollutantchannelparquet) | Annual | Year-end hillslope sediment, signed change, discharge and pollutant export |
| [Outlet](../../requirements/pollutants.md#pollutantoutletparquet) | Daily | Discharge, sediment export, pollutant loads and concentrations |

Keep detailed transfer accounting in development tests. Do not generate
`pollutant.hill.daily.parquet` or `pollutant.channel.daily.parquet`.

## Baseline and dependencies

- Rust `8f6832b600089b1ef973796433a1f9b40bd965a8`. The
  [TOML reader](../../../src/runfile.rs) rejects unknown inputs.
  [Watershed events](../../../src/interchange/watershed.rs) and
  [annual LOSS](../../../src/interchange/loss.rs) currently leave pollutant
  fields null. The [interval sediment work](../20261215_channel_sediment_storage/package.md)
  supplies class-specific transfers and persistent bed stocks.
- Pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`.
  The [legacy parser](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/phosphorus.rs)
  handles one phosphorus file. The [HBP metadata reader](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs)
  skips the old concentration values. Coordinate the header change with
  pass producers and consumers before selecting a version.
- Forest `21b838a04a0ed49670af828da7b14c86168bd9b6`.
  [Input order](https://github.com/wepp-in-the-woods/wepp-forest/blob/21b838a04/src/main.for#L493-L506)
  and [hillslope loads](https://github.com/wepp-in-the-woods/wepp-forest/blob/21b838a04/src/endchn.for#L129-L145)
  support a bounded comparison. [Outflow scaling](https://github.com/wepp-in-the-woods/wepp-forest/blob/21b838a04/src/wshchr.for#L887-L895)
  and [a shared sediment coefficient](https://github.com/wepp-in-the-woods/wepp-forest/blob/21b838a04/src/wshdrv.for#L533-L541)
  cannot establish conservation with stored water or mixed sources.
- WEPPpy `f08d09da61199510fd394714399fe89d61f6df9d`.
  `wepp_runner/wepp_binary_capabilities.py` selects two Boolean features.
  `wepp_runner/forest_release.py` verifies pinned sidecars and compares
  executable capabilities. Add the pollutant fields and version dispatch
  to the paired reader when integrating a qualified release.

## Open decisions

1. **Hillslope inputs.** Review the tile/lateral convention and matching
   panel IDs. Define how to account for baseflow that bypasses the entire
   network below the admission threshold.
2. **Pass layout.** Agree a new revision and explicit timing layout with
   openWEPP. Preserve the legacy 2.x offsets. Identify which routing modes
   can expose all required carrier transfers. Start with paired hourly
   passes. Document unsupported combinations before enabling selection.
3. **Water accounting.** Check whether every step exposes a consistent
   mixing volume, outflow, loss and stored water. The [connected storm](../20261215_toml_run_files/package.md#acceptance-evidence)
   has a recorded water residual. Measure its effect independently. Reject
   negative stocks and unexplained mass creation. Do not hide a discrepancy
   in a fitted concentration or a residual cutoff.

## Implementation and acceptance

| ID | Depends on | Work and evidence required |
| --- | --- | --- |
| P-01 | Input review | Add the optional hillslope TOML panel. Reject channel concentration inputs. Test omitted, unreadable, duplicate, negative, nonfinite, zero and reordered entries. An unrelated `phosphorus.txt` has no effect. |
| P-02 | P-01 and layout agreement | Round-trip IDs, names and concentrations through HBP. Check malformed lengths, incompatible passes, wrong IDs and old files. Compare daily payloads across panel sizes and show that only metadata grows. |
| P-03 | P-01 | Compute per-pathway loads and annual hill rows. Check a single pathway at a time, tile flow, a baseflow-only day and five sediment classes. Confirm unchanged hydrology and erosion. |
| P-04 | P-02, P-03 and water accounting | Route two contrasting hillslope concentrations through a confluence. Test admission, transmission loss, clean dilution, stored-water release, deposition, repeated remobilization, fresh erosion and year rollover. Close each phase and the network independently. |
| P-05 | P-04 | Publish annual hillslope and channel tables and the daily outlet table. Verify keys, units, leap days and null concentrations on dry days. Sum daily outlet discharge and loads against the terminal reach by calendar year and ID. Check that no daily spatial tables appear. Keep disabled runs unchanged. |
| P-06 | P-05 | Verify both sidecars against the CLI, package a connected run and test WEPPpy selection and table ingestion. Cover legacy Forest, unsupported Rust, mismatched roles, bad hashes, partial declarations and unknown versions. |
| P-07 | P-06 | Run the locked workspace tests and a rebuilt release replay. Measure pass bytes, peak memory, time and report sizes with 0, 1, 50 and 100 IDs. Record revisions, deck inputs, full history, phase residuals and period totals here. |

Use the [connected run example](../../run-files/v1/README.md) first. For the
single-P comparison, use [Cedar's four coefficients](https://github.com/wepp-in-the-woods/wepp-forest/blob/21b838a04/docs/work-packages/20261214_cedar_p296/runs/phosphorus.txt)
with identical delivered fluxes in both routines. Separate differences in
carrier volumes from differences in the load calculation. Keep event traces
in scratch copies. Validate the new mixing and stock behavior by independent
mass balances. No release publication or deployment is part of this package.

## Development checks

Use the sum of `closing.stored_hill` over classes from the
[bed inventory](../../../src/channel_storage.rs) for the year-end hillslope
sediment stock. Cross-check its annual change against hillslope-origin
deposition less release. Include sediment arriving from upstream, even
after repeated storage. Test positive, zero and negative change. Adding
another constituent must leave these dry masses and discharge unchanged.
Check WEPPpy map aggregation with two IDs to catch double counting.

Independently close each constituent balance for each reach and time step.
Retain residuals in test evidence. Assess roundoff from operand scale,
precision and operation count. An error in one balance cannot be offset by
another.

```text
opening dissolved + incoming dissolved
    = dissolved export + transmission loss + closing dissolved
incoming particulate + remobilization
    = particulate export + deposition
opening bed + deposition = closing bed + remobilization
```

These balances use kg of the constituent. The two sediment measures on
the channel report use kg of dry sediment. Start a reach with zero pollutant
stock and supply only local runoff and fresh erosion. Require zero pollutant
export and storage even with positive water and sediment discharge. Repeat
with a stored hillslope load to check release without a new hillslope input.

## Reproduce the draft checks

From the repository root with Python 3.11 or later on Linux, run

```sh
python3 docs/work-packages/20261219_pollutants/check.py
```

The [check](check.py) reads the TOML, report columns and capability
fragment from the specification. The [annual channel](channel.csv) and
[daily outlet](outlet.csv) examples show one constituent at the terminal
reach over four days spanning New Year. Other days contribute zero in
this abbreviated fixture. Production outlet files include every day.

- **Hillslope sediment.** Of 1,000 kg delivered in 2025, 350 kg settles
  and 100 kg leaves the bed. The year ends with 250 kg. A further 100 kg
  leaves in 2026, so the second row reads 150 kg remaining and −100 kg
  change. The 40 kg of channel-derived sediment stored from 100 kg of
  fresh erosion is excluded from both hillslope measures. The other 60 kg
  contributes to sediment export and carries zero P.
- **Outlet.** The two wet days in 2025 export 0.754 kg P in 1,200 m³.
  The first day of 2026 exports 0.101 kg P in 300 m³. The next day has
  zero flow and null concentrations. The two-year supply of 1.006 kg P
  equals 0.855 kg exported, 0.150 kg on the bed and 0.001 kg lost with water.
- **Packaging.** Two temporary stub executables supply the draft features
  to the real [sidecar generator](../../../tools/release_sidecars.py).
  This checks preservation of both declarations without running a pollutant
  binary or WEPPpy.

**Result on 19 December 2026** — The synthetic stock changes, daily-to-annual
sums, dry-day concentrations, mass balances and both stub sidecars passed.
