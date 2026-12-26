# N4 follow-up · A withdrawal disappears at the bottom of the frost mesh

26 December 2026 · [Hourly pack](../package.md) · [Original station results](../n4/README.md) · [First failures](../n4/failures.csv)

**The entire gain occurs at daily soil-to-frost transfer.** In all
12 failed distributed histories, multiplying the last unfilled
withdrawal by the OFE area reproduces the signed hillslope residual
with the opposite sign, inside the existing bound. The maximum
unexplained magnitude is 4.02 × 10⁻¹¹ m³. From completed ingress
through hourly updates and final publication, the range of recorded
fine-mesh water plus reserves and thaw storage is at most
1.39 × 10⁻¹⁶ m. Snowfall and hourly snowpack physics are outside
the failing operation.

[All checks](closure.csv) · [Layer balances](layers.csv) · [Captured profile](niwot.in)

## First failing day

Niwot 663, hillslope 2, OFE 1, 14 December 1980 (day 349),
`daily-D-both` from the [frozen runs](../n4/runs.csv). No precipitation,
−9.4 to 6.7 °C, area 98,980.6953125 m². The replay starts on January 1.
The stock passed into frost must equal the water in its fine cells
and reserves before the first hourly operation. A transfer cannot add
water or shift an unfunded withdrawal into a different soil layer.

* In layer 3, available water decreased from 0.323429217 to
  0.310712232 mm in the daily balance. The layer is unfrozen under
  a frozen surface. Its first of ten cells contains nearly all the
  available liquid. All ten cells are below field capacity.
* [Rust ingress](../../../../src/continuous/frost.rs#L177) distributes
  the 0.012716985 mm withdrawal uniformly per unit open thickness.
  Cell 1 can pay its share. Cells 2–10 reach the dry point. The code
  carries the unmet part forward and cannot revisit cell 1. The layer
  retains 0.320912183 mm, leaving 0.010199950 mm unpaid.
* Layers 4–10 supply only 0.000080698 mm of this deficit.
  [The profile loop](../../../../src/continuous/frost.rs#L1789) ends
  with 0.010119253 mm remaining in its local `shortfall`. It drops
  that value. The mesh gains 1.001610675 m³. The audit reports
  −1.001610675 m³ against a 4.974 × 10⁻¹⁰ m³ bound.
* The first layer with a deficit was 3 at Niwot, 4 or 5 at CSS Lab
  and 2 or 3 at Snowbird. The 12 runs include the two CSS Lab swap
  repeats. The largest gain was 11.970313 m³ at Snowbird on 22 March
  2002. This count covers first failures only. A lower layer can
  absorb an earlier layer's deficit while passing a profile audit.

For each layer, reconstruct available water as the sum of open
thickness times volumetric water above the dry point plus the held
reserve. The ice contribution to daily storage excludes the dry-point
water on frozen thickness. Check the prior available stock and ice,
then check that actual minus target equals outgoing minus incoming
deficit. Use the original unrounded audit bound divided by area.
The [pinned openWEPP code](https://github.com/rogerlew/openWEPP/blob/ce22bcd/crates/openwepp-hillslope-orchestrator/src/hydrology/support_helpers_mod/coupling/frost.rs)
uses a different allocation for withdrawals. The [earlier transfer
fix](../../20261212_frost_water_transfer/package.md) concerned small
changes skipped by precision thresholds.

## Native comparison

The bounded [driver](transfer.for) reads the 10-layer Niwot input
from Rust, rounds it to native REAL and calls production `FRWATC(1)`
and `FRWATC(0)` with no intervening process. Compare the sum of
available water and ice above the dry point in metres before and
after. The dry-point baseline is constant. The control sets only the
layer 3 target to its prior stock. The driver is a routine comparison,
not an independent native simulation of the station history.

**Confirmed native Forest defect.** [Raw results](native.txt) for
[Forest 95067434e](https://github.com/wepp-in-the-woods/wepp-forest/blob/95067434e58192613f8209929389b337e0cb1d34/src/frwatc.for#L252-L291)
and the [historical pin db053dbdf](https://github.com/wepp-in-the-woods/wepp-forest/blob/db053dbdf7e879cd65383f07b7a8d2dee46d3253/src/frwatc.for)
both give 0.011363195830142 m entering and 0.011373314890079 m
returning for the captured target. Each gains **0.010119060 mm**
during a zero-flux transfer. Control changes were −0.000000405 mm
and +0.000005183 mm respectively. The carry in `lackw` can survive
the last cell and disappear when the routine returns.

**Stopped for operator review** under the [native defect rule](../../../../AGENTS.md#comparing-the-models).
No production code or audit bounds changed. The first N4 results
stand. A separate repair would need to demonstrate that each feasible
layer withdrawal is fully funded above its own dry point, with no
unaccounted change in ice or reserve. Verify both implementations
before repeating distributed histories or advancing to N5.

## Reproduce

From the Rust repository root with both Forest revisions available
locally, the native test only needs the saved profile, Git and GNU
Fortran. It uses a temporary source archive without editing Forest.

~~~bash
r=docs/work-packages/20261226_hourly_snowpack/frost
bash "$r/native.sh" /workdir/wepp-forest
~~~

For the instrumented Rust histories use the [N4 environment](../n4/README.md#reproduce-offline).
The Rust source at `48fd2247` matches `3fe2067c`. Retain the entire
history before each stop. The script verifies the original climate,
soil, management, sidecars and run files. It writes probe code only
in the scratch archive.

~~~bash
set -e
q=docs/work-packages/20261226_hourly_snowpack/n4
r=docs/work-packages/20261226_hourly_snowpack/frost
w=$(mktemp -d)
mkdir "$w/trace"
git archive 48fd2247 Cargo.toml Cargo.lock examples src third_party | tar -x -C "$w/trace"
.venv/bin/python -B "$q/stage.py" "$w/main" /workdir/cligen-rs-observed-hourly
.venv/bin/python -B "$r/probe.py" "$w/trace" "$w/main"
.venv/bin/python -B "$r/check.py" "$w/trace"
~~~
