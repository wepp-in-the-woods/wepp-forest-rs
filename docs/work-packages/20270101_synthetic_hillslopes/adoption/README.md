# Connected rectangles now keep exchanging water during recession

1 January 2027 · [Study](../package.md) · [Storm comparison](../transition.html) · [Run contract](../../../run-files/v1/hillslope.md#distributed-hourly-model) · [Migration](../../../run-files/v1/README.md#distributed-hydrology-migration)

**Adopted in `5c75d64c`.** Distributed hillslopes with two or more equal-width overland flow elements (OFEs) now use the extended ten-minute exchange rule. A single width shared by all OFEs and equal widths listed individually give the same result. Regenerate affected passes from the start of the history before routing. No run-file or pass format changed.

## What changes in the water calculation

An exchange sends infiltration to the soil column and updates the space available in its top two layers. Drainage can free space even as rain and runoff decline. Waiting until the end of the hour to credit that space produced a [runoff spike on 350 and 581](../transition/README.md). The surface now has access to it after each ten-minute exchange during recession.

- All connected elements share the schedule. A rise in net rain or melt selects the current and following hour. A rise in completed direct runoff selects the next two hours.
- On a rectangle, any element with some mineral soil and positive direct outflow during a selected hour keeps the next hour selected. Falling flow alone cannot start a new sequence. The model carries pending selections across midnight, including both hours after a rise at 23:00. The first comparison of each day still uses zero.
- Unequal widths keep the original triggers and midnight reset. Single elements keep hourly soil exchange. Surface routing on connected hillsides still uses six ten-minute steps. Erosion, tile withdrawal and soil return retain their hourly schedules.

## Production replay

We ran the five rectangular Blackwood hillsides from 1 January 1980 through 31 December 2025. For baseline we reused the release executable from the [initial exchange study](../exchange/README.md) at `1872d074`. The parent `3eb80bf5` has identical Cargo inputs and model sources. We built the adoption executable from those sources with the two production changes in `5c75d64c`. The later test additions affect only test builds. A fresh local release build also reproduced the adoption output on 350.

All ten output files on every rectangle matched the [extended schedule](../transition/benchmark.csv) byte for byte. The baseline matched the hourly controls. All five unequal-width Blackwood histories matched their original [adaptive reference](../../20261231_wbt_variable_width_mofe/stage4c/hourly/flow10/parity.csv) across the same ten files. Each of 25 runs passed all five water ledgers over 16,802 days. We checked daily particle class masses against delivery. The long runs remain manual.

| Five rectangles | Prior hourly | Adopted |
| --- | ---: | ---: |
| Surface water leaving hillsides (m³) | 7,638,519 | 7,619,631 |
| Sediment leaving hillsides (kg) | 391,375 | 372,675 |
| Hourly water gap (%) | 3.90 | 1.26 |
| Daily sediment delivery gap (%) | 10.71 | 3.18 |
| Daily deposition capture (%) | 70.29 | 87.97 |
| Annual peak hour shifts out of 230 | 34 | 11 |
| Wall time (s) | 76.11 | 82.57 |
| CPU time (s) | 75.30 | 81.62 |
| Peak resident memory per worker (MiB) | 79.32 | 78.95 |

The [physical scores](../transition/scores.csv) compare identical output histories with the 30-second simulations. Gaps sum absolute differences and divide by reference totals. Capture credits up to the reference deposition on each hillside-day, irrespective of location. The finer simulation measures resolution sensitivity. Field accuracy remains unknown.

The [daily changes](changes.csv) compare the two production schedules directly. On 13 October 2009 (day 286), the largest daily runoff change occurred on 350, from 1,699.94 to 488.94 m³. The largest daily delivery change occurred on 549 the same day, from 1,852.47 to 73.43 kg. The calculations include all earlier differences in soil and surface storage. These runs do not resolve the separate sediment allocation issue on 549.

The [timings](benchmark.csv) use GNU time on two Xeon E5-2697 v2 processors. Five processes each ran one hillside on one worker. Each ran hourly then adopted on cores 0–4, followed by adopted then hourly on cores 12–16. The table sums per-hill means for time and takes the largest resident memory. Separate cores ran tests during part of the replay. CPU increased 8.4% in this comparison. The [four-repeat experiment](../transition/README.md) measured 8.2%. Small differences vary with host load.

## Check scope

The [synthetic replay](synthetic.py) checks all 768 frozen one-year histories and their five water ledgers. All 276 rectangles with explicit widths and 36 with shared widths reproduced the experimental results across ten files per case. The shared widths also matched the corresponding explicit representations. All 396 variable-width and 60 single-element cases retained the [pilot digests](../i0/hashes.csv).

The D6 regression exercises falling runoff, pure rock, dry exits, one or two pending hours, expiration and the mapped reset. The connected routing regression checks that rain on the second element extends both elements through midnight and stops after the first dry hour. The five connected routing tests together took under 0.01 s in the local debug build. Use the existing locked workspace suite for these checks.

## Reproduce the release comparison

Run from the repository root with the [project Python](../../../python.md), cached Cargo dependencies, GNU time and taskset. The [Blackwood archive](../../20261231_wbt_variable_width_mofe/stage4c/hourly/flow10.md) provides the decks on the study host. Reserve cores 0–4 and 12–16 for the paired runs. The scripts check the output hashes. Timing and memory will vary.

```bash
study=docs/work-packages/20270101_synthetic_hillslopes
archive=/home/workdir/scratch/blackwood-flow10.UmVSintq
work=$(mktemp -d)
mapfile -t support < "$study/i0/support.txt"
for rev in 3eb80bf5 5c75d64c
do
    mkdir "$work/$rev"
    git archive "$rev" Cargo.toml Cargo.lock src third_party examples "${support[@]}" | tar xf - -C "$work/$rev"
    (cd "$work/$rev" && cargo build --locked --offline --release)
done
cp "$work/3eb80bf5/target/release/wepp-forest-rs" "$work/baseline"
cp "$work/5c75d64c/target/release/wepp-forest-rs" "$work/adopted"
.venv/bin/python -B "$study/adoption/replay.py" "$archive/decks" "$work"
.venv/bin/python -B "$study/adoption/changes.py" "$work"
cmp "$study/adoption/changes.csv" "$work/changes.csv"
bash "$study/transition/build.sh" "$work" carry
.venv/bin/python -B "$study/adoption/synthetic.py" "$work/synth" "$work/adopted" "$work/release-carry"
```
