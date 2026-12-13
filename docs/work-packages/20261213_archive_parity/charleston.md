# Charleston perennial heat recovery

**On hold at a confirmed Forest PTGRP defect.** The Rust equivalent
also reuses recovery days within a planting cycle. No model edits in
this investigation.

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
recovery on that event requires a paired replay. [Baseline maxima and
full-period sums](metrics.csv) for ID 1604 remain current after P93.
WAT reports snow to 0.01 mm and runoff in scientific notation with
seven decimal places. ELEMENT prints peak to 0.001 mm/h.

## Reproduce the first incorrect restart

From the Rust repository root, point FOREST at a Forest checkout.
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

Next, reset the count on each new heat episode in both implementations.
Check a fresh planting, consecutive hot days, isolated repeat heat,
equality at the threshold and independent OFEs. Preserve the first
hot day's existing growth policy. Verify the full histories before
attributing any later peak change.
