# Multi-constituent pollutant export

**Rust implemented · WEPPpy pollutant integration on hold · 19 December 2026** · [Model specification](../../requirements/pollutants.md) · [Annual channel columns](../../requirements/pollutants.md#pollutantchannelparquet)

**Next action** — Follow the [HBP 2.3 interval and reader package](../20261219_hbp23/package.md).
Hold WEPPpy pollutant selection, controls, reports and maps for a separate
work package. Publication and deployment are outside this package.

## Outcome

**Decision · 19 December 2026.** V1 estimates delivery from hillslopes only.
The target applications have sparse hillslope data and rarely have channel
concentration measurements. Keep channel runoff, erosion and storage physics
intact. Channel runoff and fresh erosion supply zero pollutant mass. Stored
hillslope material keeps its load through deposition and remobilization.

A hillslope run can select a fixed-concentration panel. A watershed run reads
the coefficients once per hill and routes the associated masses. A user can
map annual hillslope yield, see how much hillslope sediment each reach
holds at year-end and inspect daily outlet loads.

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
  [annual LOSS](../../../src/interchange/loss.rs) leave legacy pollutant
  fields null. The [interval sediment work](../20261215_channel_sediment_storage/package.md)
  supplies class-specific transfers and persistent bed stocks.
- Pinned openWEPP `ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2`.
  The [legacy parser](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/phosphorus.rs)
  handles one phosphorus file. The [HBP metadata reader](../../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs)
  skips the old concentration values.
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

## Implementation and acceptance

The local Linux release build came from `12f1ca4de13731661fa99c23fbf645108d09bdcb`
on `feature/pollutants-v1`. Both scratch roles had SHA-256
`1202a1f54623804ede75b69a45fb192a62863130aa49fad15790802ac29191bf`.
No issued release, installed binary or published sidecar changed.

| ID | Status | Evidence |
| --- | --- | --- |
| P-01 | Passed | [Reader tests](../../../tests/run_files.rs) cover missing and malformed panels, ordering, invalid concentrations and channel rejection. An invalid legacy file had no effect on the connected run. |
| P-02 | Passed locally | [Pass tests](../../../tests/parquet.rs) compare directories and compressed block CRCs, reject malformed metadata and mixed passes, and check daily and SRC3 rejection. |
| P-03 | Passed | Annual hill loads agree with the independent P calculation below. A five-year tile run and a groundwater-only tracer check the subsurface pathways. |
| P-04 | Passed on test decks | [Routing tests](../../../src/channel_pollutants.rs) cover storage, clean water, losses and repeated release. Three tributary tracers recover the outlet's daily hillslope sediment from the independent bed inventory. |
| P-05 | Passed | [Replay](replay.py) checks schema version, nullability, calendar keys, concentration units, annual sums, bed carryover, expected files and unchanged carrier reports. |
| P-06 | Partial · On hold | Both CLI declarations and packaged roles passed. WEPPpy read all three previews and rejected the unpinned build. Positive launcher selection and map consumption remain open. |
| P-07 | Local checks passed | 460 Rust tests passed, three existing external-fixture tests were ignored. All 20 Python tests in the clean tree passed. See the measured panel sizes below. |

### Pass compatibility

Use the [2.3 metadata extension](../../requirements/pollutants.md#pass-boundary)
with paired hourly passes. The 2.2 layout in `origin/main` at `09e1354`
already carries different interval data. This branch starts from the 1.0.0
candidate, rejects 2.2 and retains 2.1 day payloads. Coordinate the extension
with the current release line and other HBP readers before distribution.

### Water accounting

The [connected example](../../run-files/v1/README.md#run-the-included-storm)
uses Grand Lake with an 80 mm storm on day 1, a single 9.2690359375 ha
hillslope and one reach. The existing day 1 water residual is −279.3505859375 m³.
The sum of discharge, ending storage and positive loss is 4,435.455619812012 m³.
Dividing the mixed mass by opening water plus inflow and applying that
concentration to all three destinations would allocate 106.72% of the mass.
For TP that would give 0.01132679 kg dissolved export on day 1.

Use daily destination shares instead. This allocates 0.01061341 kg to
day 1 discharge and conserves the supplied mass. The hydrologic residual
remains an uncertainty in predicted concentrations. The sediment calculation
uses the actual 600 s release and passage fractions for each class.
Physical routing runs once, independently of panel size.

### Full-history checks

The one-year example produced 9,328.806521 m³ of discharge and ended
with 9,882.996623 kg of hillslope sediment in the bed. Results below are
kg of the constituent. Calculations used the unrounded Parquet doubles.

| Pathway | Hill | Outlet | Stored at year-end | Lost with water |
| --- | ---: | ---: | ---: | ---: |
| Dissolved P | 0.030916680 | 0.030351194 | 0.000176836 | 0.000388649 |
| Particulate P | 16.324685988 | 6.441689365 | 9.882996623 | 0 |

Total delivery was 6.472040560 kg P and 7.748486664 kg nitrate as N.
The replay reconstructs daily dissolved P from H.pass volumes at HBP
precision and chanwb destinations. The largest absolute daily residual was
2.17 × 10⁻¹⁹ kg. Annual residuals were −3.47 × 10⁻¹⁸ kg dissolved and
+1.78 × 10⁻¹⁵ kg particulate. There were 294 zero-flow days per ID.

- Repeating the climate in 2000 and 2001 with a copy of February 28 on
  leap day produced 731 days per ID. The second year closed with
  20,615.148978 kg of hillslope sediment, a change of +10,732.152355 kg.
  The [small fixture](channel.csv) checks a negative change.
- The five-year Forest tile fixture delivered 23,146.893554 m³ through
  drains. Both IDs recovered the lateral plus tile volumes once per year.
  A separate groundwater-only tracer supplied 0.093178244 kg from the hill.
  A 1 ha admission threshold gave 0.091483336 kg at the outlet. At 100 ha
  all baseflow bypassed the network and the outlet load was zero.
- [Native ANNCHN](native.sh) used [Cedar's coefficients](https://github.com/wepp-in-the-woods/wepp-forest/blob/21b838a04/docs/work-packages/20261214_cedar_p296/runs/phosphorus.txt)
  on the same annual inputs as Rust. For 3,398.627685547 m³ runoff,
  5,180.199189663 m³ subsurface flow, zero baseflow and 16,324.685988173838 kg
  sediment, Forest printed 0.0309166834 and 16.3246861 kg P. Rust gave
  0.030916679815293 and 16.32468598817384 kg. The differences fit single
  precision. The synthetic 1,000/500/200 m³ and 1,000 kg case gave
  0.00600000005 and 1 kg in Forest and 0.006 and 1 kg in Rust.
  These comparisons cover the hillslope formula only.

### Panel size

One Linux run per case, one watershed thread. File sizes are bytes.
Peak RSS is the larger of the two process peaks in KiB. Seconds include
both CLI calls. The 50 and 100 ID cases repeat TP coefficients under
different IDs, which favors Parquet compression. These small runs do
not establish memory or timing for a production watershed.

| IDs | HBP | Hill | Channel | Outlet | Peak KiB | Seconds |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 34,326 | 0 | 0 | 0 | 11,084 | 0.197 |
| 1 | 34,365 | 4,865 | 4,277 | 10,666 | 11,096 | 0.176 |
| 2 | 34,422 | 4,935 | 4,320 | 13,836 | 11,116 | 0.196 |
| 50 | 37,550 | 5,123 | 4,535 | 15,337 | 12,120 | 0.207 |
| 100 | 40,800 | 5,412 | 4,818 | 20,309 | 12,900 | 0.276 |

All 19 existing Parquet files, the manifest and three sediment CSVs
matched byte for byte across panel sizes. With the option omitted the
entire output including HBP matched a build from `2f3bd93`.

### WEPPpy handoff

The [packaging tests](../../../tools/test_run_files.py) reject incomplete
and unsupported versions. WEPPpy's paired reader accepted its installed
`wepp_261210` and `wepp_forest_rs_261219` without a v1 flag, read both
candidate sidecars and rejected unverified, swapped-role and wrong-hash
candidates. The generic interchange preview loaded the fields and both IDs
from each table. This does not enable v1 selection in WEPPpy.

Defer the following work to a separate WEPPpy pollutants package.
On a qualified pair, implement [version dispatch](../../requirements/pollutants.md#release-sidecars-and-wepppy)
and test the launcher from control writing through report selection.
Verify maps use one sediment stock and discharge per reach and year even
when two IDs are selected. Keep the existing release integrity checks.

## Reproduce

Use Linux, GNU time, Cargo, gfortran and Python 3.11+ with PyArrow.
The optional arguments below assume checkouts at the revisions above.
Omit `--wepppy` for a standalone run and `--forest` to skip the tile fixture.
For the optional byte comparison, supply `--baseline` with the path to
a release binary built from `2f3bd93` in a separate checkout.

```sh
cargo test --workspace --locked
cargo build --release --locked
python3 -m unittest discover -s tools -p 'test_*.py'
pkg=docs/work-packages/20261219_pollutants
python3 "$pkg/check.py"
sh "$pkg/native.sh" ../wepp-forest
PYTHONPATH=../wepppy ../wepppy/.venv/bin/python "$pkg/replay.py" --wepppy --forest ../wepp-forest
```

The [example check](check.py) also verifies the specification's TOML,
column names, [four-day outlet example](outlet.csv), signed bed changes,
dry-day concentrations and sidecar fragment independently of the executable.
