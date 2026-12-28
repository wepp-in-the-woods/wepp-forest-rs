# Replaying a distributed surface hour

28 December 2026 UTC · [Results and decision](README.md) · [Campaign](../package.md#current-handoff) · [Exchange contract](../coupling.md#interval-contract)

## Control and scope

Branch `feature/distributed-hillslope-hydrology`, checkout `d50a033c`. The last shipped-source change was `59eea6c3`. Both diagnostic builds use the archived [paired D6 source](../d6_group/methods.md) at `ef7d1509`, which predates that writer change. Its `hourly.rs` contains the checkout's entire implementation followed by the synchronized routine. Its `wave.rs` differs from the checkout only in the spacing constant, 0.5 versus 2 m. Replay uses the recorded strip count. U3 compares calculations on identical geometry. The production executable and CLI are unchanged.

[U1 identities](../u12/inputs.sha256) and the [prior verification](../u12/methods.md#reference-chain) distinguish the historical standard, iterative standard, distributed and instrumented controls. [record.py](record.py) runs [pin.py](../u12/pin.py) before compilation. It checks 69 output triplets, the historical controls and 142 input manifest entries. Keep the [paired standard histories](../u12/runs.csv) as timing diagnostics. The surface under extraction runs only on distributed hydrology.

Use the [same controls](../u12/methods.md#common-conditions) throughout. Preserve Cedar Kcb 0.80, Blackwood Kcb 0.95 and S12 precipitation ×1.20, smoothed temperatures, hourly Harder–Pomeroy at zero offset, single-layer snow, albedo 0.50, frost and upper-boundary thaw. Keep partial depths, 1 m target soil columns, eight drainage steps per hour and integrated variable-grade transport with its original local fallback. The plane runs cover 80 × 160 m. Field profiles retain their own slopes and areas.

## Capture and comparisons

1. Run the original synchronized calculation from January 1, 1980 through December 2003 at Cedar and December 2025 at Blackwood. Check the complete file lists and all 11 output hashes per profile against D6. The passive recorder observes the initialized wave, plane, room, forcing, net local input, area, carry, ordered arrival batches and 24 replies. Snapshots include each closing wave, remaining room per strip, posted intake, cumulative accepted volume, advance count and sent count. [tape.rs](tape.rs) defines the private interchange and date list.
2. Save January 1, 1980, October 25–28, 1994, December 31, 1996 through January 3, 1997, March 1–3, 1997, February 23–25 and November 24–26, 1999 and January 24–26, 2002. Recreate each selected cell-day independently from its recorded morning. Include dry dates. Check the receivers against every interior direct departure and compare carry by component on adjacent dates.
3. In a second build, drive the intact whole-day `Timed::coupled` routine with the ordered packets and recorded room replies. Compare it with [resume.rs](resume.rs) receiving one batch per hour. [bench.py](bench.py) observes the original callbacks before consumer filtering, including per-strip entry. [check.rs](check.rs) compares binary encodings of step times, durations, rates, strip depths and flows, mixing, sparse consumer history, minutes, event rows, accepted volumes and closing states. Check the sparse policy against the actual synchronized snapshots. Separately compare full recording with its own full-recording control. The two calculations share the underlying wave and ponding equations. This tests extraction and posting order.
4. For each sparse hour, compute and discard a complete trial. Require the serialized owner state to be unchanged, then retry and compare with the clean control. In the synthetic cases also discard a trial with an extra packet and zero room. A private trial owns the candidate state and output. Only commit replaces the owner and returns the interval's fluxes. The scheduler must retain its input batch until then. U3 exercises whole-hour rejection. It does not restart halfway through an individual hydraulic advance.
5. After the reference comparisons, [compare.rs](compare.rs) tests the fixed forcing window using the same day's initial state and every recorded reply and arrival. The alternate surface evolves through the day. Its outflows never reach another cell. [window.py](window.py) generates a separate method with the two [U2 substitutions](../u12/horizon.py). [matrix.rs](matrix.rs) adapts the original [pulse matrix](../u12/matrix.rs) to committed hours. Compare the exact 3,555 FIXED, SOURCE and WAVE lines per method against the U2 logs. The two SHA-256 values in [results_u3.py](results_u3.py) cover the lines in original order, including newlines.
6. Repeat both replay ledgers and all pulse and synthetic outputs in fresh processes. Compare hashes. [maps.py](maps.py) independently reruns the [U1 mapping tests](../u12/overlap.py) and [D6 regroupings](../d6_group/regroup.py) on the frozen controls. Only scratch directories receive intermediate Parquet files.

## State and time

The source cursor tracks elapsed rain breakpoints or hourly winter release. It retains effective interception and remaining net supply across pauses. Canopy carry without a wet window goes directly to the soil posting in 24 equal parts. Charge this bypass once on each side of the surface ledger. The wave tracks wetting fronts, ponding, retained and mobile water. The scheduler supplies opening room in metres. D6 publishes a uniform depth to the strips of a column and permits zero background percolation during routing.

An advance ending at time *t* emits a direct volume at *t*. Accept arrivals on [start, end). Hold a right-edge direct packet ahead of the return posted at that instant. At midnight carry the two volumes separately with next-day time zero. Toe export leaves the hill. A zero-volume packet must be omitted by the producer. Inserting a timestamp alone can split a physical step.

Keep the starting time, endpoint and duration of every accepted advance in seconds. The consumer sees the first advance, moving and settling steps, arrivals and mixing according to its recording policy. Preserve the sparse minute totals and the original binary32 event rows. An event row's rate describes the following interval, so one endpoint remains unpublished until the next active interval or day close. Keep a separate binary64 intake for the soil calculation. The replay checks the binary32 reporting partition as well. It does not run erosion or chemistry on the new interface.

**Final hour.** In the archived `scheduled.rs`, `post` prepares the column and `exchange` submits intake, runs the synchronized sweep and settles the batch. Hours 1–23 then call `drain_link`, send return, post drainage and publish room in the first two layers after liquid and ice. Hour 24 returns a zero sentinel after settlement. Daily evaporation precedes the final `drain_link`, return dispatch and `transfer.post_hourly`. Root water use and carry update follow before daily closure. Preserve the last return in the receiver's midnight queue. U3 reads these effects from the original driver. U4 must reproduce this ordering with live soil.

## Independent accounting

For each committed hour, evaluate the following in m³, using recorded column area *A*. Terms in brackets are depths in m.

```text
surface residual = A × [opening mobile + retained + net local supply]
                 + accepted arrivals
                 − A × [intake + closing mobile + retained]
                 − sum of direct departures
queue residual   = morning carry + packets supplied so far
                 − cumulative accepted volume − pending volume
```

Count morning carry once in accepted arrivals. Check the final return batch separately when closing transit. Sum strip entries independently and reconcile each with opening and remaining room. Reconstruct the outgoing depth from the last strip. Require nonnegative entry, storage room and bounded outflow. The rounding allowance scales with binary64 epsilon, both sides of the volume equation and the number of contributions, including strip updates and packets. Signed sums cover the selected hours. They are numerical diagnostics across cells and dates, with no annual interpretation.

[synthetic.csv](synthetic.csv) uses prescribed room with no soil feedback. Case 1 combines retained water, irregular rain, a saturated receiver and tagged arrivals at 3,599, 3,600, 3,601, 86,399 and 86,400 seconds. Case 2 receives the previous transit on a fresh surface with unclocked carry. Case 3 has only final-hour melt. The [soil-only test](prescribed.rs) prescribes pulses into one uncapped layer. For constant hourly rate *I*, combined rate *k* = 1/24 + 0.2 per hour and opening mobile stock *S*, compare eight D6 updates with the independent one-hour solution

```text
S' = S exp(−k) + I (1 − exp(−k)) / k
lateral fraction of loss = 0.2 / k
basal fraction of loss = (1/24) / k
```

Use 20 mm opening water and inputs of 10 mm in hour 1, 3 mm in hours 10–13 and 20 mm in hour 24. This isolates the analytical drainage calculation. Interface limits and neighbor reconstruction need separate coupled checks.

## Offline reproduction

Use the [project environment](../../../python.md), locked Cargo cache, GNU time and the local [D6 archives](../u12/pin.py). This is a manual experiment. Run from the repository root with Python assertions enabled and a fresh scratch directory.

```sh
g=docs/work-packages/20261227_subsurface_hydrology/u3
work=$(mktemp -d /workdir/scratch/forest-u3.XXXXXXXX)
.venv/bin/python -B "$g/record.py" "$work"
.venv/bin/python -B "$g/maps.py" "$work"
.venv/bin/python -B "$g/bench.py" "$work"
.venv/bin/python -B "$g/replay.py" "$work"
.venv/bin/python -B "$g/results_u3.py" "$work"
for table in parity sensitivity extremes blackwood storage synthetic identity; do
    cmp "$work/tables/$table.csv" "$g/$table.csv" || exit 1
done
```

The study directory was `/workdir/scratch/forest-u3.vXNIdDC3`. The two builds and mapping checks ran in parallel with capture where independent. [Build hashes](builds.sha256) include generated sources and binaries. Executable hashes can depend on build paths. [Identities](identity.csv) give SHA-256 of the sorted file list for each set of tapes and hill outputs, then the two replay streams. Each list line is the lowercase SHA-256, two spaces, relative path and LF, sorted by path. Raw tapes and ledgers stay in scratch. [Costs](cost.csv) include recorder histories and the first replay pass, excluding compilation, Python reduction and repeats.
