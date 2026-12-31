# Reproduction and limits

27 December 2026 UTC · [Study plan](plan.md) · [Physical controls](../controls.md) · [D5 recipe](../d5/methods.md)

## Manual run

Use the [project environment](../../../python.md) with analysis and plotting dependencies, without Python optimization. The branch handoff was `aadbb53bf47ab8aa9410031fcdd8917ad97232b5`. The numerical plan was committed at `874391bc` before comparisons. Original D5 used the experimental Rust source based on `69ba651b` with D1–D5 patches through the compensated and frozen-receiver correction. No new native Forest comparisons. The input archive is `/workdir/scratch/forest-subsurface.pMVG3G/d5c`. Only its accepted builds, histories and mapped crossings enter. D1 supplies the hourly reader. The [control manifest](manifest.csv) links input digests and trace, HBP, WAT, PASS and summary SHA256 values. [Executable hashes](binaries.sha256) apply to the original scratch location. Rust paths and timing can change.

From the repository root, with these archives mounted read-only or left untouched, use a fresh root. Run the control command first. The experiments command checks earlier grid and time reductions, runs independent numerical diagnostics, and replays the surface intervention on the accepted control only.

```sh
set -eu
s=docs/work-packages/20261227_subsurface_hydrology/d5_spatial
work=$(mktemp -d /workdir/scratch/forest-d5-spatial.XXXXXX)
bash "$s/control.sh" "$work"
bash "$s/experiments.sh" "$work"
```

[Control steps](control.sh) · [Experiments](experiments.sh) · [Grid and perching checks](recheck.sh) · [Layer exchanges](exchanges.py)

The original run used `/workdir/scratch/forest-d5-spatial.oYEka5`. Independent jobs overlapped. The build logs in control and room identify the local release targets. Reuse only regular-file copies. Check all seven [D5 binaries](../d5/binaries.sha256), the twelve handoff tables, the six extension HBP hashes and the 26 reconstructed summary frames. The preflight passed. [Archived replay](archive.py) checks grouped duplicates, recomputes primary, extension and crossed results in recheck, then compares against D5. The extra exchange check reconstructs source arrays from December 31 ROOT, verifies zero ice, every mapped layer, area means and diagonal HBP hashes. The linked D5 reducer checks entering histories, signed interventions and hourly versus PASS. The output of metrics.py has a `_summary` suffix in scratch. Its six compact tables here omit that suffix. [Verification](verify.py) compares all tables and reconciles the band totals within printed precision. Cost columns are measurements, excluded from repeat comparisons.

The plane decks are exact copies of the D5 0.5-8 Blackwood cases. The single simulation OFE per soil column is 2, 1 or 0.5 m long and 160 m wide. Each has 4, 2 or 1 surface strips. The physical target remains 0.5 m, and each hour has eight internal soil intervals. Keep source hydraulics, D3 projection and mobile fraction, 200 mm treatment boundary, partial bottom, D4 analytical competition, active frost, groundwater, vegetation, ET, infiltration and return clocks. The archived decks use smoothed temperature, hourly Harder–Pomeroy with zero offset and the single-layer snow calculation at 0.50 albedo. Cedar Kcb is 0.80 and Blackwood 0.95. The S12 precipitation factor 1.20 is already present. No new scaling, fitting or selection by basin.

## Prescribed soil tests

[Preparation and verification](isolate.py) · [Kernel](replay.rs) · [Runs](matched.csv) · [Depth exchanges](depths.csv) · [Uptake](uptake.csv)

Take the full 1980 history through each prescribed start from its own instrumented control. These are diagnostic initial-value problems. The full coupled runs use no shortcuts. Preserve the six hourly layer properties, actual surface intake, measured evaporation and each between-hour liquid change including thermal redistribution. A tiny negative K from subtracting lateral supply is treated as zero after checking it is within binary64 epsilon in metres. Require the original grid with its own forcing to reproduce every hourly stock. The largest absolute deviation over the three 38-day replays was 3.04 × 10⁻¹⁵ m or less. Fixed thermal adjustments are bounded by available liquid. No withdrawal was unfunded. Track the signed applied adjustment separately from ET. No ice remains for the December 16 and later opening substitutions.

