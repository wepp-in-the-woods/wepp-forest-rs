# S4 manual replay

[Results and handoff](package.md) · [S3 controls](../20261222_s3_reduction/methods.md) ·
[Conservation requirements](../../requirements/distributed-hydrology-performance.md#conservation)

## Experiment

Both builds archive Rust `02bfc2614df30de8e396e14efe0fe835b3063621`
and reuse the S3 diagnostic. The original transient calculation
continues to drive state, chemistry and reports. The [first build](trial.py)
traces S3 and the proposed clock with the existing ENRICH branch.
The [second build](ledger.py) repeats both. Only the proposed clock uses
the positive-load blend. Only the diagnostic copies contain these changes.

[Clock selection](clock.rs) uses accepted minute water on all OFEs,
including the dry ones. The first column reproduces the S3 outlet
rule. In the second column, when a single OFE has both wet and dry
minutes, look backward and forward along each uninterrupted run of
positive direct discharge. Count up to the duration of one hourly
soil exchange. If the run is shorter than an hour, use one minute on
every OFE for the current hour. Otherwise keep the S3 choice. Exactly
60 wet minutes do not qualify. Only today's data are available. An
incomplete run touching midnight can qualify on the visible part
alone. The rule can overresolve the end of a longer run.

[Shift tests](shift.rs) use the first hour of day 2686 on 1641.
After replaying the preceding history, pad this hour with zeros and
translate the forcing and accepted crossings together by 0 through
59 minutes. Keep soil, geometry, widths and water fixed. Test a
two-hour window with its join at 01:00, then repeat the same intervals
at 23:00 and 00:00 with the actual midnight ledger exchange. This
isolates the receiving code from clock choice and soil updates. The
forced pairs cover each ordered change among 1, 5 and 60 minutes.
A separate one-minute control uses the same shifts. The [readback](phase.py)
compares both halves of each pair, including the five class masses,
source keys, end packets, detachment, deposition and peak shear.
It uses S2's polynomial maximum for each segment. In the phase table,
the first and second duration columns identify the actual direction
for a forced pair. The adaptive columns identify S3 (`outlet`) and
S4 (`span`). Crossing mass sums both internal links and can include
the same material twice.

## Mineral accounts

The existing Wave-1 kernel derives from openWEPP `ce22bcd2`.
Forest `b96bfced`, src/enrich.for lines 183–191, blends surviving,
rill and interrill material only above a dimensionless load of 10⁻⁵.
The reason for that cutoff is unknown. At a positive load it can
retain the previous fractions despite a new local contribution.
The candidate applies the same weighted average at all positive
loads. Zero stays guarded. The capacity, selectivity, shear,
detachment and settling equations are unchanged. The two boundary
tests compile the actual clock and blend methods from this study.

The [source ledger](origins.rs) follows generating OFE and simulation
day, as required for P11. Each ENRICH deposition interval has entry
and exit loads and class fractions. Add interrill mass from theta
and length, and rill mass from the positive increase beyond that
contribution on the preceding detachment reach. Use the recorded
ENRICH class shares at the lower end to withdraw surviving grains
from each source in proportion to its share of that class. Place
the remainder in the receiver's cumulative bed. At a dry outlet
theta is zero and there is no wet ENRICH partition. Use station
increases for local generation and deposit the whole supply. Dry
outlet class allocation therefore has no surviving flux to infer.
No remobilization, recovery or extra suspended store is introduced.
Only packets in transit connect adjacent intervals.

The [independent checks](check.py) reconstruct supply in normalized
coordinates before converting to kg. For a wet deposition region,
the scalar sink is the entry load minus the exit load plus the
interrill input across that region. Compare this with the sum of
class deposits and compare the latter with the increment of the
committed bed. Keep SLOSS station differences separately. Spatial
averaging can hide simultaneous input and deposition. Station net
loss and the mineral accounts must agree on export. Check all
arrivals against the recorded start minute, donor duration and
water split, including the generating day across midnight. Reconcile
every source's local inputs, deposits and exports and its full
history of generation, final sinks and hill delivery.

Use S3's binary64 summation bound, gamma(n) = n u / (1 − n u),
u = 2⁻⁵³. Keep 12 operations per split and merge, three for the
stock increment check, and the S2 allowance of 4 per station
interval plus 8 per class. For the source ledger add 8 per class
per deposition region for mixing, multiplication, division and
withdrawal. Allow this arithmetic through every OFE on the path.
The bound for differences of nearly equal loads includes the
incoming and outgoing operands. Sum local allowances by origin.
For each week, focal event and history also check the five classes
and their sum independently at hill scale. Use the net change in
transit, generation, bed additions and export. Compare both the
absolute bound and the 10⁻⁷ relative target. Count zero weeks in
checks.csv and omit their empty rows in balances.csv.

## Reproduce

Use the project Python environment, cached Cargo dependencies and
the local deck archive. Run from the repository root. Keep the
two scratch directories separate. The traced concurrent runs do
not measure coupled performance.

```bash
set -eo pipefail
p=.venv/bin/python
s=docs/work-packages/20261222_s4_transfers
a=docs/work-packages/20261221_hydrology_architecture
w=$(mktemp -d)
"$p" -B "$a/plan.py" | diff -u "$a/cases.csv" -
cargo build --release --locked --offline
"$p" -B "$s/trial.py" "$w/control"
"$p" -B "$s/ledger.py" "$w/verified"
"$p" -B "$s/boundaries.py" "$w/verified"
"$p" -B "$s/check.py" "$w/verified" "$w/control"
for f in "$s"/*.csv; do cmp "$f" "$w/verified/${f##*/}"; done
"$p" -B "$s/view.py" "$w/verified" | cmp "$s/compare.html" -
```

On forest with rustc 1.92.0, the two executable SHA-256 values were
`8109ca96c6a9e90a0e86d42a793431d1b54e9ddd0ab0a17d87e2c4714929a9b4`
and `f043cea90f3cc274365c7c3d0f643a48644f94c2065a9c4a165c0ebbe104d766`.
Scratch paths are embedded in the binaries.
