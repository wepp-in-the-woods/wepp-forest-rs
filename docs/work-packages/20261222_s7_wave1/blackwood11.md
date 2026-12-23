# S7 · Blackwood deposition endpoint and watershed replay

**22 December 2026.** The 11-OFE limit applies to the rebuilt
`graceful-ratification` project. H352 has ten OFEs. The
[earlier build](blackwood.md) allowed 19 and used different inputs.

## Why H352 stopped

S7 `e1cf0f5c` completed 600 of 601 hillslopes, including all 11 that
stopped in the standard Rust job `fab9caba-d8df-4c5d-9200-5ddfa7b8c878`.
H352 stopped on 16 October 2016 (day 290) at minute 20 on OFE 10. The
five-minute interval began with 0.00123732931 m²/s of inflow per unit
width and 465.80750149 kg of incoming sediment.

On this fully wet segment discharge decreases downslope. Newton's method
accepted a normalized rate of −0.00006723359 under the Forest 0.001
stopping rule. At that point, normalized load 0.9308192377 still exceeded
capacity 0.9308062438. Routing treated the next interval as depositing
again and produced 0.9310635570 with no interrill supply. ENRICH correctly
rejected the extra 0.120 kg. Refining the spatial grid from 100 to 25,600
intervals reproduced the same deficit at every level.

The distributed solver now uses the existing bracketed search on fully
wet decreasing-flow segments. It finds the first change from negative to
nonnegative deposition rate, checking the interior maximum of the weighted
rate when both ends are depositing. On H352 the exit moved from
0.37969779900667816 to 0.3801832871874478 of the 58.67 m OFE, about
2.85 cm downslope. The standard solver and dry-end search are unchanged.
The fix preserves WEPP's erosion relationships, class supply checks and
mass tolerances.

### Independent checks

With linear capacity and zero interrill supply, let `q = qostar`,
`r = phi × ktrato × btc / (1 + phi)` and `D0` be the inlet rate. Solving
the deposition equation gives
`x = q × ((r / (r − D0))^(−1 / (1 + phi)) − 1)`, or
0.38018328718744804. The [regression](../../../third_party/openwepp/erosion/erosion_continuity.rs)
checks this result and the signs at adjacent floating-point coordinates.
It failed on the parent. A second test covers two internal crossings.

With these inputs, native Forest `b03b7b64` routines DEPC, DEPEND,
DEPEQS and UNDFLO in single precision gave the following values.
This checks the numerical handoff only. It does not establish that a
native full-deck simulation reaches the same state.

| Coordinate source | x | Rate | Capacity | Load |
|---|---:|---:|---:|---:|
| Native DEPEND | 0.379698783 | −6.6964e−5 | 0.930806279 | 0.930819213 |
| S7 exit evaluated by native DEPEQS | 0.380183280 | 2.0489e−7 | 0.930819273 | 0.930819213 |

## Full replay

The replay used the 3,008 captured project files. Only the staged hill
controls gained `distributed_hydrology = true`. The climate file hashes
matched the project climate directory, including multiplicities, with the
watershed file checked separately. All histories began on 1 January 1980.
The archived [H352 input](../../../diagnostics/hillslopes/cloud/gr/graceful-ratification/mofe11/wepp/runs)
reproduced the staged files byte for byte.

All **601 hillslopes** and **2,335 OFEs** completed 1980–2025 with the
patched release executable. Checks covered HBP 2.2 headers and footers,
10,098,002 hill-days and 39,232,670 OFE-days. WAT covered each OFE and
date exactly once. Runoff matched ELEMENT with zero for absent records.
Runoff, peaks, sediment leaving each OFE and all five pass concentrations
were finite and nonnegative.

Across the 600 paired histories, runoff volume and peak flow were
identical on every day. Total sediment export increased by 0.454 g
over 46 years. The largest single change was 0.330 g on H190 on
1986/049. All 601 patched hills together supplied 329,608,329 m³ of
surface runoff and 25,338.83 t of sediment.

The largest daily difference between net detachment and export was
44.11 kg on H386, 2021/297. The same mass left on day 298, consistent
with [sediment in transit at midnight](package.md). After 46 years,
the largest absolute imbalance on any hill was 1.04e−10 kg.

The [daily comparisons](blackwood11.csv) use full-precision Rust Parquet
values matched by hill, year and Julian day, plus OFE for WAT and ELEMENT records.
Gross deposition is a magnitude. Export is runoff volume times the sum of
the five class concentrations. Period values sum daily masses and volumes
or take the maximum peak. OFE values are compared individually.
The CSV preserves the largest daily differences
and both values on the affected date.

* `parent_600` compares the 600 completed parent histories with their
  patched equivalents.
* `diagnostic_352` compares H352 with a scratch build that bracketed the
  endpoint only on a supply failure. It triggered once. The patched run
  completed 16,802 days and exported 333,645.4613 kg. There is no complete
  parent history for H352.
