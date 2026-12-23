# S5 · Coupled Wave-1 cost and fidelity

**Measured in scratch · 22 December 2026.** Proceed to S6. The five
development histories took a median **1.23× native** with sediment,
chemistry and all requested products. **485 at 10.91×** is the sole
miss against the provisional 8× per-history budget. **1143 at 5.16×**
needs a separate compatibility check on two reported times of
concentration. Production continues to use transient sediment.

[Methods and replay](methods.md) · [Runtime requirements](../../requirements/distributed-hydrology-performance.md#coupled-development) · [S4 candidate](../20261222_s4_transfers/package.md)

## Complete histories

Each row gives median wall seconds per executable and the median and
range of three within-round ratios. S0 water is historical context.
Native runs hourly Forest with its own sediment and requested products.
The two P11 decks include additional chemistry work in Rust.

| Deck | Native s | S5 s | S5 / native | Pair range | [S0 water](../20261222_s0_water/final/scores.csv) / native |
|---|---:|---:|---:|---:|---:|
| 1 | 0.834 | 0.874 | 1.08× | 1.04–1.16 | 0.98× |
| 925 | 1.024 | 1.049 | 1.01× | 0.94–1.06 | 0.95× |
| 1641 | 0.853 | 1.018 | 1.23× | 1.15–1.27 | 0.89× |
| 1617 | 0.153 | 0.669 | 4.39× | 3.82–4.88 | 1.41× |
| 1660 | 0.144 | 0.601 | 4.15× | 4.14–4.47 | 1.36× |
| 459 | 0.753 | 1.742 | 2.25× | 2.23–2.33 | 1.29× |
| 485 | 0.977 | 10.658 | **10.91×** | 10.89–11.22 | 3.92× |
| 1143 | 2.325 | 12.036 | **5.16×** | 5.14–5.18 | 2.00× |

| Group | Median | p95 | Worst pair | S5 / native summed seconds | Ratio of sums |
|---|---:|---:|---:|---:|---:|
| Development | 1.23× | 4.39× | 4.88× | 12.837 / 9.057 | 1.42× |
| All eight | 3.20× | 10.91× | 11.22× | 85.927 / 21.205 | 4.05× |

All [64 runs](raw.csv) completed, including warm-ups. Measured CPU
times summed to 85.794 s for Rust and 20.948 s for native. Maximum
reported resident sizes were 57,628 and 95,020 KiB. Both long histories
had less than 0.01 s between CPU and wall time in each measured Rust run.
[Deck scores](scores.csv) and [group scores](groups.csv) retain full precision.

## Consumer checks

The [eight replays](consumers.csv) cover 25,934 simulated days. The
accepted water steps, daily states, management and counters matched
[S0](../20261222_s0_water/verified.csv). All 624,086 interval solves
reproduced the [S4](../20261222_s4_transfers/checks.csv) mineral,
class supply, source and bed traces. Those independent budget checks
had maximum relative errors of 2.04 × 10⁻¹³ for water and 2.78 × 10⁻¹⁵
for sediment. S0's binary32 precision caveat still applies.

The instrumented and clean builds agreed byte for byte on
[all 92 files](products.csv). The timed runs reproduced them too.
Against transient sediment, 48 files stayed identical, including water,
soil and peak reports. The remaining 44 reflect mineral and chemical
outputs, their reporting checksums and the two timing changes below.

The production pass reader decoded 25,986 records including padding
and 1,403 surface events. Water volumes, peaks, durations, hourly
and ten-minute water series matched exactly. Every positive class
arrival had water. Maximum absolute discrepancies against the S4
ledger were 2.28 × 10⁻¹² kg per ten-minute class and 7.28 × 10⁻¹² kg
per hourly total.

The largest change against transient sediment was on 1143,
2022/005, from 93.669 to 105.789 t. Full-history export went from
3,205.369 to 3,493.861 t, with 328.185 t in summed absolute daily
differences. On 485 it went from 2.395 to 1.040 **grams**. These
repeat S4. The [daily extremes and totals](consumers.csv) use kg.
Native is the timing denominator. These comparisons do not establish
field accuracy.

### P11

The [paired chemistry experiment](p11.csv) kept sediment active in
both runs. All shared products matched exactly. Chemistry and its
requested output added a [median paired](increments.csv) 0.175 s
on 1617 and 0.178 s on 1660. WQ routines accounted for approximately
22% and 24% of [sampled cycles](stacks.csv).

Across 19,728 daily OFE and species records the largest independently
reconstructed residuals were 4.66 × 10⁻¹⁵ kg locally, 1.63 × 10⁻¹⁹ kg
on a link and 7.64 × 10⁻¹⁵ kg over a history. All six [species
budgets](chemistry.csv) ended without pending mass. The six reported
daily nitrogen and phosphorus means matched the reconstructed means
exactly. Attached phosphorus export changed from 0.287 to 0.278 g
on 1617 and from 0.403 to 0.416 g on 1660.

### Time of concentration on 1143

| Date | Runoff m³ | Transient h | S5 h | Transient OFE 3 deposition kg |
|---|---:|---:|---:|---:|
| 2020/014 | 9.504751 | 0.677579 | 0.567298 | 0.002935 |
| 2024/129 | 8.293445 | 0.338668 | 0.283547 | 1.513 × 10⁻¹²¹ |

On each date OFE 3 exported no sediment and had no direct outflow.
In the transient calculation local detachment settled on the first
date and a tiny opening stock settled on the second. With zero
reporting shear, any mineral activity keeps the [OFE boundary](../../../src/continuous/erosion/timed.rs#L976)
present. The [driver](../../../src/continuous/driver.rs#L2436) then
includes its entire friction contribution. S5 had no such activity.
The [independent calculation](friction.csv) predicts the observed
0.837243 ratio on both days from friction alone. [Alpha](timing_fields.csv)
moves with time of concentration.

The [watershed timing report](../../../src/channel.rs#L1539) can
select a different controlling path. This field does not drive the
channel water solve. S5 checked the passes through the downstream
reader. It did not replay a connected network. No mineral cutoff or
frozen visibility mask was applied.

## Handoff

Use **≤2× development median and ≤8× per history** as provisional
coupled engineering targets for S6. These were set after measurement.
Keep the independent S0 water limits. Using median native seconds
for planning, 485 needs about **2.84 s less** per history, a 26.7%
reduction. All three pairs miss by a wide margin.

Start with repeated work in the Wave-1 station calculation on 485
and 1143. Station trials including EROD accounted for 38.4% and
40.4% of sampled cycles. EROD alone accounted for 28.1% and 30.8%.
Test an exact change first. Preserve WEPP relationships, S4's pulse,
station and class supply cases, and all S5 products. Recheck all eight
histories. Treat the hydraulic eligibility of a zero-shear OFE as a
separate compatibility decision before promotion. Exercise both dates
and a controlling-path comparison. A06, the full archive, H2637,
P181 and the 240-control suite remain held.
