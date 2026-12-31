# Reproduce the Blackwood valley pilot

[Findings](README.md) · [Design](plan.md) · [Report](valley.html)

Use the project Python environment from the repository root. The [GW7a fit replay](../../20261228_sediment/fit/replay.md) defines Z (original 601 recharge passes), W (GW7a source tree and control binary) and V (D100T30 and D60T60 water decks and histories). Reuse the same 1980–92 Rule histories, 315 channels, Daymet ×1.20, hourly Harder–Pomeroy and pack, distributed D6, frost, anisotropy 25, Kcb 0.95, mapped survey K with 0.10 mm/h fallback, and original R3. The archived sediment contrasts come from the [GW7a results](../../20261228_sediment/fit/results/sediment.csv). Native wepp_260430 is the earlier reference at dac3c950.

## Replay in scratch

The analysis binary uses a800d3e4 with the GW5–7a patches and [this isolated change](valley.patch). The private channel schema adds gradient, mobility and interval count. The private reach ledger adds incoming and outgoing subsurface water, network spill and mouth release. It uses valley.parquet and a separate schema identity. The staged reader rejects restart input. Use fresh histories. No producer or public schema change.

```sh
Q=docs/work-packages/20261228_groundwater/valley
Z=/workdir/scratch/blackwood-outlet.0LSraUCd
W=/workdir/scratch/forest-gw7a.o4mpt5ef
V=/workdir/scratch/blackwood-gw7a-fit.YNPAhY7O
P=$(mktemp -d /workdir/scratch/blackwood-valley.XXXXXXXX)
Y=.venv/bin/python
sha256sum -c docs/work-packages/20261228_groundwater/gw01/observations.sha256
bash "$Q/stage.sh" "$W" "$P"
ln -s "$Z/output" "$P/output"
rustc --edition 2024 -O "$Q/bench.rs" -o "$P/bench"
mkdir "$P/reduced"
"$P/bench" > "$P/reduced/subdivision.csv"
"$Y" -B "$Q/pilot.py" "$P" "$V" "$W" pilot
"$Y" -B "$Q/pilot.py" "$P" "$V" "$W" foot
"$Y" -B "$Q/evaluate.py" "$P" "$V" "$Z" "$P/reduced"
"$Y" -B "$Q/delay.py" "$P/reduced"
"$Y" -B "$Q/report.py"
```

The original P was `/workdir/scratch/blackwood-valley.cLuqb5Z5`. To recheck those runs, skip staging and routing. Write to an empty reduction directory and compare it to results with `diff -qr`. The report reads the committed tables and shared theme. Wall time, CPU, RSS and artifact hashes can vary on new runs. Reference executable SHA-256 was `f882b779d88ec32b09056aaa257b3fd626e9df4dfbd8a4c24e121cfe7967f010`. The experimental run used `e5d53a6fe9dc18e4e90d5827cf97d4acef6cd93415f060ab520fbe5812228465`. A separate clean build reproduced the source tree exactly and had a different binary digest. The histories use the first executable.

## Exchange timing and limits

The [Rust kernel](valley.rs) processes only opening stocks, surveying parents before children in each interval. Within a store, for total loss rate k, interval h, incoming volume A and opening stock S, the unconstrained change is (A/(kh) − S) × (1 − exp(−kh)). When the trajectory reaches capacity, solve for the exact filling time and spill the incoming excess over k times capacity for the remaining duration. Partition ordinary removal in proportion to rates. A transfer can cross multiple reaches per interval. A uniform incoming rate approximates the shape of upstream departure within each substep.

GW7a receives daily volumes. This experiment spreads network daylighting, terminal transmission, local spring and yesterday’s hill spill uniformly over the 144 surface intervals. It reserves net storage gains before admitting hourly channel drainage and frees net losses uniformly through the day. Channel drainage accepted today stays until the next sweep. At close, hillslope recharge enters remaining storage and queues excess for tomorrow. The daily exchange can move the timing of opening-stock releases within a day. It cannot send today’s hillside recharge back into an earlier hour. A finer internal sweep does not resolve that daily coupling error.

The separate [linear calculation](delay.py) omits capacity limits and channel feedback. For each starting reach, propagate the downstream probability of transmission at the terminal boundary and the expected time and location of emergence. Weight by cumulative hillslope input. Terrain distances use the supplied longitudinal lengths. Drops are integrated gradient proxies. This analysis does not estimate hydraulic head, travel through the overlying soil or subsequent surface travel to the gauge.

## Checks and cost

The [synthetic test](bench.rs) checks a steady store, filling at ln(2) days, two combining tributaries, nonzero deep loss and a 1 km uniform pulse. Initial testing exposed a roundoff error when input exactly balanced full-capacity loss. Check the sign of excess before computing the fill time. Stop the preliminary batch and replay all histories from empty stocks after correction. Only the corrected runs enter the report.

For n equal, well-mixed segments, per-reach transmission rate k = n/10 per day and local spring rate 1/30 per day, the terminal fraction is (k/(k+1/30))ⁿ. All 14 [pulse checks](results/subdivision.csv) recover that fraction. One versus ten segments change the fraction from 75.0% to 72.0%, the mean arrival from 7.51 to 9.68 days and the standard deviation from 7.49 to 3.07 days. Moment estimates use daily midpoints. Dispersion still depends on segmentation. At 1,000 m/day in Blackwood, changing 24 to 96 intervals changes paired daily discharge by at most 0.000026 m³/s and load by 0.000018 t. Changing the gradient calculation at 24 intervals shifts daily discharge by up to 0.176 m³/s.

The [reducer](evaluate.py) checks every hill input, all 1,495,935 reach-days and 683,856 gauge intervals per history, reach and basin water ledgers, class loads, bed, suspension and total sediment. It verifies channel transfers against the topology and source volumes against the passes. Zero mobility at one interval matches archived daily water and sediment exactly. Maximum absolute reach residual is below 8 × 10⁻¹¹ m³, basin residual below 0.207 m³/day and absolute cumulative basin error below 2.81 m³. Maximum daily network sediment residual is below 1.43 × 10⁻⁸ kg. Reprocessing the eleven histories reproduced all twelve tables byte for byte. See [sediment checks](results/checks.csv) and [water and runtime checks](results/budget.csv).

Eight concurrent six-thread histories used the same release host and output selections. Reference wall time, CPU time and peak resident memory were 166.84 s, 838.01 s and 350.46 MiB. At mobility 100 they were 164.69 s, 812.83 s and 371.27 MiB. At mobility 1,000 they were 159.00 s, 778.20 s and 375.88 MiB. Changed flows alter channel work. The three footprint runs were a separate batch. These single measurements cannot establish a speedup or GW8 qualification.
