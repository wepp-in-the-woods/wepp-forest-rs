# Hill 548 after bounding the infiltration increment

1 January 2027 · Blackwood 1980–2025 · [Work package](../../package.md) · [Five hills](five.md) · [Earlier release profile](profile548.md) · [Tolerance decision](ks.md)

**See the [discharge solver comparison](discharge.md) for the follow-up.** The original [bounded Green–Ampt increment](intake.md) now serves as the scratch baseline. The ten-minute surface calculation and hourly erosion schedule are unchanged. Median CPU was **36.57 s on G2 and 13.52 s on the rectangle**. G2 cost 2.70 times as much. The 1.50 target allows 20.28 s at this rectangular cost. Any shared change needs to save 16.29 G2 seconds plus 1.50 times its rectangular savings to reach the target on this pair.

## Where the time went

| Calculation | G2 CPU s | Rectangular CPU s | Additional G2 seconds |
| --- | ---: | ---: | ---: |
| Kinematic routing | 8.84 | 1.97 | 6.87 |
| Erosion and sediment | 7.85 | 2.98 | 4.87 |
| D6 drainage and soil | 6.21 | 2.87 | 3.34 |
| Other and unresolved | 4.47 | 1.41 | 3.06 |
| Weather, snow and frost | 3.49 | 1.71 | 1.79 |
| Strip intake and retention, including infiltration | 3.13 | 0.91 | 2.22 |
| Pass output and compression | 2.45 | 1.56 | 0.89 |
| System | 0.13 | 0.10 | 0.03 |
| **Measured total** | **36.57** | **13.52** | **23.05** |

[CPU estimates](bounded/budget.csv) include the range across the three sample sets. [Routine groups](bounded/detail.csv) and [leaf symbols](bounded/leaves.csv) provide the finer breakdown. The earlier release used a separate inverse and a different machine load. This table includes the bounded increment in strip intake.

## Hydraulic work

The [discharge solver](../../../../../src/continuous/wave.rs) splits mobile supply S between remaining depth h and discharge by solving h + k h^(3/2) = S. Its Newton loop alone accounted for **6.27 s on G2 and 1.05 s on the rectangle**. The estimated 5.22 s difference is 23% of the total gap. Even a free loop on both profiles would leave a ratio near 2.43.

| Count | G2 | Rectangle |
| --- | ---: | ---: |
| Strip visits | 144,479,305 | 60,553,556 |
| Positive mobile supplies after intake | 51,415,170 | 9,306,804 |
| Discharge iterations | 328,674,171 | 54,326,955 |
| Mean iterations per positive supply | 6.39 | 5.84 |
| Maximum iterations | 8 | 8 |
| Hourly Wave-1 solves | 626,274 | 232,796 |

The mapped solver processed 5.52 times as many positive supplies. Iterations per solve increased by 9.5%. The largest source of work is how often mobile water crosses a strip. The iteration counts show no runaway solves. [Element counts](bounded/elements.csv) put 58.0% of G2 iterations on OFEs 2–4 and another 36.1% on 8–9. OFE 9 alone used 76.36 million iterations.

Discharge exceeded remaining storage on 96.6% of positive G2 solves, accounting for 97.9% of iterations. The solver currently starts from the whole supply. Test a tighter initial estimate in scratch for this common case. Keep the complementary calculation of outflow and storage, nonnegative stocks and the recession tail. Check the cost of the estimate itself against iterations saved, then compare flood timing, annual water, class delivery and paired CPU. Retain the planned bounded-increment checks on 547, 549, 350 and 581.

## Sediment work

Of the 626,274 mapped Wave-1 calls, 610,046 (97.4%) had no positive incoming or outgoing load and no positive detachment, deposition or splash. The corresponding fraction was 99.1% on the rectangle. In 347,440 mapped calls, incoming water had no direct outlet flow and none of those sediment terms was positive. These are observed outcomes. An early exit would need to establish those conditions before solving while preserving hydraulic boundary state. No timing saving is inferred from the count alone.

[Call counts](bounded/sediment.csv) group OFE-hours by positive incoming water, direct discharge, incoming load, exported load, local mass exchange and station count. In the element table, `mobile` counts strip visits with positive supply after intake, `out_gt_storage` counts the subset where outflow exceeds retained mobile water, and `no_mass` uses the sediment test above.

## Measurement and verification

The executable matches the original bounded candidate from the [conductivity study](ks.md), SHA-256 `b58ff4dfd98e88f29fed09dc4378de788bccabe1846a50ce1b95d23298290e97`. The candidate was built from model code at `8fdb895a` with the [bounded increment](../speed/increment.rs) in a scratch tree. The production executable is unchanged.

Twelve complete processes ran simultaneously on separate physical cores of one Xeon E5-2697 v2 socket. Each used one worker and the same [frozen inputs](../speed/decks.json) and outputs as its earlier profile. [Three plain and three instrumented runs per geometry](bounded/timings.csv) gave plain median wall times of 36.73 and 14.05 s and maximum plain RSS of 87.41 and 68.63 MiB. GNU time supplied user plus system CPU seconds. The G2 plain range was 36.55–36.70 CPU s and the rectangular range 13.47–13.55 s.

Linux perf sampled user CPU at 397, 499 and 601 Hz with 8 KiB DWARF stacks. We discarded a first panel after perf reported lost chunks. A larger recording buffer captured 54,713 G2 and 19,976 rectangular stacks with no reported loss. Each sample goes to the closest recognized routine starting from the leaf. Multiply the pooled share by user seconds from the median CPU run and account for system time separately. Repeat by sample set for the ranges. Some copies, allocation and inlined driver work remain unresolved. The inlined Newton loop uses instruction offsets [0x460, 0x49f) within Wave::interval on this exact binary. Instruction attribution is approximate.

A separate scratch build counted work without supplying timings. Every retained run, including the two counter runs, reproduced the prior candidate's ten output files per geometry byte for byte and the same five balance logs for all 16,802 days. The archive `/home/workdir/scratch/blackwood-548-bounded.pJlU2UKd/bounded-profile.tar.gz` holds scripts, assembly, sampled stacks, counts and logs. From a fresh extraction on the study host run

```sh
bash reproduce.sh /home/workdir/wepp-forest-rs /home/workdir/scratch/blackwood-548-ks.5Y2fYUwN /home/workdir/scratch/blackwood-548-intake.nLkHzZds
```
