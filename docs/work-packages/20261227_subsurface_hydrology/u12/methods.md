# Replaying winter supply and the surface clock

27 December 2026 UTC · [Review](README.md) · [Interactive comparison](../d6/lateral-flow.html#winter-clock) · [Campaign](../package.md#current-handoff)

## Reference chain

The checkout was `e90379ba` on `feature/distributed-hillslope-hydrology`. The most recent production source change was the writer repair at `59eea6c3`. No production executable was rebuilt or substituted. These experiments use [paired D6](../d6_group/methods.md) at `ef7d1509`, derived from [distributed D6](../d6_coupled/README.md) recorded at `a9b1dcc5`, the `22a06dae` thaw work and the `0a429a26` face calculation. The archived builds predate the writer repair.

[pin.py](pin.py) verifies the D6 panel manifest for 75 source hills and [69 sets of WAT, pass and HBP hashes](controls.csv). The [input manifest](inputs.sha256) identifies the distributed, paired, trace, proportional and whole-hill builds separately. It also records all files in both deck directories for seven profiles. Paired run files must agree after checking the distributed selection. All other inputs must be byte-identical. The hashes use logical paths relative to the archives named in the script.

The [original standard controls](historical.csv) use the original OFEs, with the inherited 95% rule in one arm and competing drainage in the other. Their [model identities](historical.sha256) are separate. The single-column paired runs reproduce the latter's three output hashes. The new comparisons against prior standard use the D6 **iterative** standard control on the same physical grid. None of these controls represents an unmodified production run.

## Common conditions

- Run Cedar 381 and 681, Blackwood 101, 161 and 561, and the 80 × 160 m plane in each climate. Use complete histories beginning January 1, 1980. Cedar ends December 31, 2003 and Blackwood ends December 31, 2025. Use 1982–2002 and 1982–2025 respectively for mean annual fluxes and period maxima. Keep all dates for closure, first differences, cycles and extreme changes.
- Preserve S12 Blackwood precipitation ×1.20 and Kcb 0.95. Cedar retains Kcb 0.80. Keep smoothed temperatures, hourly Harder–Pomeroy with zero offset, single-layer snow with albedo 0.50, active frost and the accepted upper-heat surface thaw treatment. Retain partial depths and source hydraulics.
- Use integrated discharge, the unreflected divide, 1 m target soil spacing, 0.5 m target distributed strips, eight 450 s soil steps per hour and the original face eligibility and fallback rules. No changes to calibration, precipitation, daily frost preparation, return iteration cap, infiltration law, drainage or root uptake.
- Hours are one-based. Hour 1 covers [00:00, 01:00). Direct and return arrivals exactly at the right edge belong to the next receiving interval. HBP reports surface volumes at the toe. Divide by hill area and multiply by 1,000 for mm per hourly bin. Groundwater discharge, lateral delivery and surface export are separate. Basal leakage is an internal transfer to groundwater.

## Ownership and ledger

| Owner | Quantity and units | Time and accounting |
| --- | --- | --- |
| Climate and snow | Local precipitation, pack ice, pending precipitation and release in m. Liquid release rates in m/s. | Prepare the day once. Rain passing through a pack enters the surface through release once. Keep gross bins unchanged when an arrival changes. |
| Canopy and residue | Opening carry, plant interception, residue interception and net supply in m | Net equals gross plus carry less the two stores. For winter, remove the effective loss from the earliest wet minutes. Give the last wet minute the remainder. Spread dry carry evenly across 24 soil posts. Bare rain retains its storm clock. |
| Energy | Local rainfall kinetic energy in J/m² | The inherited sealing accumulator reads the bare rain shape once before routing. Melt adds no rainfall energy. No incoming runoff is a second local rainfall source. Retain source identity for later consumers. |
| Frost and soil | Ice, liquid and pore space in m. Conductivity in m/s, suction in m. | At the D6 exchange the next reply uses the first two layers' positive room after subtracting liquid and ice. The wave consumes the published room between replies. Hour 24 has no further same-day advance. |
| Surface | Retained and mobile depth in m, wetting history, accepted infiltration in m over cell area and direct departures in m³ with endpoint in s | Sum opening storage, local supply and accepted arrivals. Subtract entry, direct departures and closing storage. Debit a physical arrival only when accepted. The front depth is history, never additional water. |
| Transfer queue | Separate direct and return volumes in m³ | Opening transit plus dispatched volume equals accepted volume plus closing transit. Midnight delivery stays in transit until the next day. The standard control also uses m² per unit width for direct water and m³ for return. |
| Soil | Layer liquid and ice in m, incoming lateral volume in m³, outgoing lateral depth, basal leakage, evaporation, root withdrawal and exfiltration in m | Convert using receiving area. Each debit funds one credit, with depth overlap and deep excess credited to the bottom receiving layer. Root extraction follows the hourly ledger on the standard path. Include it in the whole-day balance. |
| Reporting | Physical area in m², volumes in m³, HBP and WAT comparisons in mm | Integrate fluxes over reporting overlaps. The driver may only publish an accepted pass. Historical negative FIN retains its separate funded return and storage debit conventions. This experiment does not resolve that legacy behavior. |

For the accepted standard event, the hourly soil residual in m is opening liquid + soil input + incoming lateral volume / area − outgoing lateral depth − basal depth − evaporation − exfiltration − closing liquid. Ice is fixed during this route pass. The January 2 standard cases have no direct storm runoff. The measured intake excludes upstream soil return and the posted entry includes it. The canopy, snow, root and groundwater balances belong to the daily history. The three independent volume checks for each wave probe cover closure, the transfer queue and equality of dispatched departures to the outlet history.

## Tests

1. [control.py](control.py) reruns both historical masks from 1980 using the pinned trace binary. It compares all 11 files per run plus the complete iteration, return, pair and balance logs. [capture.py](capture.py) uses a scratch clone to retain every trial and both opening and prepared states. Cells 16–18 share the same states across all five fixed-history cases. A sixth case starts the new rule in 1980. [ledger.py](ledger.py) checks pre-event daily equality for the fixed day, exact predictions at all interior faces, adjacent lateral debits and credits, all 26 cells' 24-bin totals, and the toe against the independent HBP reader. The toe has no downstream prediction to consume.
2. [experiment.py](experiment.py) constructs [the prescribed winter history](supply.rs) before standard chooses the upstream length. Use that schedule with the existing connected allocation even for an isolated, non-irrigated winter cell. Leave the daily standard hydraulics and return iteration intact. In distributed mode, assert bit equality of the independently allocated 24 bins to the actual wave's local supply on every melt day. Never replace the distributed input.
3. [probe.py](probe.py) injects the [matrix](matrix.rs) into a private model. Start from the actual Blackwood states and record all published room replies. In the standard allocation test hold the isolated rows and daily local FIN fixed, prescribe full absorption of any direct pulse and keep returns separate. Use cell length for the legacy connection decision and receiver area for return conversion. This isolates the allocation rule. The coupled replay supplies the actual hydraulics.
4. In distributed mode call the existing synchronized wave with the same local forcing, opening wave and prescribed hourly replies. Isolate the artificial arrival by emptying the other incoming queues. Use full step recording, including a passive strip-entry field. Check each step that had already ended by the pulse time against the no-pulse run, including start, end, duration, source rate, strip entry, spill, mobile water and departure. Check every earlier hourly entry and direct total. An extra endpoint inside an open step is allowed. Independently compare with an empty queue item at the same timestamp to isolate temporal subdivision. The real D6 producer omits zero-volume departures. A deliberately inserted empty item checks what the consumer does if this guarantee is violated.
5. The three cells each see eight conditions, seven times, three arrival types and seven pulse levels. Test 3,599, 3,600, 3,601, 82,800, 86,399, 86,400 and 86,401 s. Use direct, return or both simultaneously. Each active type receives zero, the observed cell 17 hour 8 depth of 2.3246817 mm, that depth divided by 16 and 65,536, that depth multiplied by binary32 epsilon, the smallest positive normal binary32 depth and the smallest positive subnormal depth in m. Preserve the converted values. Only the standard allocation sweep uses the two whole bins 7 and 24. The distributed matrix includes the following day at midnight and one second after. Check the exact volume received once on that day.
6. The event uses real prepared release. The other profiles are boundary tests. Melt has 4 and 3 mm gross in hours 1 and 24, with a 1 mm leading debit. Rain through snow adds 5 mm to the first release. Bare rain gives 12 mm in one hour. Dry carry gives 1 mm without precipitation. The retained case starts with 0.5 mm and 1 mm depression capacity. Saturation sets room to zero and the impermeable frozen limit also sets conductivity to zero. These are limiting hydraulic conditions with prescribed replies. They do not validate snow energetics, thermal ordering or melt partitioning.
7. [horizon.py](horizon.py) repeats the same probes in a second private copy of the two numerical routines. Only the shadow calls use this calculation. Let W be local water in the fixed forcing window of duration T. Let H be time left to the window end and t elapsed since the current segment began. The depth added to the speed bound is W × (H − t) / T. The local depth added in a step of length Δt is W × Δt / T. The step still ends no later than an actual arrival. When no arrival interrupts the window these expressions reduce to D6. The test preserves earlier steps and isolates the remaining open-step split. It does not extract the solver or advance a coupled candidate history with the new bound.
8. [first_hour.py](first_hour.py) traces both standard allocations from initialization through January 12, 1980, covering every first difference. It exits after the last diagnostic balance and verifies the entire accepted pair, cycle and balance prefix against the completed histories. [seasonal_u2.py](seasonal_u2.py) uses the existing D6 physical and HBP checks. It requires identical distributed files and records the first and largest daily and hourly changes, signed totals for fluxes, and each cycle and restart.
9. [overlap.py](overlap.py) checks exact rational area shares on the 18 archived field layouts, then sums each day's ET and soil stock using those shares. It tests real management file identities from Blackwood 101 and 161 at one-third of a synthetic strip, and the two soil identities at one-half, reversing each separately. These are identity and overlap tests only. They do not parse or execute a new mixed management deck. Replay the [archived contact check](../d6_group/interface.py) in both directions using a new output directory. Require its CSV to match exactly.

Arithmetic checks use the archived daily bounds and operation-scaled roundoff. Compare winter net sums against a budget of one binary64 epsilon per minute debit, per addition in a 60-minute bin and per hourly addition. The wave balance uses the source scale times binary64 epsilon times the step count plus minute and hour counts. Standard restores the logged binary32 values before double-precision summation. Daily and HBP checks retain [the D6 bounds](../d6_group/reduce.py), including independent rounding of reported water volumes. The cycle criterion remains exact equality. A tiny mismatch never counts as convergence.

## Offline reproduction

Use the project environment and Rust dependency cache. These are manual diagnostics. Restore the [D6 archives and HBP reader](../d6_group/methods.md#inputs) under their original paths. Keep archive directories read-only. The completed scratch directory is `/workdir/scratch/forest-u12.ZLZcQILY`. From the repository root, use a fresh output directory for a full replay.

```sh
set -eu
p=docs/work-packages/20261227_subsurface_hydrology
n="$p/u12"
py="$PWD/.venv/bin/python"
o=$(mktemp -d /workdir/scratch/forest-u12.XXXXXXXX)
"$py" -B "$n/pin.py" "$o"
"$py" -B "$n/control.py" "$o"
"$py" -B "$n/capture.py" "$o"
"$py" -B "$n/probe.py" "$o/trials"
"$py" -B "$n/horizon.py" "$o/trials"
"$py" -B "$n/overlap.py" "$o"
"$py" -B "$n/experiment.py" "$o"
"$py" -B "$n/first_hour.py" "$o"
"$py" -B "$n/ledger.py" "$o"
"$py" -B "$n/check_pulses.py" "$o"
"$py" -B "$n/seasonal_u2.py" "$o"
```

To recompute results from completed histories set `o` to the completed directory and run the last three commands. These replace scratch reductions only. Compare the scientific columns against the committed tables. CPU, wall time, peak memory and rebuilt binary hashes can vary by machine or build path. The exact replay comparison uses the same archived builds and reporting precision. The underlying logs keep the full arrays and trial details. The matrix writes all rows to `$o/all_pulses.csv`. Build the standalone report from the published tables with `.venv/bin/python -B docs/work-packages/20261227_subsurface_hydrology/d6/report.py`.
