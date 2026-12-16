# Midnight rollover in continuous Rust runs

**Architecture in progress · 16 December 2026.** The [branch board](../../../ROADMAP.md)
orders the campaign. Use the [defect register](../../requirements/midnight-rollover.md)
for physical acceptance. The branch starts from the 1.0.0 candidate line
with shared governance from `main` at `8081723`. Keep the release candidate
review separate. Target 1.1.0 qualification after this campaign merges.

## First increment — MR-19

Rust [`e003d71`](https://github.com/wepp-in-the-woods/wepp-forest-rs/commit/e003d71363ac5bd2921a881f616acf8a1efe2b03)
gives [each OFE](../../../src/continuous/mod.rs#L121-L150) its initial inputs,
preparation and routing functions, and mutable state. Both functions now
use shared references to their closures. Temperature, tillage, prior
irrigation, erosion frost history, ET deficits, previous water storage and
both rill widths live in `PlaneState`. The hillslope still owns the shared
temperature and routing order. This step preserves existing timing. Pending
precipitation and cross-day routing remain open.

**Verification** — Linux x86-64, Rust 1.92.0. Compared the revised release
executable with the one built at `0e9b690`. Its simulation sources, dependency
lock and fixtures match the parent `96b0f2d`. For all five full histories the
daily, element, outlet and boundary CSVs and the binary passes matched byte
for byte. All printed daily differences and period total differences were
zero at the original output precision. These checks isolate the ownership
refactor. They do not establish physical correctness of rollover.

| Case | Balance | OFEs | OFE-days |
| --- | --- | ---: | ---: |
| McCall P25 | Hourly | 1 | 3,652 |
| McMinnville road | Hourly | 3 | 17,532 |
| McKenzie Bridge | Daily | 2 | 1,462 |
| Corn, soybean, wheat and alfalfa | Hourly | 1 | 2,556 |
| Sprinkler schedules | Hourly | 1 | 365 |

Run `cargo build --release --locked` at each revision and retain both
executables separately. From the revised checkout, run the
[comparison](compare-ownership.sh) with their absolute paths.

```sh
bash docs/work-packages/20261216_midnight_rollover/compare-ownership.sh "$before" "$after"
```

The locked workspace suite passed 456 tests on each build. Three external
fixture tests were ignored on both. Formatting passed on the revised tree.

## Snow-free precipitation

At Rust `5114d5e`, the [MR-19 work package](../20261216_mr19_event_state/package.md)
verifies 3.6 mm pending across the midnight report and delivery once by
00:30 on each receiver. It records the unchanged parent controls and
[downstream limits](../20261216_mr19_event_state/package.md#routed-replay-and-limits)
from the one-reach replay. The earlier baselines below remain historical.

## Ponding and storage

[MR-07 at ad7646c](../20261216_mr07_ponding/package.md#verified-hourly-path)
verified the hourly timed-rain handoff. The 80 mm fixed-grid case retains
33.960610 mm cumulative excess at 00:01 through either report schedule.
The dry-day executable case delivers 8.96 mm from depressions once.
See [replays and remaining limits](../20261216_mr07_ponding/package.md#full-histories).

## Surface recession and runon

[MR-08](../20261216_mr08_recession/package.md#verified-hourly-routing)
verified the last wet and first dry minutes, local entry and transfers in
m³ on connected hourly timed storms. The dry day now receives the final
direct or saturation return transfer once.

## Sediment through dry recession

[MR-09 at 96ec80c](../20261216_mr09_sediment/package.md#connected-histories)
matches erosion to actual water arrivals and closes five-class inventories.
OFE 2 accepts 2.356771 m³ in the first dry hour after the 60-minute
storm. After the shorter storm it receives 0.120986 kg left on the link
at midnight plus new departures. The [paired pass](../20261216_mr09_sediment/package.md#output-compatibility)
uses disposition dates for detachment. Preserve physical gross dates
in Parquet. The [early routed sediment and residual](../20261216_mr09_sediment/package.md#grand-lake)
are the parent controls for MR-10–12.

## Irrigation and event state

[MR-03 and MR-04](../20261216_mr03_mr04_irrigation/package.md#verified-irrigation)
verify steady furrow recession, five-class carry and interrupted sprinkler
requests. The [MR-19 review](../20261216_mr19_event_state/package.md#acceptance-review)
closes the specified hillslope checks. Before release review the large
change in [absolute furrow yields](../../backlog/20261216-furrow-sediment-validation.md) under the transient transport model.

[MR-02 winter phase](../20261216_mr02_winter/package.md#verified-winter-arrivals)
is verified at Rust `9cff319` against `c20bdf2`. Slot 23 now starts the
three-hour control. Both the OFE and the channel receive 2 mm today and
classify 1 mm tomorrow. The [matched histories](../20261216_mr02_winter/histories.csv)
cover 25,567 OFE-days. The largest absolute daily water residual was
0.000621 mm. In the [routed control](../20261216_mr02_winter/package.md#routed-grand-lake)
the reach still reports −0.253009 m³ over the year. Keep the reach and
pass investigations separate from the local precipitation checks.

## Hillslope delivery

[MR-05 and MR-06](../20261216_mr05_mr06_pass/package.md#verified-delivery)
are verified through the reach inlet at Rust `24c7bf2` against `0821257`.
The writer now delivers each positive terminal flux independently.
Across midnight each half of the split arrives with 0.75 m³ and 0.3 kg
per class. All 23 missing quantities were recovered. The [five histories](../20261216_mr05_mr06_pass/histories.csv)
retain upstream results on 25,567 OFE-days. Physical tile readback
passes. [Native tile differences](../20261216_mr05_mr06_pass/package.md#tile-histories)
already occur in the parent water balance and require separate study.

## Channel routing

[MR-10–12](../20261216_mr10_mr12_channel/package.md#verified-channel-routing)
at Rust `51efa4f` includes the `main` fix through `46e594b`. HBP 2.2
delivers the actual timed water and five class amounts to the 600 s grid.
The revised Grand Lake reach exports zero sediment before the 23:30
storm and 37.111693 kg by midnight. It carries 237.608675 m³ of water
and 298.319581 kg suspended into day 60. The annual water residual
is +0.000059 m³. The routed winter residual is −0.000015 m³.
Retain the [compatibility matrix](../../run-files/v1/watershed.md#source-timing).
Older hourly totals cannot identify the first wet step within the hour.

## Operations and chemical arrivals

[MR-13](../20261216_mr13_operations/package.md#verified-arrivals)
at Rust `2453658` moves dissolved species with the direct and return
crossings and preserves the source of attached mass. P11 receives
3.564765 × 10⁻¹⁰ kg pesticide before midnight and 2.238336 × 10⁻⁶ kg
on the dry day. Retain the P1 harvest, dose and residue checks and P2
hourly freeze–thaw balances. Local mobilization and reactions remain
daily. Keep the [native inventory differences](../20261216_mr13_operations/package.md#native-comparison)
separate from the arrival test.

## Report dates and final stocks

[MR-14 at 04d6c10](../20261216_mr14_reporting/package.md#verified-reports)
preserves internal detachment and deposition when all runon infiltrates.
The stopped Grand Lake history carries 2,735.218287 kg on the hill and
303.195179 kg suspended in the reach into 2022. All dated prefixes,
annual totals, tied peaks, incoming P11 chemical loads and terminal
reports passed. See the [inventory guide](../../user-guide.md#reading-a-storm-across-midnight).
Binary slots without surface export cannot encode internal settlement.

**Next action** — Complete the downstream reader gate below. Retain
[MR-15–18](../../requirements/midnight-rollover.md#protect-existing-corrections),
review [furrow yields](../../backlog/20261216-furrow-sediment-validation.md)
and replay against the final 1.0.0 baseline before merge. Native changes
remain deferred.

## wepppyo3 before campaign closure

**Open · Required before merging `midnight-rollover`.** Update the
[wepppyo3 HBP reader](https://github.com/wepp-in-the-woods/wepppyo3/blob/fd01cc0c642a5c0e2703837d7708961edc458782/wepp_interchange/src/hill_hbp.rs#L22-L24)
in a separate downstream change. At that main revision the highest
supported 2.x minor is 1. The installed Linux CPython 3.12 extension
(SHA-256 `7f67d3a8e56066d43b2fdb1ffc5360d357d61f2fcc963190c67fe288373702ad`)
rejects both regenerated Grand Lake midnight and MR-13 harvest passes
with `unsupported schema minor`. Reproduce from the Rust repository root
using the Python environment containing the extension under test.

```sh
work=$(mktemp -d)
cargo build --release --locked
python3 -B docs/work-packages/20261216_mr10_mr12_channel/grand_lake.py "$work/routed" --check-onset
/workdir/wepppy/.venv/bin/python -B - "$work/routed/midnight/output/H1.hbp" <<'CHECK'
import sys
from wepppyo3 import wepp_interchange
wepp_interchange.hillslope_pass_to_columns(sys.argv[1], 1, 0)
CHECK
```

- Parse the [Rust 2.2 EVENT](../../../src/continuous/hbp.rs#L295-L319)
  from `wepp-forest-rs/interval-v1`. Validate both 24-hour arrays and
  144 ordered rows of water volume and five class masses before reading
  groundwater and state. Check counts, finite nonnegative values and
  agreement with hourly and daily totals. Reject malformed records.
- Test Python column and Parquet imports against Rust on identical files.
  Compare IDs, dates, event kinds, surface, lateral, tile, groundwater and
  sediment amounts, including leap days and common-year padding. Preserve
  [older layouts](../../run-files/v1/watershed.md#source-timing) and existing
  schema 1 support. Keep the [weighted routing guard](https://github.com/wepp-in-the-woods/wepppyo3/blob/fd01cc0c642a5c0e2703837d7708961edc458782/wepp_interchange/src/hill_hbp_routing.rs#L80-L89)
  for any path that cannot preserve interval timing.
- Record the landed wepppyo3 revision, Rust producer revision, tested
  extension build, fixtures and comparison results here before clearing
  the board. Keep release publication and deployment separate.

Keep the historical observations below tied to their original revisions.

## Starting points

- Rust `0777dceef27a95bbde51b8fab57dd37bb71ff2c5` is the executable and
  routine baseline below. Reproduce in a checkout of that revision with the
  commands below or use the pinned [scratch probe](probe.sh) from this branch.
- Forest [WINTER](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/winter.for#L226-L235)
  selects the start. [STMTIM](https://github.com/wepp-in-the-woods/wepp-forest/blob/b96bfced25b7388e930100693f5549df93375a99/src/stmtim.for#L48-L64)
  rounds the duration and shifts a late start earlier. This is source evidence.
  The measurements here compare Rust with time overlap or its own pass reader.
  No native Forest run was used.
- Pinned [openWEPP surface routing](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/docs/specifications/science-contracts/contracts/SC-OFEROUTE-001.md#L274-L280)
  permits six hours of drainage, folds late discharge into hour 24 for erosion
  and resets the remaining surface stock. These are risks when considering
  [Lane D](../../backlog/20261215-lane-d-multi-ofe-surface-routing.md).
  Rust currently uses Forest's connected planes.
- The separate [openWEPP half-hour experiment](https://github.com/rogerlew/openWEPP/blob/6a5da664d206070706752e6764986eb5347bf91e/tests/integration/snow_free_half_hour_forcing_adapter_contract.rs#L542-L603)
  splits 7.2 mm at midnight and restores the next-day precipitation through
  a saved cursor. Reuse the test idea. The pinned openWEPP revision and
  the Rust continuous executable lack this adapter.

## Three bounded observations

From the repository root, run `bash docs/work-packages/20261216_midnight_rollover/probe.sh`.
It exports the pinned Rust tree into a temporary directory and calls the
production routines there. The three tests print historical observations.
Successful execution means the probes ran. Their outputs describe the defects.

| ID | Supplied input | Rust observation | Independent check |
| --- | --- | --- | --- |
| MR-02 | Synthetic year 1, Julian day 24, 3 mm over 10,800 s, minimum −0.25 °C, maximum 0.75 °C, phase threshold 0 °C, bare initial surface | Generated start index 23. Snow::step released 1 mm each in slots 21, 22 and 23. Bare rain override was false. | Keeping that one-based index gives 2 mm on D and 1 mm on D+1 at constant phase. The model generates this index from the date. |
| MR-03 | Fixed hourly partition input, 4 mm infiltration and 6 mm runoff, 3,600 s uniform tail. Arrival in seconds after day start below. | Full runoff appears today for every arrival tested. | Multiply the actual binary32 runoff by the fraction of the tail before 86,400 s. This isolates partitioning after the furrow solve. |
| MR-05 | Fixed effective area, surface runoff [1.5, 0] or [0.75, 0.75] mm on D and D+1 | The predicate admits 1.5 or 0 mm respectively. | Either sum is 1.5 mm. The comparison isolates the reporting threshold from infiltration and routing. |

| Arrival (s) | End relative to midnight (s) | Rust D (mm) | Overlap D (mm) | Overlap D+1 (mm) |
| ---: | ---: | ---: | ---: | ---: |
| 82,799 | −1 | 6.000000 | 6.000000 | 0.000000 |
| 82,800 | 0 | 6.000000 | 6.000000 | 0.000000 |
| 82,801 | +1 | 6.000000 | 5.998333 | 0.001667 |
| 84,600 | +1,800 | 6.000000 | 3.000000 | 3.000000 |

## McCall P25 pass readback

Replayed the [archived P25 deck](../../../diagnostics/hillslopes/cloud/am/amateurish-regimentation/wepp/runs/p25.run)
from the beginning through all ten synthetic years. One OFE, soil 9002,
KSFLAG 0, management 98.4, hourly balance, original climate, PMET and
groundwater files, snow settings 32, 6243 and 15610. The converter reads
the archived sidecars. No parameter changes. Use the example's single
inlet to read P25 as hill 1. Only the structure and pass mapping are used.
This measures the handoff before channel routing.

```bash
set -e
work=$(mktemp -d)
src=diagnostics/hillslopes/cloud/am/amateurish-regimentation/wepp/runs
mkdir "$work/output"
cp "$src"/p25.* "$src"/*.txt "$work/"
cp examples/run-files/pw0.{run.toml,str} "$work/"
python3 tools/convert_run.py "$work/p25.run"
cargo build --release --locked
bin=target/release/wepp-forest-rs
"$bin" run "$work/p25.run.toml" > "$work/daily.csv"
"$bin" write-pass "$work/p25.run.toml" 1 > "$work/output/H1.hbp"
"$bin" pass-boundary "$work/pw0.run.toml" > "$work/pass.csv"
python3 - "$work" <<'PY'
import csv
import sys
from pathlib import Path

root = Path(sys.argv[1])
area = 798.0769333333334 * 300.0  # P25 width and length in m
with (root / "daily.csv").open() as f, (root / "pass.csv").open() as g:
    rows = []
    for d, p in zip(csv.DictReader(f), csv.DictReader(g), strict=True):
        key = (d["simulation_year"], d["julian_day"])
        assert d["ofe"] == "1" and key == (p["year"], p["day"])
        q, volume = float(d["runoff_mm"]), float(p["surface_m3"])
        rows.append((key, q, volume))
missed = [row for row in rows if row[1] > 0 and row[2] == 0]
print(len(rows), len(missed), missed)
print("largest gap", max(rows, key=lambda r: abs(r[1] - r[2] * 1000 / area)))
print("mm", sum(q for _, q, _ in rows), sum(v for _, _, v in rows) * 1000 / area)
PY
```

The two CSVs matched on 3,652 dates. **Six of 61 positive runoff days
had zero surface volume in the pass.** The first was 5/097 at 0.40280634 mm.
The largest daily difference was 9/107 at 0.89764595 mm over 239,423.08 m²,
about 214.917 m³ versus 0 m³. The six omitted depths totaled 2.98152494 mm.
Over the full history the hillslope reported 747.17977644 mm and the reader
returned 178,178.228943 m³, equivalent to 744.198216 mm. The small additional
difference includes rounding and area conversion. Daily CSV displays
round-trip values and the HBP volume field uses 10⁻⁹ m³ increments.
The P25 replay establishes the effect of the daily cutoff. It cannot identify
a storm spanning midnight. P25 exported no sediment, so the paired sediment
case still needs a separate test.

## Verification and follow-up

The release build, all three observations and the P25 readback completed.
`cargo test --workspace --locked` passed 456 tests with three ignored,
including passing checks for the MC4 endpoint, channel sediment carry,
hourly placement, frost exchange and pond step limits.

For each correction, keep this baseline intact. Record the new Rust and
Forest revisions, any parameter or sidecar differences and the first
changed date and hour by OFE or reach. Follow the [hourly event study](../20261214_hourly_event/package.md)
for multi-OFE controls and the [channel comparisons](../../replays/channels.md)
for downstream checks. Track implementation and verification by MR number.
