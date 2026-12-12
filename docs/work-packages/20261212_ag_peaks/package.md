# Future tillage changes earlier peaks

## Repair verification

Forest [work package and verified remote merge](https://github.com/wepp-in-the-woods/wepp-forest/blob/48e50aa5b3c6bd3d17d820ca565e981163bf1a7a/docs/work-packages/20261212_applied_roughness/package.md)
at `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`.

Forest repair `18496d942314d9b706a05dca544cde0d607141cc` uses the
surface reference initialized in INFILE and updated by SOIL. Both
day 8 inputs now produce 10.4256134 friction, 7.664048 mm runoff and
2.35313272 mm/h peak. The complete paired decks agree through day 134
and respond to actual tillage afterward.

Rust review at `05e01f01756d82a2d17f8097b5ac5d6b711a36e2` confirmed
that the daily operation filter selects the current date. SoilState
retains the initialized or blended roughness, and event::equivalent_friction
uses that reference. The added tests cover the same FRCFAC operands,
including 50% disturbance, the state after two passes and both full
fallow schedules. No production Rust change was needed for FRCFAC.
All 254 Rust tests and all 25 management and harvest replays passed.

Rust `de79fcafd9ad502530622ee2016a1612a205705e` compares SLOSS AVSOLE,
the Forest total profile export including contour side discharge.
On day 314 the contour sends zero sediment downslope and exports
0.00225985562 kg/m to the side. Multiplication by the 894 m field
width gives 2.020 kg at LOSS report precision. Rust gives
0.00225985304 kg/m. The earlier OFELOD comparison below omitted
that side discharge. The checker now reads the SLOSS trace and
checks the annual mass against LOSS on all 25 schedules and enforces
0.01 mm/h for every paired event.

| Updated metric | Forest | Rust |
| --- | ---: | ---: |
| Runoff sum (mm) | 750.32734784 | 750.328773379 |
| Maximum peak (mm/h) | 3.73480415 | 3.7332318 |
| Total profile export sum (kg/m) | 0.2048486558 | 0.204761605005 |

All 213 active peak dates and 10 sediment export dates agree.
Peak MAE is 0.00004741646 mm/h. Across 19,349 daily keys the largest
absolute differences are on OFE 1 of corn/soybean/wheat/alfalfa.

| Quantity | Tillage | Year/day | Forest | Rust |
| --- | --- | --- | ---: | ---: |
| Runoff (mm) | conservation | 4/358 | 4.299807 | 4.2965117 |
| Peak (mm/h) | conventional | 7/317 | 0.651714325 | 0.64897275 |
| Export (kg/m) | conventional | 6/41 | 0.118108362 | 0.11802423708 |

## Parent defect and historical comparison

Forest `e6d4b98c07380bd4a0a38ddfdb334e7363912447` consumes a future
operation in `src/frcfac.for` lines 164–180. At year start CONTIN calls
NEWTIL, which sets INDXY to the next operation. SOIL waits for MDATE
before applying that operation. FRCFAC uses RRO from that cursor for
a disturbing operation even when its date is in the future.

The first affected runoff in `fallow tilled` occurs on OFE 1, year 1,
day 8 with 11.900002 mm of melt. The first scheduled operation is day
135. Current and initial random roughness are both 0.020 m. Only the
FCSTACDP implement roughness changes between the two complete runs.

| Future RRO (m) | Forest equivalent friction | Forest runoff (mm) | Forest peak (mm/h) |
| --- | ---: | ---: | ---: |
| 0.015 (original) | 7.91222000 | 7.685762 | 2.36375546 |
| 0.020 | 10.4256134 | 7.664048 | 2.35313272 |

A future operation cannot affect the present surface. Using the entering
0.020 m reference in both cases gives friction 10.4256134. Rust uses the
applied roughness and gives 7.664048 mm and 2.3531322 mm/h in both cases.
Its entire daily CSV through day 134 is identical. The direct driver
isolates NEWTIL and FRCFAC with the same day 8 surface. The full replay
tests the first change independently. Both tests fail on Forest.

## Historical Rust repairs and replay against the Forest parent

Rust `d12deb711265169ae9451b0f6992b753851873ca` on
`2ff0e9b7a682d0e5a277e6842f78fd20e66d07ad` preserves STMGET temperature
history across the wheat to alfalfa transition. The year 3 day 193 five-day
mean high is 33.1 °C, above the 32 °C limit. Day 195 canopy fraction
returns from 0.04679638 to 0.03440458. On day 278 PTGRP calls INITGR
after freeze. The established stand resumes above emergence with
30.1 + 11.55 = 41.65 degree days. The next canopy fraction is
0.00221521. Conservation tillage year 6 day 41 peak falls from 3.7231789
to 2.0845444 mm/h against 2.08432746 in Forest.

Contour routing now uses characteristics for melt and computes the peak
from excess before recession infiltration. Recession still reduces exported
volume and effective duration. The nine contour misses cleared. On day
314 the peak is 0.60993105 vs Forest 0.609931231 mm/h.

All 253 workspace tests, 25 harvest checks and contour checks passed.
The replay uses soil 7778, mukey 68497, station 454338, hourly balance
and the staged sidecars. The 19,349 daily keys include 213 runoff events
in both models. WAT reports runoff with about seven significant digits.
The trace prints default REAL peaks and sediment before ELEMENT rounds
to three decimals. Rust reports round-trip CSV values. Totals sum the
schedule outputs without weighting. Peak rates are compared by event.

| Quantity | Forest | Rust |
| --- | ---: | ---: |
| Total runoff (mm) | 750.53962062 | 750.328773379 |
| Maximum peak (mm/h) | 3.73471665 | 3.7332318 |
| Historical OFELOD vs total export (kg/m) | 0.202553550184 | 0.204761605005 |

Mean absolute peak error fell from 0.031694 to 0.003360 mm/h.
Eight events exceed 0.01 mm/h, down from 51. The largest gap is
conventional corn/soybean/wheat/alfalfa year 3 day 361 at 2.29264975
vs 2.5514886 mm/h. The largest runoff difference is SprWht,WntrWht,Grbz_AS
year 1 day 22 at 4.608154 vs 4.5796733 mm. All are OFE 1.
The historical comparison used OFELOD for fallow tilled 0.5% contours year 1
day 314, where Forest gives zero and Rust gives 0.00225985304 kg/m.
The apparent extra export day disappears when comparing AVSOLE. The updated script reports 0.204813406034 kg/m on the Forest parent.

## Reproduce the parent failure from the Rust repository in Bash

For a passing run, substitute Forest repair `18496d942` for the archive revision below. Use a fresh scratch directory. The first block ends with the expected
friction assertion on the affected revision. Run the second block in
the same shell for the full suite and expected day 8 assertion.

```bash
pkg=$PWD/docs/work-packages/20261212_ag_peaks
ag=$PWD/docs/work-packages/20261211_agricultural_management
d=$(mktemp -d)
git -C ../wepp-forest archive e6d4b98c07380bd4a0a38ddfdb334e7363912447 src fpm-src | tar -x -C "$d"
(cd "$d" && gfortran -cpp -Isrc -fno-align-commons -mcmodel=large -no-pie \
  "$pkg/future.for" src/{newtil,frcfac,wepp_observe}.for -o probe && ./probe)
```

```bash
patch -d "$d" -p1 --fuzz=0 < "$pkg/trace.diff"
make -C "$d/src" clean
make -C "$d/src" -j4 wepp_hill
cargo test --workspace --locked
cargo build --release --locked
python3 "$ag/replay.py" "$d/ag" --check-harvest
python3 "$ag/check_contour.py" "$d/ag"
python3 "$pkg/check.py" "$d/src/wepp_hill" target/release/wepp-forest-rs "$d/ag" "$d/compare"
```
