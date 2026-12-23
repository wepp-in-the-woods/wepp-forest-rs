# How the conductivity comparison works

December 23, 2026 · [Results](README.md) · [Daily comparison](conductivity.html) · [S12](../../package.md)

## Identify the source of the step

The [inventory](inputs.csv) matches each of the 2,335 OFEs in the
calibrated `graceful-ratification` deck to the named soil variant in its
source stack and the generated map-unit soil before cover adjustment.
[The check](inputs.py) compares depths, vertical conductivities and
anisotropy throughout each profile. It checks the project lookup against
the actual cover-specific values. The CSV pairs the row ending at
200 mm with the next one. Conductivities are in mm/h and depths in mm.
Area is slope width times OFE length, checked against the existing
[hillslope inventory](../hills.csv). The denominator is the 26.579 km²
of hillslopes in the model.

The archived project lookup has the same SHA-256 as the
[disturbed lookup at WEPPpy ef5fa09b](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv).
That revision documents three distinct operations.

1. [ADR-0110](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/docs/adrs/ADR-0110-generated-soil-200mm-boundary.md)
   creates separate rows for the same material across 200 mm.
   The [Rust reader](../../../../../src/continuous/soil.rs) replaces the
   conductivity of every source horizon entering the first 200 mm cell
   with that of the first horizon. A crossing horizon can carry that
   replacement into the cell below. Removing the split would change
   which material receives the surface adjustment.