* `prior_11` covers the eight qualification histories and the original
  Blackwood H169, H202 and H513. All 76,340 daily runoff volumes and peaks
  matched exactly. The largest export change was 2.52e−8 kg on H202,
  1996/138. Both chemistry budgets were byte-identical.
* `native_352` uses hourly Fortran 260430 (archived binary `dac3c950`)
  with the same H352 model inputs. It completed all 46 years, with
  1,728,203 m³ and 101.36 t in its pass versus 1,668,718 m³ and
  333.65 t for S7. These models differ in hydrology, peak definitions
  and [pass accounting](comparison/README.md#reading-the-series).
  This comparison cannot isolate the endpoint fix or establish field
  accuracy. Native PASS uses five significant digits, WAT seven and
  ELEMENT three decimal places. The fixed-width native peak field
  overflowed on OFE 4 on 4 October 2008. Only that peak pair is excluded.

All 25 flux tests passed. The locked Rust workspace suite passed 660 tests
with five ignored. All 59 Python tests and the archive verification of
1,678 input sets passed.

## Width sensitivity

The project lacked a watershed control after the failed job. WEPPpy
`ef5fa09b` prepared the 315 reaches in an isolated copy. All 601 hills
and 314 upstream reaches connect once to WEPP outlet 916 (TOPAZ 24).
Both routes use identical passes, R3 sediment, the 600 s MC4 setting,
19 Pa critical shear and 1e−6 channel erodibility. Each watershed ran
with 16 threads and a 4,096 MiB pass cache.

The captured network used the area of the two flanking hillslopes as
`areaup` for all 315 reaches. Rerunning HillslopesTopaz `7713639` on the
same terrain and regenerating Peridot Bieger widths changed 239 width
fields. Upstream area matched flow accumulation at each reach head.
Labels, connections and slope profiles were unchanged. The outlet reach
used 0.225 km² originally and 28.7802 km² after correction. These are
width inputs at the head of the reach. The widths are regional estimates.

| S7 outlet, 1980–2025 | Project widths | Corrected widths |
|---|---:|---:|
| Outlet reach width (m) | 0.6 | 5.3 |
| Total volume (m³) | 1,046,013,058 | 1,046,182,727 |
| Mean discharge (m³/s) | 0.72055 | 0.72066 |
| Peak on 31 December 2005 (m³/s) | 136.796 | 136.957 |
| Sediment export (t) | 9,684.92 | 4,068.65 |
| Largest daily export on 1 January 1997 (t) | 503.59 | 140.57 |
| Maximum absolute daily sediment residual (kg) | 1.5005e−9 | 1.0795e−9 |
| Maximum absolute daily water residual (m³) | 1.463 | 0.599 |

Both routes completed 16,802 days. Daily arrivals were identical between
routes and agreed with independently summed passes within 2.33e−9 kg.
Outlet sediment matched the daily budget exactly. The width correction
reduced total sediment export by **58.0%**, while water volume increased
by **0.016%**. The largest daily volume gap was 9,754.5 m³ on
1 January 1997 (2,512,320.75 versus 2,522,075.25). The largest peak
gap was 0.2945 m³/s on 19 January 2000 (4.3411 versus 4.6356).
Changing the geometry matters for the [S8 comparison](../20261222_s8_blackwood/package.md).
No calibration or scoring against the gauge was performed.

## Manual reproduction

From the repository root, stage the original H352 control in scratch.
Use the same staged files with `e1cf0f5c` to reproduce the failure.

```bash
set -eu
cargo test --locked --lib flux_tests
cargo build --release --locked
w=$(mktemp -d)
casefile=cloud/gr/graceful-ratification/mofe11/wepp/runs/p352.run.toml
deck=$(.venv/bin/python -B tools/stage_hillslope.py "$casefile" "$w/hill")
sed -i '1i distributed_hydrology = true' "$deck"
target/release/wepp-forest-rs hillslopes "$w/result" "$deck" --threads 1
```

The full project replay is manual. On forest the capture and preliminary
diagnostics are in `/home/workdir/blackwood-s7-11-wJBQjzfU`. Use its
**rerun** directory for the patched executable, input manifests, replay
scripts, hill outputs, watershed runs and daily `outlet.csv`. The parent
directory used a one-off diagnostic pass for H352. The patched replay
regenerated every pass from scratch.

| Artifact | SHA-256 |
|---|---|
| Source manifest | `8ad3ff04bfd070824bdae924237cd59468f2ef1548c9b13ac6d77ac015e81e45` |
| Prepared input manifest | `de6db70c981ce29ead7846c6d99038fa26459e5239035d6d0c900cc6836cf04f` |
| Release executable, parent plus erosion_continuity.rs blob `ae360574` | `94cc33589d9c54d5eb9459aa5033b8f6d30b9d03a962ba020f66f61bc947e488` |
