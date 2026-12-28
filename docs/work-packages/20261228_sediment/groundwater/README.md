# Where does baseflow first enter the channel network?

28 December 2026 · Forest-RS `ae3db413` · [Sediment study](../package.md) · [Groundwater design for review](../../../requirements/groundwater.md)

The [channel calibration](../calibration/README.md) used D10. Under that boundary, little groundwater entered the network during the biggest storms. The revised survey boundary changes the scale of the question. In Rule the network received 30.27 million m³ of groundwater during those windows, compared with 0.30 million m³ in D10. Both calculations use the original local admission rule.

## Archived water volumes

Each percentage divides **first admission to all reaches** by **terminal outflow** for the same days. Water can subsequently infiltrate or stay in storage. These ratios measure the scale of the forcing. They do not identify the fraction of gauge water originating as groundwater.

| Control | First admission, million m³ | Terminal outflow, million m³ | Ratio | Reach-days with positive admission |
|---|---:|---:|---:|---:|
| Blackwood D10, 1980–2025 | 14.18 | 1,476.55 | 0.96% | 78.4% |
| Blackwood D25, 1980–2025 | 13.73 | 1,498.10 | 0.92% | 78.4% |
| Blackwood Rule, 1980–2025 | 799.90 | 1,652.01 | 48.42% | 94.9% |
| Cedar A, 1980–2003 | 237.46 | 1,363.75 | 17.41% | 98.4% |

For Blackwood the [36 sediment windows](../../20261214_blackwood_negative_sediment/windows.csv) include 282 of the 3,925 scored days between January 1, 1982 and September 29, 1992. The February and March 1986 floods are a subset. Loads come from the [original sediment accounting](../results/scores.csv).

| Blackwood | Storms | Other days | Two 1986 floods | Storm export (t) | Other export (t) |
|---|---:|---:|---:|---:|---:|
| D10 | 0.25% | 1.60% | 0.20% | 562 | 417 |
| D25 | 0.24% | 1.54% | 0.19% | 487 | 407 |
| Rule | 27.75% | 57.28% | 30.09% | 366 | 472 |

D10 and D25 have the same archived soil treatment and different anisotropy. Rule changes D25's hillslope lower boundary. The resulting differences include changes in runoff, lateral flow and bed history. The [Cedar control](../../20261227_subsurface_hydrology/d7b/factorial/README.md) retains its mapped boundary. The archives establish exposure to groundwater. They cannot show what would happen if the same groundwater emerged farther downstream.

**First experiment for review.** Keep each control's complete history, existing passes and channel inputs fixed. Vary only the point of admission. Test the zero-flow branch independently because [WSHIRS](../../../src/continuous/channel_water.rs) can activate on any positive groundwater admission in the absence of warm rain and melt. Quantify both the direct change to storm hydraulics and the accumulated effect on bed material available at the next flood.

## Reproduction

Use the [project environment](../../../python.md) from the repository root. [admission.py](admission.py) reads the D7 archives and writes [admission.csv](admission.csv). It checks the terminal file against the [baseline hashes](../results/audit.csv), verifies dates and reach slots, and records a SHA-256 digest of the channel soil table for each run.

```sh
g=docs/work-packages/20261228_sediment/groundwater
tmp=$(mktemp -d)
.venv/bin/python -B "$g/admission.py" /workdir/scratch/forest-d7a.ice44 \
    /workdir/scratch/forest-d7b-83519a07 "$tmp/admission.csv"
cmp "$tmp/admission.csv" "$g/admission.csv"
```

For each reach-day recover first admission as `Base (mm) × Area (m^2) / 1000` in `chnwb.parquet`. [channel_baseflow](../../../src/channel.rs) forwards upstream groundwater until the contributing area reaches 1 ha in these decks. Downstream throughflow does not count as another admission. The terminal row agrees with `Baseflow (m^3)` in `chanwb.parquet`, which records only first admission at the terminal reach. Use its `Outflow (m^3)` for the denominator. Compare annual admission totals with summed `Baseflow Volume` in `loss_pw0.all_years.hill.parquet`. The largest absolute annual difference was 0.0421 m³ or less across the four histories.