2. The [disturbed lookup documentation](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/wepppy/nodb/mods/disturbed/README.md#L95)
   describes `avke` as surface effective hydraulic conductivity.
   [The 7778 writer](https://github.com/rogerlew/wepppy/blob/ef5fa09bcb5f9050331274dc59f9f7b14ed88259/wepppy/wepp/soils/utils/wepp_soil_util.py#L973-L1005)
   uses it for the soil conductivity of horizons through 200 mm. The
   values below the split retain the generated soil conductivity.
3. The [S12 calibration](../../calibrated/methods.md) changes 10 to 25
   where already present, preserving all ratios of 1. Both sides of
   every 200 mm pair have the same ratio in this deck.

The first two operations belong to input preparation. The third changes
the magnitude of lateral conductivity. A surface effective conductivity
and a deep saturated conductivity may represent different processes
and measurement scales. This experiment cannot establish which values
would be appropriate for a given soil.

## Isolate the two directions

The reference is the [distributed S12 history](../../calibrated/README.md)
at `fd748085`. Each trial uses the same archived release executable
and copies the same inputs. See [equivalent source](../../package.md#reproducing-the-model-revisions).
Each modified hillslope starts on January 1, 1980 and runs through
December 31, 2025. Precipitation ×1.20, rain–snow threshold −1.5 °C,
Kcb 0.95, initial conditions, bed conductivity, snow physics, erosion and
channel parameters remain fixed. There is no refit or holdout.

Select the 181 shallow hills with zero bed conductivity. H278 has no
increase in conductivity at 200 mm and keeps its reference pass.
The remaining 180 hills contain 736 affected OFEs. Add H572 as a
separate check on a deeper profile with nonzero bed conductivity.
This leaves 420 identical hillslope passes per watershed trial.
The experiment targets the high lateral-flow group. It does not flatten
every step in the basin.

For each source row below 200 mm with conductivity $K$ greater than
the value $U$ in the row ending at 200 mm, let $A$ be the calibrated
input ratio. The [scratch edit](replay.py) expresses the desired
lateral conductivity through the existing 7778 ratio field.

| Case | Input conductivity | Input ratio | Lateral conductivity |
| --- | ---: | ---: | ---: |
| Reference | $K$ | $A$ | $AK$ |
| Vertical only | $U$ | $AK/U$ | $AK$ |
| Lateral only | $K$ | $AU/K$ | $AU$ |
| Both | $U$ | $A$ | $AU$ |

These compensating ratios are arithmetic controls. Some are far outside
normal calibration ranges. In particular the vertical test on H417
OFE 2 uses 187.5 below the split so that 60 × 187.5 still gives
11,250 mm/h laterally. The lateral-only test keeps 450 mm/h vertically
and uses 3.333… to obtain 1,500 mm/h laterally. Neither ratio is a
recommendation. The change propagates into the extension of the last
source horizon. The shallow columns have 600 mm modeled depth.

[Check the mapped values](mapping.py) with the existing [Rust column probe](../depth.rs).
It uses thickness-weighted harmonic vertical and arithmetic lateral
conductivity. [The examples](examples.csv) show layer bottoms in m and
conductivities in mm/h. The first two layers are identical across all
four cases. In the lateral-only test the vertical values are identical
throughout. The vertical-only test preserves mapped lateral values to
within [1.43 × 10⁻⁷ relative](precision.csv) after single-precision
conversion. A small difference between full histories can include
roundoff and state feedback. The vertical test changes a soil property
used by the entire model, including infiltration where applicable.
No particular flux or antecedent storage is held fixed.

## From each hillslope to the outlet

- [Delivery](delivery.py) uses the [S12 reader](../../spring/extract.py)
  to match OFE, calendar year and Julian day for all 16,802 days of each
  history. It checks the reported balance bounds and reference lateral
  totals. Surface, lateral and groundwater volumes come from PASS at
  the toe. Internal transfers between OFEs are counted only at export.
  [Paired results](pairs.csv) give November–December totals outside the
  observed flood weeks, the largest signed daily delivery change by
  absolute magnitude and the full scored change, all in m³. The
  [window totals](delivery.csv) separate H417 and H572 from the
  180-hill aggregate. H417 is part of that aggregate. Storage change
  sums daily changes in soil water over the selected dates.
- [Hourly checks](trace.py) use the [November observer](../event.sh)
  on November 6–12, 2002. Each traced pass must match its uninstrumented
  counterpart byte for byte. The [layer accounting](../event.py)
  checks the hourly balance and the final transfer between H417 OFEs.
  [Daily sums](trace.csv) are in local OFE mm. The bottom donor is the
  lowest numerical soil layer. The returned column records soil return
  to the surface. It differs from total hillslope surface export.
- [Routing](route.py) verifies the hashes of 181 regenerated passes and
  420 unchanged passes in each trial. Each set of 601 passes traverses
  the original 315 corrected-width channels with a 600 s MC4 interval
  and Manning’s n of 0.040. [Scoring](outlet.py) uses the existing
  [outlet and budget checks](../../spring/audit.py) and compares
  element 916 to USGS 10336660 on all 16,071 days in 1982–2025.
  Daily discharge equals volume divided by 86,400 s. KGE uses correlation
  and the ratios of standard deviations and means. The reference
  reproduces the prior daily series and flood windows.
- November–December outside dates exclude the 20 largest observed
  November–December flood weeks on the [original calendar](../methods.md).
  The separate [flood scores](floods.csv) use the 20 largest independent
  observed events in all months. Each compares the maximum daily mean
  within one day and the centered seven-day volume. Bias uses the ratio
  of summed modeled to summed observed values. [Event records](events.csv)
  distinguish daily and instantaneous discharge. The following 21 days
  after November 6–12 end December 3. This window includes any intervening
  inputs and cannot identify individual parcels of water.

## Manual reproduction

Use the [calibrated archive](../../calibrated/methods.md), the matching
project soil files and the [project Python environment](../../../../python.md).
The scripts require an existing `P25/full/model` matching the archived
executable hash. The original archive also contains the scratch depth
probe and event observer under `drainage`. If needed, rebuild those in
a fresh scratch directory with [depth.sh](../depth.sh) and
[event.sh](../event.sh) and use that directory as the archive's
`drainage` subdirectory. Keep published and production inputs untouched.
Run from the repository root.

```sh
set -euo pipefail
p=$PWD/.venv/bin/python
g=$PWD/docs/work-packages/20261223_blackwood_diagnosis/drainage/conductivity
w=/home/workdir/blackwood-three-TOsLHmyQ
project=/wc1/runs/gr/graceful-ratification
t=$(mktemp -d)
mkdir "$t/results"
probe=$(find "$w/drainage/depth/target/debug/deps" -type f -executable -name 'wepp_forest_rs-*')
"$p" -B "$g/inputs.py" "$w" "$project" "$t/results"
"$p" -B "$g/replay.py" "$w" "$t/full" 36
"$p" -B "$g/mapping.py" "$w" "$t/full" "$t/results" "$probe"
"$p" -B "$g/trace.py" "$w" "$t" "$t/results"
"$p" -B "$g/delivery.py" "$w" "$t/full" "$t/results"
"$p" -B "$g/route.py" "$w" "$t/full" 14
"$p" -B "$g/outlet.py" "$w" "$t" "$t/results"
"$p" -B "$g/render.py" "$t/full" "$t/results"
```

Worker counts are operational. The original run used 36 concurrent
single-threaded hillslopes and three concurrent 14-thread routing jobs.
The [report generator](render.py) embeds the daily series and controls
for offline use.
