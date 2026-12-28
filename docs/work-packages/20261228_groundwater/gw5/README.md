# GW5 · Where the hillslope hands off its water

28 December 2026 · [Groundwater package](../package.md) · [HBP 3.0](../../../requirements/hbp-recharge.md) · [GW2 wire and reporting rules](../gw2/README.md)

The isolated Forest-RS writer passes the hillslope checks. **Give the
watershed the accepted bottom drainage of every OFE once per real day.**
Give the receiving channel only the lateral flow leaving the final face.
Water still in the soil stays there. GW5 neither routes the new passes nor
estimates a sediment benefit.

The [writer patch](writer.patch) and [daily projection](projection.rs)
apply to Forest-RS 1.3.3 at `8a2c44e3`. A v2 distributed hourly run file
with `outputs.pass_layout = "interval_recharge"` and `pass = "H<ID>.hbp"`
uses 3.0. The executable built from unmodified sources remains on v1.
No production writer, capability, deployment or default changed.

## What the receiver actually gets

Consider the first 450 seconds on 1 January 1980 in the adapted Cedar
H2 case. OFE 2 has twice the area of OFE 3. Its bottom face sends
0.0040978394 m³. The receiver spreads that over 7,827.55 m². Within
the deepest 120 mm of OFE 3 the two incoming fluxes mix.

| Terminal bottom cell | mm over OFE 3 |
|---|---:|
| Opening liquid | 16.117595136 |
| Lateral arrival from OFE 2 | +0.000523515 |
| Percolation from above | +0.597361234 |
| Drainage across the restriction | −0.005432882 |
| Lateral exit at this depth | −0.000206341 |
| Closing liquid | 16.709840662 |
| Increase in storage | 0.592245526 |

