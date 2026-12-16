# Direct hillslope and watershed Parquet

**Implemented and verified** at Rust `b84728aa02324134b47df381f2b5e416eb5d855f`,
parent `7c4234c5`. The [CLI examples](../../user-guide.md#direct-wepppy-parquet)
cover single hills, combined hills, simultaneous HBP generation and routing.
The [schema declarations](../../../src/interchange/schema.rs) follow WEPPpy
`32d8efa320e54a017a879e7b6a1c09d670e8b478`. The pinned openWEPP `ce22bcd`
hillslope writer defaults to 1.4 and the watershed writer depends on its own
orchestrator. Here both drivers use the same 1.2 Arrow writer.

## Contract

The writer uses nullable fields with the exact names, types, order, units and
descriptions declared in WEPPpy. Each schema has the four version keys.
A batch holds up to 4,096 rows and a row group up to 16,384. Select a hill by
`wepp_id`. Groups can contain multiple hills. A dry hill can have zero EBE
rows and still has a readable schema. The driver finishes each file in staging
before publication. A new interchange directory appears by rename. Adding the
other driver’s reports uses individual no-clobber links with rollback on
ordinary errors. Readers should wait for both commands to finish.

Dates come from the simulation climate. Days, OFEs and channels are one-based.
Water year starts October 1. PASS omits the HBP day 366 padding in common years.
For channel time series and balances, `simulation_year` preserves the source
calendar year. Watershed EBE uses the one-based year of simulation. These
choices follow WEPPpyo3 `calendar.rs`, `chan_peak.rs`, `chanwb.rs`, `chnwb.rs`
and `ebe.rs`, and Forest WSHCHR and SEDOUT.

| Table | Values and checks |
| --- | --- |
| H.wat | One row per OFE-day. WATBAL and WATBAL_HOURLY use local area in m² and cumulative Q in mm. QOFE follows the current Forest Q alias. The Rust CSV retains its local diagnostic. Unfrozen plus frozen water equals SoilWaterTotal. |
| H.soil | Daily adjustment factors, surface properties and profile saturation. TSW and surface saturation use Forest’s upper 0.1 m convention. |
| H.element | All OFEs on event dates and on the first and fifteenth. CONTIN scheduled precipitation and SEDOUT event precipitation use the existing Rust partition. Ki and Kr retain Forest’s printed scale factors. |
| H.ebe | One row on each hillslope runoff date. The signed changes in SLOSS grid loads give length-weighted detachment and deposition. Extrema use cell centres. Both lengths are populated. This differs from Forest’s SEDSEG region interpolation and older text reports that omit lengths. Check signed mass closure independently. |
| H.pass | One row per hill-day from the HBP event record before fixed-point storage. The routing filter can exclude runoff found in WAT. Aggregations use runvol in m³. |
| H.loss | Five outlet sediment classes per hill. Exiting fractions are weighted by delivered mass over the full run and zero without delivery. |
| chnwb and soil_pw0 | One row per channel plane per day. Q describes the water balance before MC4 routing. Surf uses end-of-day storage. The bed model does not calculate the hillslope Ki, Kr and Tauc adjustment factors, so these are null. |
| chanwb and chan.out | Selected channels, using the existing routing balance and the same peak or timestep records as the text command. Time is in seconds and discharge in m³/s. |
| ebe_pw0 | One row per selected channel-day, keyed by element. Uses routed volume, peak and sediment from the Rust event report, including small flows. Soluble, particulate and total pollutant loads are null because channel chemistry is unavailable. |

## Replay

Run from the repository root. Python is needed only for the consumer test.
Use a WEPPpy environment with PyArrow, NumPy and DuckDB. The test uses
WEPPpyo3’s HBP reader as an independent PASS oracle. The local checkout at
`5e3540f684c8606f4140afcd72ed5a21df5ab85f` included uncommitted Gregorian
padding support in `calendar.rs` and `hill_hbp.rs`. The tested Linux library
had SHA-256 `8821299ed644be5840ca87318a73bff0f0fb3b345fbfc15d0631c8a66673e995`.
The older installed extension returned 3,294 rows by retaining nine common-year
padding slots. Use a build with `wepp-gregorian-v1` support for this check.

```sh
cargo test --workspace --locked
cargo build --release --locked
work=$(mktemp -d)
ln -s "$PWD/../wepppyo3/target/release/libwepp_interchange_rust.so" \
  "$work/wepp_interchange_rust.so"
PYTHONPATH="../wepppy:$work" ../wepppy/.venv/bin/python tools/replay_parquet.py \
  ../wepp-forest "$work/replay" --native wepp_interchange_rust
```

[Recorded output](replay.txt) lists row counts, field differences and totals.
The check stages Forest `b96bfced25b7388e930100693f5549df93375a99` inputs.
It runs from day one with the shipped management, climate, soil overrides,
hourly sentinel, groundwater, snow and PM sidecars. WQ is off. The comparisons
isolate serialization and consumer behavior. They do not establish numerical
parity between the Forest and Rust solvers.

- All 11 schemas matched WEPPpy with PyArrow metadata checks enabled.
  The workspace suite passed 397 tests with three ignored.
- M4 sediment used P1, P2 and P23 in slots 1–3, V9003 hills and a V7778
  parabolic channel at 600 s with point sampling. The combined HBP files
  and all three default watershed reports matched the parent byte for byte.
  All 3,285 PASS rows matched the current reader within the 1e-9 HBP
  storage precision. The largest runvol difference was 4.98e-10 m³ at
  hill 3, year 1, day 201. Direct output was 46.38532638549805 m³ and HBP
  was 46.385326385000006 m³. Full totals were 3093.767189025879 and
  3093.7671890240003 m³.
- All 138,661 discharge samples matched the text keys and three significant
  digits. Over 1,095 outlet days the maximum difference from the unrounded
  Rust CSV at model precision was zero for volume, peak and sediment.
  Totals were 49,595.188753 m³ and 9,207.632459 kg.
- P11 used the pinned V9002 three-OFE deck, 2000–2015. WEPPpy read all
  17,532 OFE-days and collapsed them to 5,844 days. Q matched the CSV at
  f32 precision on every OFE, calendar year and Julian day. Both terminal
  totals were 513.006983 mm. Maximum absolute sediment closure residuals
  were 1.07e-14 kg/m on M4 hills and 9.54e-18 kg/m on P11.

## Next action

Repeat the schema and consumer checks when WEPPpy changes. The replay
now includes [watershed LOSS](../20261214_watershed_loss/package.md)
and [outlet timing](../20261214_watershed_tc/package.md) and runs the
pinned Linux Forest watershed executable on a separate copy of the HBP
files. See those packages for the additional nine reports. Legacy ASCII
watershed PASS, pond routing, watershed chemistry and derived products
remain separate.
