# Topanga hillslope mutation study

**Completed in both models.** Rust and Forest agreed on all 286,363
event dates across the 1,368 cases. They selected the same pairs for
each plot and classified every pair the same way against the twofold
and fivefold guides. Six small changes had opposite signs.

[Four-page comparison PDF](topanga-mutations.pdf) · [Parity plot](figures/parity.png) · [Original project replay](../20261214_topanga/package.md)

| Metric | Eligible in each | Beyond 2× | Beyond 5× | Outside plot limits | Rust | Forest |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Runoff | 221,091 | 174 | 17 | 67 | [Fig. 1](figures/rust/mutation-1.png) | [Fig. 1](figures/forest/mutation-1.png) |
| Hillslope sediment delivery | 127,170 | 244 | 49 | 0 | [Fig. 2](figures/rust/mutation-2.png) | [Fig. 2](figures/forest/mutation-2.png) |
| Peak flow | 198,423 | 790 | 187 | 181 | [Fig. 3](figures/rust/mutation-3.png) | [Fig. 3](figures/forest/mutation-3.png) |

**Conductivity accounted for 760 of 790 twofold peak responses** and
179 of 187 fivefold responses. The twofold rates were 760/102,917
for conductivity and 30/95,506 for cover. Of the 790, 589 were in
the burned scenario and 399 had surface return in at least one run.
See [counts](counts.csv) and [breakdown by scenario and mutation](strata.csv).
These are sensitivity screens. They cannot establish a physical defect
or the frequency of independent storms.

On undisturbed Hill 106 on 15 February 1986, the baseline was 2.980 mm/h
and the four small mutations ranged from 2.913 to 3.051 mm/h in both
models. The [historical reproduction](../20261214_topanga/package.md#hill-106-peak-flow-anomaly-on-15-february-1986)
used larger cover and canopy changes. The current models agree closely
in both experiments.

## Directional incongruence

The original Topanga study expects increasing Ksat or cover to lower
the response and decreasing either to raise it. The dark markers in
the plots include responses that move in the same direction as the
parameter and exact ties. This classification measures direction within
a model. It is independent of the twofold and fivefold magnitude guides.

| Metric | Eligible | Rust incongruent | Forest incongruent | Rust ties included | Different labels |
| --- | ---: | ---: | ---: | ---: | ---: |
| Runoff | 221,091 | 71,844 | 71,841 | 16 | 7 |
| Sediment delivery | 127,170 | 82,733 | 82,733 | 68,871 | 2 |
| Peak flow | 198,423 | 48,796 | 48,796 | 4 | 6 |

Sediment is especially sensitive to the original EBE precision. Only
13,862 of the 82,733 Rust sediment responses in this class moved in the
same direction as the input. The other 68,871 tied at 0.1 kg/m precision.

### Peak flow by scenario and parameter

| Scenario | Mutation | Eligible | Rust incongruent | Rust rate | Forest incongruent |
| --- | --- | ---: | ---: | ---: | ---: |
| Undisturbed | Cover ±0.01 | 43,066 | 37,186 | 86.35% | 37,187 |
| Burned | Cover ±0.01 | 52,440 | 9,376 | 17.88% | 9,375 |
| Undisturbed | Ksat ±1% | 47,179 | 890 | 1.89% | 889 |
| Burned | Ksat ±1% | 55,738 | 1,344 | 2.41% | 1,345 |

Cover accounted for 46,562 of the 48,796 incongruent peaks in both
models. For undisturbed cover changes, Rust classified 37,045 of 40,679
pairs with surface return in either run as incongruent (91.07%), versus
141 of 2,387 without return (5.91%). This association does not isolate
a cause. The median absolute change among all incongruent Rust peaks was
2.15% of the control. Only 356 of those peaks crossed the twofold guides.

[Detailed counts](incongruence.csv) include mutation direction, return
presence and the original control peak bins within the inclusive 0.5–2
ratio band. Each grouping is a separate view of the same pairs.
[Label disagreements](label-disagreements.csv) identify the 15 pairs
where the models assigned different binary labels. The six sign
reversals all change labels. Of 17 one-model ties, nine change labels
and eight pair a tie with a same-direction response.

## Before the defect campaign and port

[Historical sensitivity](historical-sensitivity.csv) compares each version's
own eligible events and the intersection with Rust on trial ID, year,
Julian day and OFE. The April baseline and the Forest revision pinned by
the first Rust commit each completed 1,368 new runs on the exact staged
inputs above. The ten H106 observer checks also passed for each.
The August and October rows use archived IRS event pairs for context.
Only runoff and peak metrics were extracted from those two archives.

| Forest revision or port | Incongruent peaks | Eligible | Rate | Beyond 5× |
| --- | ---: | ---: | ---: | ---: |
| 260430 source, `dac3c950` | 71,429 | 199,088 | 35.88% | 603 |
| Original August study | 71,421 | 199,086 | 35.87% | 604 |
| 261010 study | 51,590 | 200,984 | 25.67% | 209 |
| Pre-port Forest, `b96bfced2` | 50,423 | 201,460 | 25.03% | 221 |
| Current Forest, `23918d27f` | 48,796 | 198,423 | 24.59% | 187 |
| Rust, `c1cb58f` | 48,796 | 198,423 | 24.59% | 187 |

On the 191,787 peak pairs eligible in both April and Rust, incongruence
fell from 36.82% to 24.26%. Most of the aggregate improvement was already
present before the port. Undisturbed cover remains an exception. Across
41,336 common pairs, 3,474 became incongruent and 2,484 became inverse.
Sediment also warrants separate evaluation. Excluding exact EBE ties,
the share of same-direction responses rose from 14.39% in April to
23.78% in Rust. No comparison here measures accuracy against observations.

For the two new historical runs, use the same Forest build script and
observer patch with each revision's `src` tree (also `fpm-src` for
`b96bfced2`). Feed each staged hill deck to the observer in a fresh
directory. Apply the same event and EBE filters as above, retaining
the original trial IDs. The August and October input snapshots agree
on all hillslope deck files and hydrology sidecars. The August archive
omits three channel-only files. The optional historical table is separate
from the current-model replay checks.

