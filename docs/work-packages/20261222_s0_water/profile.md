# What made 485 expensive

Only 485 missed the water-only gate in the [baseline](b0/scores.csv).
Its 5.803 s median had to fall by about 2.042 s against a 3.761 s
budget. It took 7,805,301 accepted steps over 16 years, including
159,286 CFL subdivisions. At 15 strips per OFE that is 117,079,515
strip visits. The six-year 1143 took 3,159,776 steps at 29 strips,
including 462,705 CFL subdivisions. Even with more subdivisions it
visited fewer strips and had a larger native denominator.

| Water-only profile | 485 | 1143 |
|---|---:|---:|
| Native time available at 4×, s | 3.761 | 8.839 |
| Baseline water time, s | 5.803 | 5.129 |
| End-to-end ns per strip visit | 49.6 | 56.0 |
| Exclusive hourly block including inlined wave | 56.89% | 50.72% |
| Exclusive ponding step | 22.72% | 20.44% |
| Ponded depth and log1p symbols | 7.89% | 19.82% |
| Water pass append | 2.07% | 1.41% |
| Zero soil room after percolation | 98,155,434 | 38,891,131 |
| Positive mobile water on entry | 36,670,061 | 39,592,038 |
| Intake records | 1,711,709 | 801,670 |
| Positive direct departures | 2,090,964 | 1,329,581 |
| Arrivals splitting a reporting interval | 40,781 | 398,072 |
| Reserved water history over all OFE-days, bytes | 175,036,416 | 99,872,032 |
| Driver allocation and reallocation calls | 1,308,732 | 567,982 |

The clean cycle samples on [485](b0/perf-485.txt) and
[1143](b0/perf-1143.txt) lost no samples. End-to-end time per visit
includes startup, all other model work and output. The separate
[instrumented runs](b0/cost.txt) put wave plus observer at 6.47 of
7.92 driver seconds on 485 and 5.60 of 6.48 on 1143. Hourly soil
callbacks took 0.106 and 0.115 s. Geometry and delivery bins took
0.057 and 0.027 s, and state encoding plus pass append took 0.262
and 0.147 s. These nested times include instrumentation. Memory copies
took 1.32% and 0.66% of clean sampled cycles. File calls used
[5.25 ms](b0/io-485.txt) and [1.78 ms](b0/io-1143.txt) of traced
system time, excluding serialization and storage latency. The large
cost was repeated partitioning and routing, with little opportunity
from removing writes.

## Two exact reductions

The [shared wave loop](../../../src/continuous/wave.rs) checks soil
room **after** restoring percolation. Both changes follow from the
[existing update](../../../src/event/ponding.rs) with entry exactly
zero. Neither changes the integration step or the strip count.

1. When the strip starts without moving water and local water fits
   in depression storage, entry, spill, capture and discharge are zero.
   Overwrite the strip and mixing records with zeros. Keep a wetting
   front through intercepted rain or an incoming transfer, and retire
   it on an empty dry gap. The arrival remains in the receiving strip.
   This covered 61,752,934 visits on 485. The [first trial](b1/scores.csv)
   reduced the median to 4.473 s. A 4.50× score still failed.
2. Where local water fills storage, capture is zero. Route the local
   surplus plus the original moving water through the same face
   integral and mixing logic. This covered another 34,932,831 visits
   on 485. The [second trial](b2/scores.csv) took 3.802 s, or 32.5 ns
   per visit. Its paired ratio was 3.90×. On 1143 the two counts
   were 176,992 and 38,714,070. Water time fell to 4.420 s.

[Follow-up counters](b2/cost.txt) preserved all physical work counts,
reserved bytes and allocation counts. The exclusive ponding share on
485 dropped from 22.72% through [13.19%](b1/perf-485.txt) to
[7.61%](b2/perf-485.txt). Positive room and partial capture still use
the original solve. The new tests exercise both sides of capacity,
stale mixing, partial capture, front reset and a one-face arrival.
