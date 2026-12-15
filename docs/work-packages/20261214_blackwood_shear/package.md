# Blackwood channel critical shear by area and stream order

**Completed. Retain uniform 19 Pa as the reference.** All eight
downstream increases in critical shear reduced sediment between storms.
Every gradient also reduced the load in each of the two largest floods
and put 8 of 17 later events within ±50% of observed load, down from
10 at uniform 19 Pa. These tests evaluate a spatial proxy for armoring.
They cannot establish the distribution of bed material in the field.

![Blackwood validation. Downstream gradients reduced loads more on days without runoff than during the two largest floods. All gradients scored eight events within range.](shear.png)

## How much did placing the higher threshold downstream help?

The [comparisons](contrasts.csv) use the same 2,464 days from 1 January
1986 to 29 September 1992. The first three model rows have the same
reach-length-weighted mean critical shear of 19 Pa. The last four rows
pair each 19–50 Pa gradient with a uniform threshold at its own mean.

| Critical shear | Between storms¹ | Two floods² | Events within ±50% | All-day mass bias |
| --- | ---: | ---: | ---: | ---: |
| Observed suspended load | 177 t | 5,228 t | — | — |
| Uniform 19 Pa | 1,463 t | 473 t | 10/17 | +7.4% |
| Area, 14.1–44.6 Pa | 951 t | 446 t | 8/17 | −11.7% |
| Order, 13.8–43.5 Pa | 953 t | 445 t | 8/17 | −12.0% |
| Area, 19–50 Pa | 684 t | 435 t | 8/17 | −21.4% |
| Uniform 24.22 Pa | 1,074 t | 458 t | 8/17 | −5.5% |
| Order, 19–50 Pa | 665 t | 433 t | 8/17 | −22.5% |
| Uniform 24.67 Pa | 1,046 t | 457 t | 8/17 | −6.4% |

¹ The 1,729 days outside the fixed event windows without hillslope
surface runoff. WEPP reports total outlet export. USGS 10336660 measures
suspended load. All masses are metric tonnes without area adjustment.

² The observed windows of 13–22 February and 6–11 March 1986.

Increasing shear with corrected upstream area from 19 to 50 Pa reduced
between-storm export **36.3%** relative to uniform 24.22 Pa. The two
floods lost **5.2%**. The corresponding reductions by order were 36.4%
and 5.3%. Placement mattered. Choosing between order and area made
little difference to this outcome.

The area gradient from 14.1 to 44.6 Pa won on the 19 training events
from 1982–85 with 6 hits, compared with 5 for every other trial.
Its one extra hit came on 12 March 1983 when simulated mass fell from
155.4% to 148.9% of observed. Its median absolute log ratio worsened
from 1.035 to 1.090. On validation it reduced between-storm export by
35.0% and the two floods by 5.6% relative to uniform 19 Pa. The flood
deficit was already 91% with uniform shear.

The [event records](events.csv) show the same validation changes across
all gradients. The 9 April 1989 event entered the band. Events starting
21 April 1986, 6 May 1991 and 22 May 1991 fell below it. Nine of the
17 predictions were low and none was high. These dates were examined
in earlier studies and excluded from the training ranking.

## Implications for calibration

The earlier [erodibility trials](../20261214_blackwood_erodibility/package.md)
give a useful comparison. At nearly the same between-storm export
(664–684 t), reducing K tenfold across the upstream-area range yielded
5 hits and 421 t in the floods. The 19–50 Pa area gradient retained
8 hits and 435 t. Both left between-storm export far above observations.

**Next action.** Check the February and March 1986 water and hillslope
sediment supply before selecting another channel rule. The
[corrected-width budget](../20261214_blackwood_widths/sources.csv) at
19 Pa shows 384 t of hillslope input, 89 t of channel detachment and
zero deposition during those floods. Increasing the detachment
threshold alone cannot supply the missing flood mass in these trials.

## Design and checks

* Rust `20c1661b8a0c6e6513a010e713e9131e36616aa5` reused all 586
  hillslope histories from the [corrected Bieger workspace](../20261214_blackwood_widths/package.md).
  The frozen hydrology uses Kcb 0.65, quarter bedrock conductivity,
  a 0 °C rain–snow threshold and 0.04/day groundwater recession.
  All runs include 1980–81 warm-up and continue through December 1992.
* The [306 reach assignments](coefficients.csv) use normalized Strahler
  order or log upstream area, each scaled from zero to one. Multiply
  that coordinate by 0.25, 0.5 or 1 and raise 10 to the result. Rescale
  by the length-weighted mean to give 19 Pa. These sensitivity contrasts
  span a quarter, half and full decade. The strongest exceed the prior
  10–50 Pa uniform grid. The two additional gradients use 19 × (50/19)^x
  where x is the normalized coordinate.
  Their matched controls use the exact length-weighted means.
* [Routing](route.py) changes only critical shear in paired channel
  records in `pw0.chn` and V7778 `pw0.sol` in scratch. K remains 1e-6
  everywhere. All 11 Rust runs had identical channel water reports and
  matching daily volumes and peaks. Uniform outlet output reproduced
  the prior file byte for byte. Native parity was checked for the uniform
  baseline in the previous study. The spatial variants were Rust only.
* [Scores](scores.csv) give full-history totals, maximum daily changes
  versus uniform 19 Pa, and training and validation metrics. For the
  training winner, the largest daily change was on 18 June 1982, from
  206,607 to 200,664 kg at outlet element 892. The [daily table](daily.csv)
  stores kg at 12 significant digits. [Checks](check.py) reconstruct
  coefficients, 396 event predictions and matched comparisons.
* From the Rust checkout, run
  `bash docs/work-packages/20261214_blackwood_shear/run.sh /path/to/width-workspace`
  using the previous runner's scratch workspace containing `rust/t19`.
  The script uses Cargo and the WEPPpy Python environment with NumPy,
  pandas and Matplotlib. All private trials live outside the source tree.
