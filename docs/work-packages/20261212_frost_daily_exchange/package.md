# Daily water balance receives stale frost stocks after the last active hour

**Confirmed Forest defect at `151095a40924a63493816d6b563c5cf98e4fe25e`.** WINTER runs the thermal frost routine only while its frost-depth, temperature or surface-ice criteria are met. FROSTN_HOUR calls FRWATC(0) to publish fine-cell stocks if the hour is 24 or the complete-thaw flag is set. When the last active hour is earlier and the thaw flag is clear, WINTER can return to the daily water balance with stale coarse-layer liquid and ice.

## First observed failing handoff

The larger-future-pasture alfalfa deck uses climate station 454338, soil version 7778 (mukey 68497), the original groundwater and management sidecars, and hourly water balance. Replay from January 1 of year 1. On OFE 1, year 5, day 4, frost runs at hours 1 through 8. The complete-thaw flag is zero on all eight calls. At hour 24 the fine cells contain 0.00165622 mm of ice, but the coarse frost fields still represent 0.44054713 mm. The two representations supplied to the next daily step must agree on liquid and ice separately.

| Profile stock at hour 24 (mm) | Fine cells | Coarse fields returned by WINTER | Coarse after same-input FRWATC(0) |
| --- | ---: | ---: | ---: |
| Liquid | 202.58954555 | 201.99800096 | 202.58954167 |
| Ice water equivalent | 0.00165622 | 0.44054713 | 0.00165622 |
| Total | 202.59120178 | 202.43854809 | 202.59119790 |

The independent fine-cell inventory sums liquid concentration times unfrozen cell thickness plus each NWFRZZ layer reserve, and sums SLSIC for ice. The coarse inventory sums SOILW and reconstructs ice from FRZW plus dry-point concentration times frozen thickness. The 0.15265369 mm total difference is a disagreement between stored representations. The same-input check calls production FRWATC(0) once at that handoff in a scratch executable. Its entering stocks match the baseline, its fine stocks stay identical at printed precision, and its two coarse values agree with the independent inventory to within 0.000005 mm.

## Reproduce

From the Rust checkout with Forest available at `../wepp-forest`, run in Bash. The earlier grazing trace supports the committed deck generator. The second patch instruments WINTER/FROSTN_HOUR and enables the one-event comparison. Both simulations run the preceding five-year history from the same files.

~~~bash
export PATH=/usr/bin:/bin:$PATH
rev=151095a40924a63493816d6b563c5cf98e4fe25e
ag=docs/work-packages/20261212_grazing_cycle_area
pkg=docs/work-packages/20261212_frost_daily_exchange
d=$(mktemp -d)
git -C ../wepp-forest archive "$rev" src fpm-src | tar -x -C "$d"
git -C ../wepp-forest show "$rev:$ag/trace.diff" | patch --fuzz=0 -d "$d" -p1
patch --fuzz=0 -d "$d" -p1 < "$pkg/trace.diff"
make -C "$d/src" clean && make -C "$d/src" -j4 wepp_hill
python3 "$pkg/replay.py" "$d/src/wepp_hill" "$d/decks"
~~~

The checker verifies the active hours, equal entering states and successful same-input exchange before exiting with “Year 5 day 4: WINTER returned stale coarse frost stocks”. The two native logs and WAT outputs remain in `decks/baseline` and `decks/exchange`.

## Runoff impact and Rust review

Over 1,826 matched OFE/year/day rows, baseline Forest runoff totals 43.6200579 mm. With only this one handoff published, the total is 44.0241639 mm. The largest daily change occurs on year 5, day 362, from 1.123749 to 1.432504 mm at WAT output precision. Baseline Rust at `f84b1d9ebcd857fc2fc8d2a8696874042a73f108` produces 0.9712831 mm that day and 43.61267945 mm over the full period. Publishing this handoff alone increases the day-362 gap. Before routing that event, baseline Forest returns conductivity 4.27230429e-9 m/s and suction 0.119550750 m; Rust reports 4.64785e-9 m/s and 0.119052365 m.

Rust calls `Frost::finish` after the hourly loop and aggregates the fine mesh when `ran_this_day` is true. Its call order already covers an early last active hour. On repair authorization, check the exact early-stop and inactive-day cases in both implementations, including days that already published at complete thaw or at hour 24.
