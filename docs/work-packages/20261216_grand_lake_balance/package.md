# Grand Lake channel water balance

**16 December 2026 · Corrected in source.** See the [paired results](#coordinated-correction) for the [1.0.0 native build finding](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/8f6832b600089b1ef973796433a1f9b40bd965a8/docs/work-packages/20261215_release_builds/package.md#cross-platform-results)
on the one-channel example. The input to each routing interval must equal the
volume delivered by the hillslope plus the channel contribution, with each
upstream reach supplying its own accepted outlet integral exactly once.
For MC4, check that input against the change in numerical storage and
the integral of accepted discharge.

## Reproduction

From this branch, run the following with Cargo, Python 3.10+ and GNU Fortran.

```sh
PATH=/usr/bin:/bin:$PATH bash docs/work-packages/20261216_grand_lake_balance/replay.sh /workdir/wepp-forest parent
PATH=/usr/bin:/bin:$PATH bash docs/work-packages/20261216_grand_lake_balance/replay.sh /workdir/wepp-forest corrected
```

The [parent replay](replay.sh) exports Rust `8081723bd0cc3d4eaf98ca98a608f50990d6e8fa`
and Forest `c44393b5c0fe3bf0611a3c47cc3ef63e411d16ef` to scratch.
These are the Rust and Forest default branches immediately before the
respective fixes. The original candidate investigation used Rust
`8f6832b600089b1ef973796433a1f9b40bd965a8` on the release branch.
Generate H1 from the original
[hourly hillslope](../../../examples/run-files/p1.run.toml), then route
[the watershed](../../../examples/run-files/pw0.run.toml) from initialization.
Synthetic year 1 has 365 days. Hill 1 has one OFE, soil 9003 with KSFLAG 0.
Element 2 is a single parabolic channel, soil 7778 with KSFLAG 1, length
894 m, width 0.7 m, gradient 0.03 and Manning n 0.04. Keep the supplied
climate, PMET, management and snow settings, default exchange, no groundwater
file, paired hourly HBP 2.1, point sampling and 600 s MC4. No overrides.

The script observes the same pass in a scratch Rust build. It compares the
daily budgets, bed records and 52,560 interval records byte for byte with
the uninstrumented run. [The native driver](route.for) supplies the same
surface, subsurface, hourly, channel-local and loss operands directly to
production WSHCHR each day. Only hours 1 and 2 have surface runoff in
this history. [The comparison](check.py) checks that restriction, matches
dates and elements and restores binary32 from round-trip text.
This isolates routing from weather, WATBAL and sediment feedback.

## Disposition

**Parent revisions.** The first mismatch is at
the handoff from hourly volume to MC4 discharge. Forest
[CHRQIN](https://github.com/wepp-in-the-woods/wepp-forest/blob/c44393b5c0fe3bf0611a3c47cc3ef63e411d16ef/src/chrqin.for#L95-L113)
and Rust [Hill::distribute](../../../src/channel.rs) give each of
six intervals the hour's mean rate. On the first day they also seed
sample zero with the first rate. Forest
[WSHCHR](https://github.com/wepp-in-the-woods/wepp-forest/blob/c44393b5c0fe3bf0611a3c47cc3ef63e411d16ef/src/wshchr.for#L584-L644)
and Rust [Reach::route_network](../../../src/channel.rs)
use consecutive head samples as endpoints. This reuses part of the
preceding interval's water whenever the rate falls. A rising rate has
the opposite effect. The daily balance compares that routed volume
with the original physical supply.

### First failing input

Synthetic year 1, Julian day 1, hill 1 at the head of element 2.
The 80 mm, 1.30 h storm gives 3,398.627686 m³ admitted surface runoff.
The first two hourly weights in m³ are 3,352.211914 and 46.415894
after binary32 conversion. Normalize by their sum and multiply by the
admitted volume. All other hours are dry. Add 154.246964 m³ subsurface
uniformly over the day. Channel-local water is 46.852024 m³ and loss is
2.428223 m³. Their net side rate stays constant on day 1. Opening storage
is 556.378235 m³ under the first-day steady initialization.

The first six head samples after initialization equal the opening
0.9329552054 m³/s. Sample 7 falls to 0.0146785695 m³/s and sample 13
falls to 0.0017852657 m³/s. The independent supply is the current
interval mean times 600 s. Rearranging the fixed-coefficient MC4
recurrence with cell storage K[XI + (1−X)O] gives a head contribution
of 300 s times the sum of the two adjacent rates.

| Day 1 head interval | Supplied (m³) | Used by MC4 (m³) | Excess (m³) |
| --- | ---: | ---: | ---: |
| 01:00–01:10 | 8.807142 | 284.290132 | 275.482991 |
| 02:00–02:10 | 1.071159 | 4.939151 | 3.867991 |

### Independent check and measured impact

For an array q of interval means with opening sample q₀, subtracting
the trapezoidal integral from the sum of the 144 interval volumes gives
300 s × (q₁₄₄ − q₀). Apply that identity separately to the head and
the net side contribution in point mode. After day 1 each opening
sample is the prior closing value. Thus the daily errors telescope
over the year, leaving the wet initial and dry final boundaries.
The prediction uses no outlet data or storage adjustment.

| Quantity | Year 1 day 1 (m³) | Full year (m³) |
| --- | ---: | ---: |
| Physical input less accepted outflow, storage change and loss | −279.350586 | −280.040218 |
| Predicted from source endpoints | −279.350982 | −280.040811 |
| Measured minus predicted | +0.000396 | +0.000593 |
| Accepted outflow | 4,353.637207 | 9,328.806521 |

Day 1 has the largest absolute residual and the largest absolute
prediction error. Closing storage is 79.390190 m³ that day. The small
remainder includes finite-precision routing and reporting. Each daily
opening store, closing store, outflow and balance matched native Forest
exactly at binary32 precision over all 365 days. Maximum absolute daily
differences and full-period differences were zero. The table sums
recovered binary32 outlet values in binary64. The candidate's
9,328.806304 m³ sums printed decimal CSV values instead. The budget
reports the residual at full precision. The text water report rounds
to 0.01 m³.

This result establishes excess input to the recurrence. Storage and
outflow both respond to the supplied hydrograph, so subtracting the
residual from outlet volume would not establish a corrected discharge.
The [Forest routing contract](https://github.com/wepp-in-the-woods/wepp-forest/blob/c44393b5c0fe3bf0611a3c47cc3ef63e411d16ef/docs/contracts/physical-water-routing-contract.md#source-reconstruction)
distinguishes interval volume from solver samples. The pinned
[openWEPP hourly kernel](https://github.com/rogerlew/openWEPP/blob/ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2/crates/openwepp-watershed-orchestrator/src/lib_mod/kernel/hourly.rs#L224-L278)
projects hourly totals to lateral intervals. That placement differs from
Grand Lake's head inlet.

## Coordinated correction

Rust `8b8394d64922f45aceca0958a6a85fd90fe54da7` and
[Forest `f8152d728`](https://github.com/wepp-in-the-woods/wepp-forest/commit/f8152d728b2c05fd659055947f714ffb56d82e28)
use the current interval mean for the local hourly head supply H.
The required change in volume is Δt(Hᵢ − Hᵢ₋₁)/2. Multiplying by
the MC4 volume coefficient 2c₀ gives the first cell correction
Δt c₀(Hᵢ − Hᵢ₋₁). Save H separately before adding tributaries. Upstream
outlets retain their shared midnight endpoint and trapezoidal integral.
The numerical storage law, steady initialization and accepted outlet
calculation are unchanged. The paired hourly side source uses its
current mean, including local water and losses. Active legacy side
hydrographs retain their sampling rule. Hourly pass metadata persists
through dry dates for slow water. The Rust sediment calculation uses
the same head and side means as routing.

### Same inputs

The corrected replay uses the two source revisions above. The native
[reader](read_hourly.f90) consumes the Rust pass and checks the hourly
profile on all dates. Prescribe the Rust channel-local runoff and losses
to WSHCHR. Every opening rate, all 52,560 outlet endpoints and all 365
daily opening stores, closing stores, volumes and residuals agree exactly
at binary32 precision. Annual differences and maximum absolute daily
differences are zero. Solving the raw cell balance independently gives
8.807128 and 1.071159 m³ at the two falling steps. Each day closes
within one binary32 epsilon per interval at the scale of the flows and
stocks. The bound is used only for verification.

| Measure | Parent | Corrected |
| --- | ---: | ---: |
| Largest daily residual by magnitude, day 1 (m³) | −279.350586 | +0.000458 |
| Annual residual (m³) | −280.040218 | +0.000574 |
| Day 1 outlet (m³) | 4353.637207 | 4074.286133 |
| Day 1 closing store (m³) | 79.390190 | 79.390236 |
| Annual outlet from binary32 daily volumes (m³) | 9328.806521 | 9048.814939 |
| Annual outlet from decimal water_events.csv (m³) | 9328.806304 | 9048.814914 |
| Largest change in daily peak, day 7 (m³/s) | 0.0033668124 | 0.0033192555 |
| Annual peak (m³/s) | 0.93346936 | 0.93346936 |
| Rust outlet sediment, day 1 and whole year (kg) | 6442.894192 | 6449.896180 |

The largest outlet volume change occurs on day 1. Hillslope sediment
remains 16324.685988 kg. Both revisions flag a negative raw MC4
ordinate on day 1 before the existing outlet acceptance step. The
sediment comparison measures the Rust
response to changed routing. It does not establish native sediment parity.

### Independent runs

Run the [native full example](https://github.com/wepp-in-the-woods/wepp-forest/tree/75d31795e07b82c3b991dbe50c8bbc3a792fe76f/docs/work-packages/20261216_grand_lake_mc4)
with the same example inputs. From a clean Rust checkout at the corrected
revision, set `native` to the output directory passed to its `full.sh`.

```sh
cargo build --release --locked
bin=$PWD/target/release/wepp-forest-rs
work=$(mktemp -d)
git archive HEAD examples tests/fixtures/channel-runon | tar -x -C "$work"
deck=$work/examples/run-files
"$bin" hillslopes "$deck/output" "$deck/p1.run.toml"
sed 's/format = "parquet"/format = "text"/' "$deck/pw0.run.toml" > "$deck/text.toml"
"$bin" watershed "$deck/text.toml" "$deck/text" --threads 1
python3 docs/work-packages/20261216_grand_lake_balance/compare_full.py \
    "$native/runs/chanwb.out" "$deck/text/chanwb.out"
```

At 0.01 m³ precision both models report zero daily residual throughout
the corrected year. The printed inflows sum to 8661.29 m³ in each.
Printed outlets sum to 9328.78 m³ before repair and 9048.84 m³ after.
These sums use rounded daily values. The fully coupled models differ
in the following fields after repair.

| Day | Quantity (m³) | Forest | Rust |
| ---: | --- | ---: | ---: |
| 3 | Transmission loss / outlet | 1.51 / 302.38 | 1.46 / 302.43 |
| 4 | Transmission loss / outlet | 15.06 / 298.89 | 15.10 / 298.86 |
| 6 | Transmission loss / outlet | 6.18 / 282.69 | 6.20 / 282.67 |
| 239 | Closing storage | 68.58 | 68.57 |

Annual printed losses are 100.14 and 100.15 m³ respectively. The same
three loss differences occur on the parents, with day 3 outlets of
302.14 and 302.19 m³. The day 239 printed difference is new.

### Verification and follow-up

Both new Rust regressions failed on the parent. The head budget and
last-hour pulse with tributary tests now pass for both sides and the
head. The locked workspace suite passed 457 tests with three external
cases ignored. Both replays used release builds and compared the three
sediment and storage diagnostics byte for byte before and after adding
scratch observations. The native routine passed all eight focused tests.

Trace day 3 transmission loss starting with the entering channel soil
stocks and forcing. Recheck the day 239 rounding difference with equal
upstream states. Candidate 261215 still contains the original error.
Release review stays with the [build package](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/8f6832b600089b1ef973796433a1f9b40bd965a8/docs/work-packages/20261215_release_builds/package.md).
