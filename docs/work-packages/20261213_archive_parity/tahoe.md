# Tahoe return-flow peaks

## Why the durations differed

In [CONTIN](https://github.com/wepp-in-the-woods/wepp-forest/blob/a18d67db0b561fe61ea03df2c2393e4594fc100f/src/contin.for#L974-L994),
weather anywhere on the hillslope can activate IRS. Each plane may
then supply water from below the surface, including one with no local
rain or melt. For a return-only profile,
[IRS](https://github.com/wepp-in-the-woods/wepp-forest/blob/a18d67db0b561fe61ea03df2c2393e4594fc100f/src/irs.for#L598-L635)
uses the longer of the local rain interval and connected upstream
excess duration. With neither, it assigns 86,400 seconds. The last
flowing OFE sets the effective duration for the connected group.

Rust `267c92584970b495d7f809876e69bbb35c96b315` also tested for
local weather before including hourly return in the peak calculation.
This discarded a dry OFE's return profile and could shorten or lengthen
the event. Preserve the profile wherever return exceeds the IRS
threshold of 1e-6 m on the equivalent plane. The hillslope-wide
weather check still suppresses peak output on days without an event.
Single hourly planes keep their separate MIXPEAK treatment.

## Three full histories

The [P43](../../../diagnostics/hillslopes/watchlist/p43/p43.run),
[P45](../../../diagnostics/hillslopes/watchlist/p45/p45.run) and
[P49](../../../diagnostics/hillslopes/watchlist/p49/p49.run) inputs
have 11, 12 and 13 OFEs respectively. Each uses 100 years of Tahoe
weather, V9002, KSFLAG 0, management 98.4, hourly balance, the
archived sidecars and no chemistry. Each replay starts at year 1.

| ID | OFE | Year/day | Forest Q (mm) | Rust Q (mm) | Forest peak (mm/h) | Old Rust | Corrected Rust |
|---|---:|---|---:|---:|---:|---:|---:|
| 1636 | 11 | 28/80 | 6.775452 | 6.7796817 | 6.775 | 0.28248674 | 6.7796817 |
| 1637 | 12 | 22/76 | 7.166495 | 7.166495 | 3.583 | 0.29860398 | 3.5832477 |
| 1638 | 12 | 6/129 | 6.110605 | 6.110603 | 0.255 | 6.110603 | 0.25460848 |

* P43 enters with 221.96 versus 221.95792 mm snow water on OFE 11.
  OFEs 8 and 9 receive only 0.0233 mm liquid over one hour. OFEs
  10 and 11 are dry locally. The one-hour profile reaches both.
* P45 enters with 331.69 versus 331.6942 mm soil water and 87.25
  versus 87.252884 mm snow water on OFE 12. OFE 11 receives 0.863 mm
  of melt over two hours. OFE 12 gets no local liquid. Both models
  have the same runoff. Dividing 7.166495 mm by two hours independently
  gives 3.5832475 mm/h. The parent used 24 hours.
* P49 has zero snow and 329.60 versus 329.60492 mm soil water entering
  OFE 12. OFEs 11 and 12 supply return without local precipitation.
  Their 24-hour duration exceeds the hour of melt on OFE 13. Losing
  that upstream duration inflated the peak on OFE 12 by a factor of 24.

The [focused regression](../../../src/continuous/forcing.rs)
supplies measured equivalent-plane operands to the production peak solve.
On P45, surplus 1.37523389 m across 3.90833235 m with alpha 0.334139079
and 7,200 seconds gives a peak of 0.000191004714 m/s in IRS. This
equivalent depth differs from the reported depth over the full contributing
length. Before the fix the test returned a zero-duration profile. It now
also checks P49, the exact threshold and the single-plane dry case.

## Verified impact

Rust `37566506d93fd1b52296857a445d164c6a3e62bb` passed formatting
and 351 workspace tests. Two full passes used Forest
`a18d67db0b561fe61ea03df2c2393e4594fc100f` and WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Completion status
matched on all 1,674 controls. Of 12,576,520 paired OFE-days, only
1,095 peak values changed, across 22 histories. Every other Rust
daily field and all compared native files matched byte for byte.
The maximum peak gap fell on 20 decks and was unchanged on two.

Of the changed values, 1,069 moved closer to printed Forest peaks.
The largest increase in absolute error was 0.000218223 mm/h on
P49 OFE 10, 78/121. Both 0.018271545 and 0.017510232 round to
Forest's 0.018 mm/h. [Replacement rows](return_impact.csv) preserve
all field maxima, dates, values and period sums after the correction.
Peak sums serve as diagnostic checksums. Forest prints to 0.001 mm/h.

| ID | Previous maximum gap (mm/h) | New maximum | OFE, year/day | Forest | Rust |
|---|---:|---:|---|---:|---:|
| 1636 | 6.492513 | 0.145129 | 10, 38/338 | 1.813 | 1.958129 |
| 1637 | 3.284396 | 0.007051 | 10, 69/348 | 0.012 | 0.004949 |
| 1638 | 5.855603 | 0.001707 | 13, 41/28 | 0.596 | 0.597707 |
| 1604 | 0.204094 | 0.007800 | 1, 9/143 | 294.802 | 294.7942 |

Charleston 1604 on 5/55 now gives 0.40781248 versus 0.408 mm/h.
P43's remaining peak maximum occurs on the day of its largest runoff
gap, 1.813381 versus 1.9581288 mm.

## Reproduce

Use the [archive recipe](package.md#reproduce) with the revisions
above. Set parent and fixed to independent scratch directories.
Run the two passes from their respective Rust checkouts. Replace
the baseline metrics comparison with the following commands from
the current tree. FOREST points to the Forest clone.

```bash
cargo test --locked --lib tahoe_return_flow
pkg=docs/work-packages/20261213_archive_parity
python3 -B "$pkg/rain_impact.py" "$parent/archive" "$fixed/archive" >"$fixed/return.csv"
cmp "$pkg/return_impact.csv" "$fixed/return.csv"
work=$(mktemp -d)
git -C "$FOREST" archive a18d67db0b561fe61ea03df2c2393e4594fc100f src fpm-src | tar -xC "$work"
patch -d "$work" --fuzz=0 -p1 <"$pkg/tahoe_trace.diff"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran
(cd "$work/src" && make clean && make -j12 wepp && make -j12 wepp_hill && make prepare_watershed_includes)
for case in '1636 43 28 80' '1637 45 22 76' '1638 49 6 129'; do
    set -- $case
    python3 -B tools/stage_hillslope.py "watchlist/p$2/p$2.run" "$work/$1"
    (cd "$work/$1/runs" && "$work/src/wepp_hill" <"p$2.run" >../trace)
    awk -v y="$3" -v d="$4" '$1~/^(RETURN|DURATION|GROUP)$/ && $2==y && $3==d' "$work/$1/trace"
    for field in wat element; do
        cmp "$work/$1/output/H$2.$field.dat" "$fixed/archive/$1/forest/output/H$2.$field.dat"
    done
done
```

The [scratch trace](tahoe_trace.diff) prints year, Julian day and
OFE followed by the following quantities. RETURN gives runon flag,
surplus, local excess duration, rainfall span, prior excess duration
and equivalent runoff. DURATION gives the new return duration. GROUP
gives equivalent runoff, peak, effective duration, alpha and length.
Depths are in m, times in seconds and rates in m/s.