The water arriving from above dominates this interval. We can account for
the net storage change without assigning specific molecules to the donor.
The series conductivity is (0.12 + 10) / (0.12 / 21.3038 + 10 / 0.042948718)
= 0.04346305 mm/h, using thicknesses in metres and K in mm/h. The lower
face reaches that limit for one eighth of an hour. The [GW0 isolated
cell](../gw01/controls.md#what-happens-in-the-last-ofe) instead starts at
field capacity, receives only bottom runon and exposes the uncapped
response. Both obey the same accounting. The GW0 analytical regression
passed again. GW5 also checked the first wet interval of each of 731 days
for donor volume, the drainage bound and storage closure.

On that first **day**, bottom debits of 12.109919, 16.330043 and
8.165021 m³ give **36.604983 m³** in the pass. Across all depths the
three lateral exits are 12.573141, 10.729718 and 4.241856 m³. Only
**4.241856 m³** reaches the channel laterally. Adding the first two
would count water already delivered to downstream soil.

## Evidence across full histories

[Case construction](stage.py) · [Input hashes](decks.sha256) · [Totals, errors and pass hashes](results.csv)

| Hill and test | Years | Real days | Recharge m³ | Lateral m³ | Surface m³ | Tile m³ | Sediment kg |
|---|---|---:|---:|---:|---:|---:|---:|
| Blackwood Rule 581, five OFEs, 298.2 m | 1980–2025 | 16,802 | 342,598.49 | 1,273,215.98 | 39,852.47 | 0 | 21,161.17 |
| Cedar Map 2, unequal areas | 1980–81 | 731 | 26,758.24 | 11,551.36 | 116,723.82 | 0 | 1,743.61 |
| Cedar Map 2 as H3, drained | 1980–81 | 731 | 26,319.27 | 8,537.47 | 9,226.45 | 115,179.84 | 177.79 |
| Blackwood 101, no rain or snow | 1980–81 | 731 | 90.40 | 2.94 | 0 | 0 | 0 |
| H101 as H102, uniform dry horizons | 1980–81 | 731 | 0 | 0 | 0 | 0 | 0 |

Only H581 uses the unmodified D7b history. The four controlled variants
test handoff, with identical physical inputs within each pair. H2 keeps the
total length, uses lengths of 66, 89 and 44.5 m and exercises both nonzero
initial groundwater and seepage on v1. H3 uses the original equal lengths
and adds tile drains. H101 starts at 0.01 input saturation. The inherited
SCON saturation floor across contrasting horizons allows initial drainage
even after removing precipitation. Repeating with the first horizon's
properties throughout gives 731 completely dry days on H102.

The [scratch observer](observe.patch) sums each deepest-cell debit times
its OFE area before daily aggregation. Its passes matched the uninstrumented
writer byte for byte. Across **89,858 OFE-days** the largest daily hill
difference from summing volumes before depths was 3.56 × 10⁻¹⁴ m³ or
less. The driver's ordered sum matched the stored binary64 exactly.
On H581 the cumulative hillslope balance drift was −2.58 × 10⁻⁹ m³.

The [independent comparison](verify.py) checks the [Forest reader](read.rs),
both wepppyo3 APIs and the non-null Arrow projection for each physical
date. All 19,726 days agreed. The 619 EVENT payloads retained identical
hourly arrays and all 89,136 ten-minute rows of water and five sediment
classes. Event kinds, surface, lateral and tile volumes and all 25 shared
state entries matched byte for byte. Twenty H581 dates had positive
recharge with NO EVENT. All 38 common-year placeholders repeated state
with zero recharge. The 16 real leap-year closing days advanced normally.

For a separate inverse check let R be today's decoded recharge, G the
stored volume, B baseflow and D deep seepage. Reconstruct in m³ from day
one, initializing G from the configured depth and the original hill area
and both previous withdrawals to zero.

```text
G[t] = G[t−1] + R[t] − B[t−1] − D[t−1]
B[t] = bfcoeff × G[t]
D[t] = dscoeff × G[t]
```

Keep full precision until converting each result to the historical REAL
and scaled integer. This reproduced state 300 and both withdrawals exactly
on every date. HBP 3.0 omits all three. It never runs the hill reservoir.
The new projection replaces H.pass.parquet and the legacy reporting receipt
is absent. The GW7 integration still owns generation receipts and preflight.

## Cost and compatibility

[Writer measurements](writers.csv) include model execution from startup
through final output. The H581 streams took 38.00 s and 33,284 KiB peak
RSS for 2.2, versus 37.79 s and 31,332 KiB for 3.0. The pass shrank from
6,483,376 to 6,262,737 bytes. The five-hill 3.0 batch used 43.54 s and
60,728 KiB with one worker and 41.10 s and 65,328 KiB with four. These
jobs ran concurrently. Use them for scale only. One long hill dominates
the batch. Both worker counts produced identical files including Parquet.
The standalone H2 job reproduced its batch pass and projection.
Streamed passes matched batch bytes. Legacy streams matched the archived
H581 and the GW0 executable on the four adapted inputs.

The separate [watershed recheck](benchmark.csv) used the GW0 D2 deck,
1,000 unmodified 2.2 passes (98,726,125 bytes), 400 reaches, three years,
eight workers on CPUs 16–23 and 512 MiB pass memory. The comparison is
against the frozen release at `e9065ccf`. After one warm-up pair the five
alternating candidate/control wall ratios were 1.0480, 1.0165, 1.0041,
1.0028 and 1.0493. **Median +1.65%, worst +4.93%**. This meets the
[+2% target and +5% ceiling](../../../requirements/groundwater.md#watershed-runtime-budget)
on the legacy path. The [initial series](initial.csv) had a −1.58%
median. Its final pair overlapped hill startup, so we repeated the entire
series alone. The variation argues against drawing a speed conclusion.

Both series reproduced all 16 GW0 files (2,259,989 bytes) and the complete
channel water and sediment stock diagnostics byte for byte. [Scoring
code](budget.py) checks every run against the same GW0 output, including
warm-ups. The aggregate SHA-256 over sorted output names, NUL and binary
file hashes was `0b8e3ce99401b4fc282c992744fe28f30bfe2c302e42895ab29d6ae7271406b0`.
The stderr SHA-256 was `9bbc3a0ccc155d071d59544134835c06ae68e88b9ec4b826eac283ff806afb06`.
The sample tables include binary hashes, CPU time and peak RSS. The
D2 recheck does not measure HBP 3.0 watershed cost. GW8 still needs full
paired measurements on both profiles and all decks.

## Reproduce

Use a local checkout with Rust 1.92, the project Python 3.12 environment,
the [GW0 baseline and prepared scale deck](../gw01/controls.md#replay),
the original D7b archive and the GW3 wepppyo3 package at `190f86a`.
The installed extension SHA-256 was
`1b29710a35a14aee9fd415b2d12c9199f9b6815ac0ad82b48832b04d4be7ae63`.
Reserve the host for the final timing series.

```sh
G=docs/work-packages/20261228_groundwater/gw5
B=/workdir/scratch/forest-d7b-83519a07
F=/workdir/scratch/forest-gw01.cguKnTJ9
N=/workdir/wepppyo3-gw3/release/linux/py312
T=$(mktemp -d /workdir/scratch/forest-gw5.XXXXXXXX)
bash "$G/replay.sh" "$B" "$F" "$N" "$T"
```

The [manual harness](replay.sh) applies the implementation to an archive
in scratch, runs the [paired histories](histories.sh), checks [invalid
controls and publication](contracts.py), then builds the observer separately.
It verifies input hashes, the exact results table and the paired runtime
budget. The reader checks require the Python extension and PyArrow.
Keep these full histories outside routine tests.

The isolated build passed formatting, 746 locked workspace tests with
six ignored and 59 Python tests. The old executable rejected v2. Unknown,
duplicate, missing and incompatible options, mixed batches, repeated IDs
and stale projections failed before publication. Inherited environment
settings left pass bytes unchanged. No new role was advertised.

**Next decision** — Review before [GW6](../package.md#gw6). Check the
zero-spring intake limit, bed acceptance and spill timing on the connected
deck before interpreting any change in channel sediment.