For finer grids, replicate the source values within exact physical boundaries. For coarsening take the area mean. Scale horizontal rates and ceilings inversely with receiving length. Preserve all other properties. Each column has the same area as its neighbor, so the shared face depth corresponds to the same volume on both sides. Use [separate contact checks](numerics.md) for nonuniform boundaries. The 0.25 m extension is a soil-only calculation with prescribed intake. It has no finer surface solver.

In matched.csv, source and n give source and solver counts. Entry identifies the source for intake, with own meaning the source column. Limited = 1 marks the rejected trial. Mode 0 is unforced lateral recession, 4 adds prescribed surface intake without vertical loss, 1 activates vertical competition including basal drainage, 2 adds observed evaporation and root debits, and 3 replaces the prescribed root debit by SWU evaluated at each local stock. Keep the recorded potential and interception in mode 3. Copy the deck tolerance 0.1, root-depth truncation, cumulative demand and original 10⁻¹⁰ m draw rule. Compare the calculation directly with the fine-grid ROOT draws. The separate uptake table compares SWU on averaged pre-draw stock and demand with the area mean of SWU on local inputs, conditional on that potential.

Pre ends at December 31. Storm covers January 1 alone. Native checks continue through January 7. Depth and flow totals are plane mm. Third is net lateral at 200–400 mm, vertical is downward across 400 mm, band20 and band40 are contributions to net lateral over 20–40 and 40–60 m. Max error is the worst per-layer residual in m. Drift is the signed plane sum in mm. Stock and net differences use the remapped source history as comparator. Unmet is the rooted target less draw, or the unfulfilled prescribed debit. Returned water exits this soil diagnostic, with no reinfiltration. Elapsed seconds cover the entire invocation, repeated on both output rows. In depths.csv, start with the fine control and substitute replicated 1 m opening stocks in groups selected by mask bits 1 (0–200), 2 (200–400) and 4 (400–970 mm). The difference from mask zero in opening is the charged intervention. Hold fine inputs fixed.

## Surface experiment

[Room intervention](room.py) · [Six runs](rooms.csv)

Keep the distributed 1980–2025 integrations and surface wave. For January 1 only, prescribe the hourly space offered to each of 160 surface strips. Take the sum of positive top-two-layer pore deficits at opening and each subsequent hourly refresh. Use the 1 m controls duplicated within a pair, the fine controls individually or their pair mean. Let the wave deplete space normally within the hour. Keep both the actual soil update and its return. The imposed limit is a capacity, never a water credit. LIMIT records the natural and imposed values by hour and strip. Limit change is the signed sum of these differences over 24 refreshes in plane mm. It is neither accepted intake nor an additional flux. This open-loop experiment isolates spatial averaging in the given histories. It does not solve a new coupled model at intermediate resolution.

Check all 3,840 addresses and values per replay, pre-1997 daily equality, daily audit bounds, actual strip counts, HBP against PASS, and byte identity of both native diagonals for HBP, WAT and PASS. The tables give depths in mm, peak in mm/h and centroid in hours. Intake by band is a contribution to the whole plane.

## Cost and unsuccessful checks

The private reduction took 111.5 s, and repeated profiles and increments 24.2 s. The corrected receiver test build took 65 s. The observer build took 32.8 s and its batch 659.5 s including build. Histories took 175, 321 and 619 s as column count doubled. The 38-day reduction took 22 s. The transport sweep took 37.2 s, matched and depth runs 87.7 s. The intervention build took 34.3 s and its six-run batch including build took 624.5 s. The intervention reduction took 143.7 s. A second 84.1 s prescribed replay reproduced matched, depth and uptake results exactly apart from timing. These jobs shared a host. Timings do not add. Keep all runs manual.

The first archive import collided with the D1 observer name. The new observer was renamed instrument.py. The initial uptake check used incorrect ROOT offsets and the first series cache omitted W and B. These were reduction errors. Corrected reductions re-read the raw files. The first intervention reducer searched one directory too high for the hourly reader. It was rerun with the correct private parent. A contact assertion initially compared ordinary and compensated sums for bit equality. The values 0.004323323583816937 and 0.004323323583816936 m differ by one rounding unit. Use the eight-addition bound and retain independent volume and deterministic-repeat checks. The physical failures of the reconstruction and its midpoint correction are preserved in [the bound tests](bounds.csv). None required altering the accepted histories or audit limits.
