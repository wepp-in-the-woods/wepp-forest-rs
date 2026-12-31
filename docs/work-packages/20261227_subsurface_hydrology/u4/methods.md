# U4 implementation and replay

28 December 2026 UTC · [Findings](README.md) · [Interval contract](../coupling.md#interval-contract) · [U3 surface](../u3/methods.md) · [Campaign](../package.md#current-handoff)

## What runs

The study started at `576cbef5` on `feature/distributed-hillslope-hydrology`. The latest change to shipped source was `59eea6c3`. [prepare.py](prepare.py) builds a disposable model from the [D6 paired archive](../d6_group/methods.md) at `ef7d1509`. It adds the [U3 resume state](../u3/resume.rs), a [surface adapter](surface.rs) and the [scheduler and ledger](scheduler.rs). The Rust fragments compile inside their owning modules. The command-line program in this checkout does not run this experiment.

The D6 distributed driver already has one suspended task per physical column. Its outer loop polls columns from divide to toe once per hour. Each task now requests exactly one surface hour from the adapter. A task yields after its intake reaches the common barrier. The driver advances all submitted columns with the same D6 soil sweep before releasing the tasks. This preserves the original order while removing the whole-day surface solve from the live path. There is no repeated day, prediction of tomorrow's return or additional retry limit. U3's [discard and retry test](../u3/README.md) covers surface trials. A committed soil hour cannot be rolled back by this implementation.

1. Publish room in metres from the prepared soil at opening. Within an hour the wave tracks depletion by strip. At subsequent openings use the liquid and ice remaining in the first two layers after redistribution. Keep the original day-prepared frost state.
2. Accept the upstream batch and any right-edge packet held from the prior hour. The receiver processes [start, end). Commit one wave hour. Send direct volumes immediately to the downstream task with the original substep timestamps. Infiltration carries its volume in m³ and the depth on its original area. Use that depth on the same footprint to avoid an extra rounding operation. Other areas receive volume divided by receiving area.
3. Prepare and submit every column. Run eight 450 s drainage intervals. D6 partitions local intake across the top two cells, transports lateral water by donor depth and credits overlap by volume. The deepest receiving layer gets any water below its profile. Preserve the integrated face calculation and the existing local cascade fallback. Groundwater receives basal drainage once.
4. Settle the soil batch. For hours 1–23 redistribute excess, send return at hour close and publish the next room. Direct water exactly on the boundary precedes the return. Incoming direct and returned water remain distinct in transit. The toe queue is external, including packets stamped at 86,400 s.
5. In hour 24 settle intake before evaporation. The final redistribution, return and hourly transfer posting follow evaporation. Root extraction and canopy carry follow that posting. Count soil evaporation after removing the residue store contribution and root extraction after accounting for interception and carry. Close the day and compare each receiver's two carry components with the next opening. Consumer minutes, events, hydraulic steps, hourly flow and pass output retain their original clocks. The surface adapter retains the day history for existing consumers.

## Two internal clocks

Both calculations synchronize on the hour. Only the wave's speed estimate and local water allocation within a split forcing window differ. The [U3 generator](../u3/window.py) copies the D6 advance method. Let *W* be net water available over a scheduled source window of duration *T*, *s* the segment ending at the next arrival or the window end, *r* the time to the window end at segment opening, *e* elapsed time in this segment and *dt* the proposed step.

| Calculation | Water included in the characteristic speed bound | Local water applied |
| --- | --- | --- |
| Original | (W × s/T) × (s − e)/s | (W × s/T) × dt/s |
| Fixed window | W × (r − e)/T | W × dt/T |

Both still cut a step at an arrival. The fixed window prevents a later arrival from shortening the rain horizon used to choose a step that closes before the arrival. The original clock is the parity control and retains the [known look-ahead](../u12/README.md#a-second-timing-effect-inside-a-minute). The fixed window retains the small sensitivity to splitting a step in progress. The producer emits no packet at zero volume. The private `fixed-window` marker selects the numerical experiment only in the scratch build. No scientific setting was added.

## Verification

The [U3 isolated controls](../u3/methods.md) exercised the surface with prescribed room and the soil with prescribed intake before coupling. The [campaign](campaign.py) uses the [U1 reference chain](../u12/methods.md#reference-chain), [U3 capture identities](../u3/identity.csv) and [same inputs](../u12/inputs.sha256). All histories begin on January 1, 1980. Cedar ends in 2003 and Blackwood in 2025. Annual differences use calendar years 1982–2002 and 1982–2025 respectively. Full-period sums, first changes, extrema and balance checks include warm-up.

Use five field profiles and both 80 × 160 m planes. Keep smoothed temperatures, hourly Harder–Pomeroy with zero offset, single-layer snow and albedo 0.50, active frost, the upper-heat thaw correction, Cedar Kcb 0.80, Blackwood Kcb 0.95, S12 Blackwood precipitation ×1.20 and the archived soil settings. Target spacing is 1 m for soil and 0.5 m for surface strips. Historical standard remains a [paired comparison](../u12/runs.csv) outside the distributed scheduler. Shipped-driver comparisons belong to U5.

### Accounting by hour

Each entry below uses binary64 volumes. Clock positions are one-based hours in the tables.

| Check | Inputs | Outputs |
| --- | --- | --- |
| Surface | Opening mobile and retained water, local net supply, received direct and returned water | Accepted infiltration, direct departures, closing mobile and retained water |
| Soil | Opening soil stock including ice, infiltration, incoming lateral credit | Closing stock, lateral withdrawal, basal drainage, surface return, soil evaporation, root uptake |
| Direct queue | Pending direct water plus upstream departures | Received direct water plus pending right-edge packets |
| Return queue | Upstream return at previous close, or opening carry | Return received at this opening |
| Lateral | Upstream withdrawal over donor area | Credit over receiver area |
| Consumer | Direct emissions, then direct plus return | Corresponding direct and total hourly bins times area |

The soil ledger starts after thermal preparation. Ice is present on both sides, with zero within-hour phase change under the pinned order. The separate D6 daily ledger includes net atmospheric forcing, cryosphere and canopy stores, ET, lateral and surface exits and recharge. The engine checks the toe queue separately against the final donor and empties it. It never adds the return a second time to infiltration.

For each approximate equality the bound is *n* × binary64 epsilon × (absolute input + absolute output). The surface and consumer checks allow one path per advance and strip with the [existing D6 operation allowance](../u3/methods.md#independent-accounting) for source splitting, face transfer, minute accumulation and arrivals. The direct queue counts arrivals and boundary sums. Lateral accounting allows ten contributing layers and three volume operations in each of eight substeps. Soil uses the conservative D6 stock and exchange allowance of 24 × 8 + 8 operations. Return timing, midnight component carry, toe dispatch and adjacent closing/opening stocks are exact checks. The archived whole-hill ledger retains its own bound.

[verify_live.py](verify_live.py) also compares each decoded hourly toe bin on the [21 selected dates](../u3/tape.rs) against direct plus return and all daily totals against the pass series. It uses D6's output precision limits. To isolate pass-file normalization, divide the accepted toe volume in each hour by its daily sum and multiply by the archived daily pass depth. Use zero for dry days. For comparison with decoded hourly bins, scale binary64 epsilon by daily depth and allow one accumulation per step, two sums of 24 bins and 12 conversions and arithmetic operations across the two paths. This tests the [driver’s reporting convention](../../../../src/continuous/driver.rs) independently of the hourly exchange. The original driver must reproduce the 11 hill files in each comparable archive and the U3 recorded surface amounts and step counts. The Blackwood 101 repeats must match all 11 files, every selected journal row and full-period error summaries. The two clocks must use the same input hashes and local supply on all traced hours.

### Geometry and isolated tests

- [contacts.py](contacts.py) replays the [independent D6 layer balance](../d6/layers.py) and [cumulative donor integration](../d6_group/interface.py) on 46 trace days. The original contacts join 970 and 380 mm profiles in both directions between columns 13 and 14. The two additional cases move that contact by one quarter of a column, keeping the two-column span fixed and interpolating the shared grade. Short uses the shallower receiver with a smaller donor area. Long reverses both. These are transfer tests. The physical material boundary moves, so the 0.1% regrouping screen does not apply.
- [layouts.py](layouts.py) applies the 18 reporting layouts and 14 plane groupings to each live calculation with physical geometry held fixed. Check area-weighted soil, ice and snow storage and ET, including full, evaluation, annual and July–September ET windows. The [earlier mapping checks](../u3/maps.py) also recheck all 28 D6 plane regroupings including standard and preserve real management and material identities. This establishes conservative reporting over the tested geometry. General remeshing and mixed management evolution remain outside the experiment.
- [manufactured.py](manufactured.py) compiles a [three-column test](fixture.rs) against the same scheduler and soil sweep. The [initial profiles](fixture_soil.rs) have two or four 125 mm layers. The middle column is full with either liquid alone or half of pore capacity occupied by ice. No lateral outlet or basal leakage is available there. Its return must equal the first column's lateral loss, even when direct surface flow also arrives. The third column receives return at the next opening. Reverse the depth direction and donor/receiver areas of 5 and 3 m². Pair a first-hour pulse with and without another in hour 24. Check the first 23 hours for identical postings and storage, then follow transit through the second day. The alternate receiver-area conversion is checked without a second debit. This fixture has no ET, thermal evolution or interception.

## Offline replay

Use the [project Python environment](../../../python.md), GNU time, the locked Cargo cache and local archives named in [pin.py](../u12/pin.py) and [verify_live.py](verify_live.py). Use a fresh scratch directory and keep Python assertions enabled. This is a manual investigation. The campaign launches 24 single-worker histories concurrently.

```sh
p=docs/work-packages/20261227_subsurface_hydrology
u="$p/u4"
work=$(mktemp -d /workdir/scratch/forest-u4.XXXXXXXX)
.venv/bin/python -B "$u/prepare.py" "$work"
.venv/bin/python -B "$p/u3/maps.py" "$work"
.venv/bin/python -B "$u/manufactured.py" "$work"
.venv/bin/python -B "$u/campaign.py" "$work"
.venv/bin/python -B "$u/contacts.py" "$work"
.venv/bin/python -B "$u/layouts.py" "$work"
.venv/bin/python -B "$u/verify_live.py" "$work"
for table in balances changes controls dates first hourly sources storm; do
    cmp "$work/tables/$table.csv" "$u/$table.csv" || exit 1
done
cmp "$work/fixture/cases.csv" "$u/cases.csv"
cmp "$work/contacts.csv" "$u/contacts.csv"
cmp "$work/layouts.csv" "$u/layouts.csv"
```

The study used `/workdir/scratch/forest-u4.Lykrl5B1`. [Checksums](builds.sha256) are relative to that directory. [Deck and output identities](sources.csv) follow the [U3 list convention](../u3/methods.md#offline-reproduction). The campaign used `model`. Formatting both sets of generated Rust modules with `rustfmt --edition 2024 --config skip_children=true` yielded identical sources. After formatting the fragments, `clean/model` reproduced both complete Blackwood 101 runs, including all 11 files and the live journal for each. The final `clean/fixture/model` includes the alternate-area assertion and reproduced the original fixture table. Paths and toolchains can affect executable hashes. CPU seconds and resident memory in [coverage.csv](coverage.csv) are per instrumented process, excluding compilation, reduction and repeat runs. Raw journals stay in scratch.
