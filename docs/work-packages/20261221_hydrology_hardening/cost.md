# H04 · Allocation and replay

Compare one 20 m change at a time on the five decks in manifest order.
All 30 scored pair comparisons of HBP, Parquet and applicable chemistry
ledgers were byte identical. After each change the affected library tests
passed, including midnight dissolved and attached replay.

| Median within-round wall ratio | 1 | 925 | 1641 | 1617 | 1660 |
|---|---:|---:|---:|---:|---:|
| [Reusable scratch / H03](buffers.csv) | 0.974 | 0.837 | 0.949 | 0.889 | 0.965 |
| [Contiguous / reusable](storage.csv) | 0.997 | 1.009 | 1.010 | 0.960 | 0.984 |

Keep both. The second change alone gives little timing separation on
three decks. It removes two boxes per tracked step and 32 bytes of
pointers and lengths per retained record. [Whole-process counts](allocations.csv)
compare A04 to both changes together. On 1617 allocation and reallocation
calls fell from 1,703,508 to 427,026 and maximum daily logical payload
from 330,328 to 242,232 bytes. Capacity and allocator overhead are
excluded from payload. Both builds retained 206,662 steps and visited
7,378 source records. The shared iterator exposes immutable slices to
each consumer. Avoid streaming across the day boundary. Erosion needs
post-growth parameters and width updates, chemistry needs its completed
source exchange and reports replay the accepted steps again.

Clean exclusive cycle samples on 1617 at H03 attributed 4.27%, 3.41%
and 3.17% to _int_free, malloc and _int_malloc. After both changes
Wave::advance_observed accounted for 12.65%, Timed::coupled 7.79%,
wq::transport::mobile 6.66% and hbp::Writer::append 4.62%. These short
profiles guide investigation only. Use the clean wall pairs for cost.

On 1617 and 1660 respectively, complete runs took 0.459 and 0.453 s
versus [common runs](common.csv) of 0.242 and 0.237 s. Timers inside
Simulation::advance measured 0.156 and 0.151 s including 0.080 and
0.068 s in species CSV formatting and buffered writes after validation.
The remainder of that block, 0.077 and 0.082 s, includes reactions,
routing, balance checks and key construction. Initialization, final flush,
recording mixing and additional consumer products fall outside this timer.
Do not infer chemistry cost from subtracting a single pair of clean runs.
Keep the actual ledger and independent species and carrier checks.

## H05 · Empty advances

At 20 m before scheduling, 503,469 of 1,261,318 advances on 925 had
gross rain but zero net water on a completely inactive surface. This
also occurred 323,431 times on 1617. Preserve every source minute,
arrival split, report row and soil posting. Only suppress the empty
wave calculation after opening and settling, with no intake at that
instant and no room recovery rate. Recheck after each intake. Inspect
the full Ponding state, including the infiltration front. No flow
threshold is involved.

[Isolated pairs](scheduling.csv) gave 1.005, 0.859, 1.005, 0.954 and
0.953 in manifest order. Keep the change. All 15 scored product sets
matched and all 28 wave and hourly tests passed. The added test uses
a return at 3,599 s, room opening at 3,600 s and two hours of intercepted
rain. Dry static retention alone accounted for at most 10,399 advances
on these decks at 20 m. Leave it alone. Recession, active front, retained
solute and changing room require actual updates.
