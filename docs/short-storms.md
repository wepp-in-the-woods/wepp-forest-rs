# Short-storm outlet peaks

Use this **experimental comparison** when a short burst or a pair of
storms might be obscured by the 600 s routing grid. It runs a complete
hourly hillslope and watershed history at 600 s and 10 s by default.
Each run uses its own intervals from the terminal hillslope through the
outlet. It reads the original inputs and regenerates every pass.
A saved production pass alone cannot recover the timing lost within
a ten-minute interval.

## Run a comparison

From a Git checkout with Cargo, Python 3.10 or later and tar, supply the
watershed TOML followed by the hourly hillslope TOMLs, one per ID.
Use matching years, a standard 600 s MC4 channel deck and a new destination.
Set the comparison options in the [watershed run file](run-files/v1/watershed.md#short-storm-comparisons).
For the Grand Lake example, uncomment this table in `examples/run-files/pw0.run.toml`.

```toml
[short_storm]
seconds = 10
check_spacing = true
output = "../../target/lake-10s"
```

Pass only the run file paths to the tool. There are no command-line
overrides for the comparison settings.

```sh
python3 tools/short_storm.py examples/run-files/pw0.run.toml examples/run-files/p1.run.toml
```

The table and all three keys are optional. The defaults are 10 s,
`check_spacing = false` and `output = "short_storm"`. Relative paths
start at the watershed file's directory. Choose a new directory for
each comparison. Existing destinations are refused.

Setting `check_spacing = true` adds a third run at the same refined step.
It doubles the MC4 cell limit from 101 to 202. The travel-time rule
still chooses the count, so only reaches and times affected by the limit
get a different grid. This extra run can take longer than the other two
combined. Use `seconds` to select 120, 60, 30, 15, 10 or 5 s.

For the 120 s rain pulse see the [replay instructions](work-packages/20261218_short_storm_peaks/package.md#replay).
Prefer scheduled or breakpoint forcing when rain timing is measured.
Ordinary CLIGEN retains the estimate based on modeled excess and the
assumption of midnight onset. Finer bins cannot supply a missing storm
start, travel time or within-hour class sorting. Soil return known only
at hour close can produce a concentrated input on fine grids.

The tool builds the committed model at HEAD in the local diagnostic
cache. The scratch builds use private pass signatures and remove
their passes before publishing results locally. The original watershed
pass paths are ignored. The diagnostic replaces each path with the new
pass for its hillslope ID. It leaves input decks and production binaries
alone. Use small networks first. Per-day arrays, optional step reports
and work increase with resolution. On one connected year, requesting
step output took about 20 s and 435 MiB at 10 s after compilation.
Omit `outputs.channel_sediment.steps` in a copy to reduce output size.

## Read the results

- `comparison.csv` pairs each physical year and Julian day. Compare
  `peak_m3_s_600s` and `peak_m3_s_10s` for solved outlet discharge.
  The matching `peak_s` fields are seconds from that date's midnight.
  An opening peak can occur at zero. A dry zero has no peak time to interpret.
  For a recession crossing midnight inspect both dates.
- Volume, net loss, closing storage and water residual are in m³ for
  the outlet reach. Sediment export is in kg. Net loss can be negative
  when soil return exceeds intake. All standard Parquet outputs and
  requested channel reports are under each grid's `hills` and `watershed`
  directories. The steps report gives interval means.
- `arrivals.csv` contains wet intervals by hill and right edge in seconds,
  with surface water in m³ and five class masses in kg. The tool checks
  every ten-minute amount and date against the control before saving.
  `run.txt` records source, build keys, inputs, runtime and maximum errors.
- With `check_spacing = true`, `spacing.csv` pairs the same daily fields for
  the standard and doubled limits. Compare `peak_m3_s_standard` and
  `peak_m3_s_double`, then the two `peak_s` fields. At 10 s the detailed
  outputs are under `10` and `10-double`. The tool requires byte-identical
  decoded hillslope arrivals between the two. The build and cell limit
  factor for each run are in `run.txt`.

For a two-minute pulse, start at 10 s. Check magnitude, timing, water,
sediment and sensitivity to small shifts in onset. A shorter step may
hit the cell limit even when 10 s does not. Report the range when
the grid matters. The [reach and plot checks](work-packages/20261218_short_storm_peaks/field-and-spacing.md)
show where the results remain sensitive. Production routing stays at 600 s.