## What differed

The overview plots each mutation's change from its own control in Forest
against the same change in Rust. Units are physical, with symmetric
inverse hyperbolic sine axes to show small changes around zero.
[Response differences](responses.csv) distinguish these changes from
[direct comparisons](parity.csv) of one model run with its counterpart.

| Quantity | Largest direct event gap | Largest gap in mutation response | Opposite signs | Tie in just one model |
| --- | ---: | ---: | ---: | ---: |
| Runoff (mm) | 0.123084 | 0.123080 | 4 | 7 |
| Delivery (kg/m, EBE) | 0.1 | 0.1 | 0 | 5 |
| Peak (mm/h) | 0.026255 | 0.033082 | 2 | 5 |

- **Burned P78, 4 April 2006, cover −0.01.** Forest runoff rose from
  3.632922 to 3.648702 mm. Rust fell from 3.632918 to 3.525618 mm.
  The mutated runs entered the day with 89.90 and 89.89682 mm of
  profile water respectively and received 44.5 mm rain. Neither had
  surface return. Closing water was 122.84 and 122.95762 mm. The
  finer sediment comparison gave 0.617 versus 0.597150 kg/m.
  The [cover follow-up](../20261214_topanga_cover/package.md#burned-hill-78)
  traced this to Rust rainfall disaggregation and verified the fix in
  `2c8435c`. The original numbers above remain tied to this study.
- **Undisturbed P114, 3 January 1995, cover −0.01.** The largest peak
  response gap came from a Forest decrease of 0.002600 mm/h and a Rust
  increase of 0.030483 mm/h on controls near 71 mm/h. The largest direct
  peak gap was on burned P31 on 15 December 1987 with Ksat increased 1%.
  Forest gave 8.081291 mm/h and Rust gave 8.107546 mm/h.
- Only ten event deliveries differed at printed EBE precision, each
  by one 0.1 kg/m digit. The largest finer difference was 0.019850 kg/m
  at P78, comparing native ELEMENT (0.001 kg/m) with unrounded Rust.

[Direction changes and ties](directions.csv) and [largest event differences](largest.csv)
retain the scenario, hill, mutation, OFE, year, Julian day and values.
[Case results](case-results.csv) give full-period runoff and sediment sums
and maximum peaks for each history. Sums across cases in the parity table
are arithmetic checks across repeated histories, not watershed yields.

## Design and checks

The frozen Topanga design from the [Forest 261010 study, Figures 1–3](https://github.com/wepp-in-the-woods/wepp-forest/blob/23918d27f54dde8e45ee55b244080f1091fec517/docs/release-notes/wepp_261010/validation.tex)
uses 140 single-OFE hills in each of the burned and undisturbed scenarios.
Each model ran 280 controls, 560 first-horizon Ksat changes (×0.99 or
×1.01) and 528 paired initial interrill and rill cover changes (±0.01).
The 32 excluded cover trials would have required clipping. We preserved
the original exclusions, climate, hourly water balance, roughness,
V7778 and V9002 soils, management and sidecars except the designated
change. Every case ran the full 1980–2024 history. Channel routing was
outside this hillslope study.

The release figures use each model on both axes. We reused the Forest
renderer and filters with fresh observations. Counts therefore describe
the current revisions. The historical 261010 study had 966 twofold peak
responses among 200,984 eligible pairs. This comparison does not isolate
the intervening changes.

An event requires positive runoff or peak at the end of IRS. Join on
scenario, hill, OFE, calendar year and Julian day for each trial.
The [outer join](presence.csv) retained 227,294 matched control and
mutant events, 302 control-only and 298 mutant-only, in both models.
No absent event was assigned zero. Runoff requires a control of at
least 0.01 mm and peak requires at least 0.36 mm/h. Each requires a
positive mutated value. Delivery requires both values positive after
matching Forest EBE's one decimal place. Another 548 were positive
only in the control and 580 only in the mutation. Outside the guides
means a ratio below 0.5 or above 2, and below 0.2 or above 5.
Off-scale points count. Return-flow flags agreed on every eligible pair.

The two observers recorded 2,967,492 matching IRS dates including
zero-flow calls. Maximum differences between the native observer and
the printed ELEMENT report were 0.000509 mm and 0.000504 mm/h or less.
On all ten Hill 106 runs, daily Rust output and all seven native files
matched their respective uninstrumented builds byte for byte. Additional
checks on the controls and largest discrepancies at P78, P114 and P31
also matched. Observers only modify scratch builds.

## Reproduce

Run `bash docs/work-packages/20261214_topanga_mutations/run.sh` from the
Rust repository with GNU Fortran, Cargo, NumPy, pandas, PyArrow and
Matplotlib. [The script](run.sh) pins Rust
`c1cb58f64d9c6dba202cb24634e812a22786279c` and Forest
`23918d27f54dde8e45ee55b244080f1091fec517`. It checks the ten CSV files
against this package. Set `FOREST_REPO`, `PYTHON`, `WORK_ROOT`, `JOBS` or
`CENSUS` to override the local paths and parallelism. Allow about 15 GB.

The required external archive is
`/workdir/hand-to-mouth-fixed-census-20261006-v2`. [Staging](replay.py)
checks the frozen plan and input manifest, copies only input files from
the archived trial directories and verifies the combined input digest.
The scratch workspace retains `events.parquet` and `pairs.parquet`.
In these files q and ret are meters, peak is m/s and sed is kg/m.
The CSV tables use the units in their metric names.
