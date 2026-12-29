# GW7a · One-way deep recharge

28 December 2026 · [Campaign](../package.md) · [Water balance](../../../requirements/groundwater.md) · [Historical GW7](../gw7/README.md)

**Deep seepage goes to a deep aquifer and stays there.** This operator decision supersedes GW7's regional release below the final reach. The new watershed executable is staged for review. The public writer, installed WEPPpy integration and released behavior are unchanged.

## Water boundary

For each reach with opening shallow storage S in m³, turnover T in days and local fraction f, withdraw V = S × (1 − exp(−1/T)) daily. Shallow baseflow is fV. The rest, D = (1 − f)V, enters the deep aquifer. The shallow store still accepts channel soil drainage and hillslope bottom drainage. Capacity excess stays queued until the following day. Both baseflow and queued spill enter the local reach before channel intake. Spill is separate from ordinary drainage.

Deep storage tracks cumulative recharge since the simulation began. It starts at zero and increases by the sum of D each day. It has no outlet, recession, capacity limit or feedback. The active stream budget loses D. The full basin budget counts the increase in deep storage exactly once. Preserve this quantity across restarts. This accounting does not estimate the pre-existing aquifer volume.

The gauge receives exactly the routed terminal hydrograph. Gauge peak equals routed peak. Concentration uses exported kg × 1,000 divided by routed m³. Mark zero-volume intervals unavailable and flag any mass without water. Earlier GW7 runs included a groundwater contribution to the denominator. Their gauge scores and dilution estimates are historical.

## Consequences for Blackwood

Use the original [Rule histories](../../20261228_sediment/storage/README.md) and [eleven matched low weeks](../../20261228_sediment/recession/README.md). Reuse all 601 HBP 3.0 passes from 1980–92. Compare the 3,925 common dates between January 1, 1982 and September 29, 1992. No new fit. Mean observed discharge was 1.0108 m³/s. The observed low-week mean was **0.0709 m³/s**.

| Direct area, 50 mm capacity | GW7 low weeks, m³/s | GW7a low weeks, m³/s | GW7a volume bias | Deep recharge, mm/year |
|---|---:|---:|---:|---:|
| 30 days, 0% baseflow | 0.1424 | 0.0011 | −20.0% | 251.2 |
| 10 days, 50% baseflow | 0.1124 | 0.0120 | −17.2% | 216.1 |
| 10 days, 100% baseflow | 0.0261 | 0.0261 | +0.8% | 0 |

Each percentage is the spring share of ordinary shallow withdrawal. At 0%, only overflow can emerge from the shallow store. The first two cases differ in both turnover and return fraction. The last two isolate f. Reported deep recharge is summed seepage over the common dates, normalized by the mapped hill area and annualized with 365.25 days/year. It need not equal the change in discharge over a finite window because the historical reservoir also changed storage.

These three histories were rerun in full. The [21-case screen](results/screen.csv) also uses archived routed volumes for the remaining 18 histories. This is exact at fixed inputs because GW7 added the regional release after all channel processes. All 21 now underpredict the mean on matched low weeks. The highest is 0.0261 m³/s. Most trials set f to zero. The earlier inference that the cases bracketed the observations depended on the removed groundwater return. Check longer shallow turnover with substantial local return, spill timing and channel infiltration before any new calibration. No evidence here identifies a site-specific loss fraction.

## Interface changes

[Identifiers](ids.json) · [Parquet schemas](interfaces.json) · [Rust change against the staged GW7 tree](deep.patch)

- Preserve HBP 3.0, the v2 hill deck, hill receipt and hill projection. The wire fields and producer identity are unchanged. Reuse only verified hill generations.
- Require watershed v3 with channel groundwater v2 for this path. Both IDs change to prevent accidental mixing with returning-aquifer controls. Keep the same reach fields and reject the retired `inputs.aquifer` table, including both regional parameters. Historical watershed v1 remains separate. The migration helper only converts known study decks.
- Preserve the v1 reach ledger. Require v2 daily gauge and interval schemas. Remove regional gain from both. Remove the daily gauge residual and replace the old reservoir fields with opening and closing deep stock and its residual. Gauge and routed values must agree exactly.
- The watershed cache and restart are v2. Keep the hill-generation key at its original version. Restart value 5 (zero-based) now holds cumulative deep storage as binary64 bits. Reject returning-aquifer checkpoints. Replaying a watershed from day one is necessary when moving from GW7.
- WEPPpy still needs matching preflight, generation keys, reports, migration and rollback tests before GW8. Do not publish this executable against the old consumer. The historical GW4 reservoir helper remains for prior verification and has no caller in the new watershed path.

## Verification

[Results](results/checks.csv) · [Controls](controls.py) · [Independent reduction](verify.py)

The staged Cargo workspace passed 748 tests with six ignored. The fork and pulse replays matched across one and four workers with annual restart, including pending spill and nonzero deep stock. The old watershed, old channel, retired aquifer table, obsolete schema without aquifer and old checkpoint all failed without publishing results.

The three Blackwood replays matched GW7 channel water, reach groundwater, daily channel sediment and sediment budgets byte for byte. Every daily and interval routed volume and particle-class mass matched. No mass appeared without water. Maximum daily deep balance error was below 7.46 × 10⁻⁹ m³. Overall daily basin residuals stayed below 0.138 m³ and cumulative absolute net residuals below 1.37 m³ per history. The completed concurrent runs took 107–113 seconds each with seven workers, 1,900 CPU seconds combined and peak resident memory under 382 MiB per process. This is outside the GW8 paired performance gate.

## Reproduction

Use the [GW6 synthetic histories](../gw6/README.md) and [GW7 storage runs](../../20261228_sediment/storage/README.md#replay-and-verification) or their regenerated equivalents. The build uses Forest-RS a800d3e4 plus GW5–7 and this isolated patch. Use the project Python environment and GNU time from the repository root.

```sh
D=docs/work-packages/20261228_groundwater/gw7a
F=/workdir/scratch/forest-gw6.j4083HpG
Z=/workdir/scratch/blackwood-outlet.0LSraUCd
R=/workdir/scratch/blackwood-storage.xFn4SiJH
W=$(mktemp -d /workdir/scratch/forest-gw7a.XXXXXXXX)
bash "$D/stage.sh" "$W"
.venv/bin/python -B "$D/controls.py" "$F" "$W"
.venv/bin/python -B "$D/replay.py" "$Z" "$R" "$W"
.venv/bin/python -B "$D/verify.py" "$F" "$Z" "$R" "$W" "$W/results"
diff -qr "$D/results" "$W/results"
```

For reduction alone set W to `/workdir/scratch/forest-gw7a.o4mpt5ef` and run the last two commands. Both tables reproduced exactly.
