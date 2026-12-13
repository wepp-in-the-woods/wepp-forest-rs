# Charleston perennial heat recovery

**Corrected and replayed in both models.** Forest merged
[`a18d67db0`](https://github.com/wepp-in-the-woods/wepp-forest/commit/a18d67db0b561fe61ea03df2c2393e4594fc100f)
on its default branch. The [Forest work package](https://github.com/wepp-in-the-woods/wepp-forest/blob/a18d67db0b561fe61ea03df2c2393e4594fc100f/docs/work-packages/20261213_perennial_heat/package.md)
contains the parent failure, a PTGRP and GROW probe, traces and a
script to replay all 16 years. Rust `08ef89ad24407e6219d35319599fc4bda669e38a`
resets recovery on every new exceedance. Rust already cleared both
fields on planting. Forest now does too. The first hot day still
allows growth. Five consecutive qualifying days must follow it.

## Regression and full histories

The matched Rust test failed on 2/232 with 2028.85 instead of
2008.10 °C·day. It isolates the heat increment before emergence and
checks repeated and interrupted heat, equality, restart and replanting.
With original weather, both models hold at 2008.10 through day 236
and reach 2030.70 on day 237. On 3/188 both hold at 1186.75. On
3/342 both finish at 3313.65, below the senescence threshold.
On 3/344 OFE 2 snow is now 66.68 versus 66.67971 mm and runoff
14.00064 versus 14.000642 mm. Scratch traces reproduced the release
daily output.

On 4/136 OFE 3 now carries 0.003324559 mm in Forest and 0.003324561 mm
in Rust. The last flowing plane changed in Forest. The shared effective
duration fell from 0.391 to 0.025 h. OFE 1 runoff stayed at 14.03177
and 14.031773 mm. Peaks are now 551.554 and 551.5531 mm/h.

| Maximum daily gap over all 17,532 OFE-days, ID 1604 | Before | After | New OFE, year/day |
|---|---:|---:|---|
| Runoff (mm) | 2.1220747 | 0.000007 | 2, 5/78 |
| Snow water (mm) | 4.735877 | 0.005 | 2, 7/28 |
| Peak (mm/h) | 515.6941 | 0.20409376 | 1, 5/55 |
| Sediment leaving (kg/m) | 1.695728902 | 0.000499372 | 2, 8/56 |

The remaining peak on 5/55 is 0.408 versus 0.20390624 mm/h.
On Charleston ID 1497 the maximum peak gap fell from 28.07011 to
0.02676 mm/h and runoff from 0.54267744 to 0.000006 mm.

## Archive effects and reproduction

Both full passes returned the [original statuses](status.csv), with
1,672 comparable histories and 12,576,520 OFE-days. Forest WAT,
ELEMENT and Rust daily files changed on the same 53 IDs. For current
maxima, dates, values and period sums, start with [metrics.csv](metrics.csv),
replace rows by (id, field) from [rain_impact.csv](rain_impact.csv)
and then [heat_impact.csv](heat_impact.csv). This reproduces every
row of the corrected comparison.

| Daily gap | Decks improved | Decks worse | Above 1 before | Above 1 after |
|---|---:|---:|---:|---:|
| Runoff (mm) | 24 | 6 | 14 | 11 |
| Peak (mm/h) | 20 | 7 | 21 | 8 |
| Sediment leaving (kg/m) | 18 | 3 | 7 | 1 |

The largest increases in runoff and peak gaps were on alfalfa with
cuttings (ID 1, OFE 1). Runoff went from 0.00056978 to 0.0428195 mm
(4/34, 6.59759 versus 6.6404095). Peak went from 0.00079121 to
0.13068001 mm/h (4/14, zero versus 0.13068001). Keep these differences
open. The separate five-year grazing controls in the Forest package
exercise full thaw and residual ice under the corrected canopy history.

Follow the [build and replay recipe](package.md#reproduce) twice,
keeping WEPP-WQ at `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Use
Forest `2164f164084994b1a5220bb27908662ccdfea247` and Rust
`1473a5ae5ea7ae91f42e32fbbcde2fe0c84d133a` in the parent directory.
Use Forest source `9fd25574523a6b8059bf4204218b4fe1ef5e854d` and the
Rust correction above in the fixed directory. The merge has the same
production source. Replace the baseline metrics comparison with
the commands below. Formatting, five Charleston tests and all 350
workspace tests passed.

```bash
cargo test --locked --lib charleston
pkg=docs/work-packages/20261213_archive_parity
python3 -B "$pkg/rain_impact.py" "$parent/archive" "$fixed/archive" >"$fixed/changed.csv"
cmp "$pkg/heat_impact.csv" "$fixed/changed.csv"
```

## Original diagnosis on the parents

Use [archive 1604](../../../diagnostics/hillslopes/roads/roads-deposition-charleston_phi_minus_two/p1.run)
with Forest `2164f164084994b1a5220bb27908662ccdfea247` and Rust
`a5687748e062c7216ad9a6944fd0f67872894b08`. Run all 16 years from day
one. This hourly Charleston road deck has three OFEs, soil V9002,
KSFLAG 0, management 97.3 and a −2 °C rain/snow threshold. The FILL
and FOREST perennials on OFEs 2 and 3 are planted on day 121 with
a 32 °C upper limit, no cutting or grazing, and senescence date 258.

## Independent check

[PTGRP lines 183–188](https://github.com/wepp-in-the-woods/wepp-forest/blob/2164f164084994b1a5220bb27908662ccdfea247/src/ptgrp.for#L183-L188)
define ICOUNT as consecutive recovery days since exceeding the upper
limit. Five qualifying days must pass before growth resumes. The
routine compares the running five-day mean of daily maxima with the
crop limit using strict greater-than. A new exceedance invalidates all
earlier recovery days.

[PTGRP lines 410–456](https://github.com/wepp-in-the-woods/wepp-forest/blob/2164f164084994b1a5220bb27908662ccdfea247/src/ptgrp.for#L410-L456)
set IBURN on the first hot day. ICOUNT only resets if the next call
is also hot. A single hot day following recovery can therefore leave
ICOUNT at five. The next eligible day clears IBURN and runs GROW.

| Year/day, OFE 2 | Mean high °C | Entering IBURN | Entering ICOUNT | Observed result |
|---|---:|---:|---:|---|
| 1/239 | 29.14 | 1 | 5 | Normal resumption after days 234–238 |
| 2/199 | 32.50 | 0 | 5 | New episode retains old count |
| 2/200 | 32.02 | 1 | 5 | Continued heat resets count to zero |
| 2/206 | 28.72 | 1 | 5 | Normal resumption after days 201–205 |
| 2/231 | 32.08 | 0 | 5 | New episode retains old count |
| 2/232 | 31.70 | 1 | 5 | First incorrect restart after just one qualifying day |
| 3/187 | 32.68 | 0 | 5 | First hot day in the new planting |
| 3/188 | 32.00 | 1 | 5 | First incorrect restart where the models differ |

On 2/232 the correct count after the call is one with growth still
suspended. Instead both implementations increase SUMGDD from 2008.10
to 2028.85 °C·day. The 20.75 increment follows directly from
(16.2 + 29.3) / 2 − 2. That agreement masks the defect.
[Rust Perennial::step](../../../src/continuous/perennial.rs) clears
recovery at planting, but retains it on the next isolated hot day
within the season. Forest carries it through planting too.

## First numerical divergence and downstream evidence

On 3/188 both enter with 1186.75 °C·day. Forest advances to 1210.05
and Rust holds at 1186.75. Forest adds 103.4 °C·day over days 188–192
while Rust waits. By 3/342 the shared season length is 4018.65 °C·day.
Forest exceeds the 0.85 senescence fraction at 3417.04956, while Rust
has 3313.6497. On 3/343 the canopy covers entering MELT are 0.995670
and 0.999. On 3/344 hour 20, OFE 2 releases 0.660052 and 0.570041 mm
respectively. Daily snow water is 66.58 versus 66.67971 mm, and runoff
is 14.00853 versus 14.000642 mm.

The later OFE 1 peak on 4/136 remains 35.859 versus 551.5531 mm/h
with daily runoff 14.03177 versus 14.031773 mm. The impact of correcting
recovery on that event is measured above. [Baseline maxima and
full-period sums](metrics.csv) for ID 1604 remain current after P93.
WAT reports snow to 0.01 mm and runoff in scientific notation with
seven decimal places. ELEMENT prints peak to 0.001 mm/h.

## Reproduce the first incorrect restart

From Rust revision 1473a5a, point FOREST at a Forest checkout.
The commands instrument a temporary copy and run the production routines.
PTIN prints year, Julian day, plane, mean maximum, limit, IBURN, ICOUNT
and entering heat. PTOUT prints the flags and XITFLG after the heat
branch. GR prints updated heat, season length and canopy at GROW.

```bash
set -eu
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
work=$(mktemp -d)
git -C "$FOREST" archive 2164f164084994b1a5220bb27908662ccdfea247 src fpm-src | tar -xC "$work"
python3 -B tools/stage_hillslope.py roads/roads-deposition-charleston_phi_minus_two/p1.run "$work/deck"
(
    cd "$work/src"
    sed -i '/^            if (iburn(iplane).eq.0) then/i\            write(6,*) "PTIN",year,sdate,iplane,tmxavg,\n     1       tmpmax(itype(nowcrp,iplane)),iburn(iplane),\n     2       icount(iplane),sumgdd(iplane)' ptgrp.for
    sed -i '/^c           \*\*\* M3 ENDIF \*\*\*/a\            write(6,*) "PTOUT",year,sdate,iplane,iburn(iplane),\n     1        icount(iplane),xitflg' ptgrp.for
    sed -i '/^        if (fphu.gt.1.0) fphu = 1.0/a\        write(6,*) "GR",year,sdate,iplane,sumgdd(iplane),\n     1 gddmax(itype(nowcrp,iplane)),fphu,cancov(iplane)' grow.for
    make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes
)
cargo build --release --locked
rust=$PWD/target/release/wepp-forest-rs
cd "$work/deck/runs"
touch wepp_observe.on
"$work/src/wepp_hill" <p1.run >../forest.log
grep 'WEPP COMPLETED HILLSLOPE' ../forest.log
grep -E '^ (PTIN|PTOUT|GR) +(2 +23[12]|3 +18[78]) +2 ' ../forest.log
"$rust" run p1.run --trace 3 344 >../rust.csv 2>../rust.log
grep '^2,3,344,' ../rust.csv
awk '$1==2 && $2==344 && $3==3' ../output/H1.wat.dat
```
