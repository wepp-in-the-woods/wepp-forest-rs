# Distributed interrill runoff and rain intensity

**Corrected · 22 December 2026 · `6b06e3eb40a24f53d5d01b1cf9305bb147184809`.**
The [first investigation](../20261222_hill45/package.md) showed a bounded
solution on Kamloops hill 45. It also exposed a wrong input to the erosion
equation. Refinement repeated that input. Changing the reporting convention
would have hidden much of the effect without fixing sediment generation.

## What changed

- Forest `b96bfced25b7388e930100693f5549df93375a99`, `src/param.for` lines
  469–489, and [openWEPP DETINR](../../../third_party/openwepp/erosion/erosion_operands.rs#L908)
  use runoff depth divided by rainfall excess duration. The distributed
  path supplied all water spilling from depression storage. On 2060/208,
  OFE 1 generated 51.453 m³ of spill, 51.011 m³ reinfiltrated and only
  0.441 m³ ran off. The original calculation charged all 51.453 m³.
- [Transport](../../../src/continuous/erosion/timed.rs#L451) now uses the
  direct volume leaving this OFE in the accepted step divided by OFE area.
  Each strip uses the lesser of that depth and its own local rainfall excess.
  The latter bounds the water attributable to local rain when runon or
  drainage increases discharge. The source still requires rain and flow.
  Toe return bypasses the strip calculation. The water history, local
  shear, rill equation, transport capacity and gross reports are unchanged.
- A second defect assigned rain intensity to the winter melt hydrograph.
  The distributed path now follows the [standard hourly melt classification](../../../src/continuous/erosion.rs#L372).
  Melt continues to drive flow and shear. On days classified as melt it
  contributes zero rain intensity to splash and selects the existing
  no-rain settling coefficient (1 instead of 0.5). This includes mixed
  winter releases classified as melt by the daily model. Ordinary timed
  runs without the distributed option retain the existing behavior.

Using the current step and bounding by local excess are transient coupling
choices. Forest specifies the runoff input but has no equivalent transient
strip solver. The bound prevents splash on a strip with no local excess.
It cannot identify the origin of every drop during simultaneous rain and
runon. Rain and discharge must overlap in time. Water leaving after rain
stops does not retroactively generate splash. An hourly redistribution
would make an earlier sediment transfer depend on later water.

## Direct checks

In a two-strip 40 m² example, local excess was 1 mm while direct runoff
was 0.1 mm over the OFE. The [regression](../../../src/continuous/erosion/timed/tests.rs)
failed on `eb3e906f` at 0.666667 kg. It now gives 0.066667 kg, including
the OFE area exactly once. It also covers zero runoff, no rain and both
sides of the local supply limit.

The [native check](native.py) compiles the pinned Fortran PARAM expressions.
It reuses each rain step from the original 2 m trace. All strips had local
excess sufficient for the step runoff when splash was active. Thus the
local bound did not cause the reduction on this hill. The checks isolate
the supply calculation using equal inputs. They do not compare whole
solvers or establish field accuracy.

| Hill 45 | Previous supply, kg | PARAM with routed runoff, kg | Corrected supply, kg | Corrected export, kg |
|---|---:|---:|---:|---:|
| 2060/208 | 128.851324 | 0.55243361 | 0.55243367 | 0.005243 |
| 2060/314 | 38.612852 | 0.32483342 | 0.32483344 | 0.004156 |

No rill detachment occurred. Gross annual detachment fell from 167.464
to 0.877 kg, deposition from 166.932 to 0.868 kg and export from 0.532
to 0.0094 kg. The [34 full-year runs](grid.csv) repeat the original
4–0.25 m mesh, Courant and time ceiling changes and small timing
perturbations. Detachment ranged from 0.86915 to 0.87727 kg and export
from 0.00803 to 0.00941 kg. The unselected hourly pass matched byte for byte.

## Wider effects

The [nine histories](histories.csv) have identical daily water, soil and
peak tables across revisions. Export is the sum of five class concentrations
times runoff volume. Each full history closed within the 10⁻⁷ budget target.
The last columns record the largest absolute daily export change. All
quantities in the CSV use 12 significant digits.

- **Deck 1, year 4 day 353.** There was no precipitation. The opening
  pack contained 37.7 mm of water. Melt supplied 28.057 mm and surface
  runoff was 1,203.37 m³. Peak shear was 0.898 Pa against a 4.677 Pa
  threshold. The old run detached 111.048 kg and exported 104.972 kg.
  The corrected run and standard hourly run both gave zero. The whole
  five-year export fell from 1,170.325 kg to zero. Changing runoff alone
  still left 906.349 kg in the isolation run. The [snow-only regression](../../../tests/timed_rain.rs)
  requires positive flow after melt and zero interrill supply in all classes.
  It took 1.0 s locally. The two-strip unit test took under 0.01 s.
- **1143 and 925.** Six-year export on 1143 changed from 3,208.162 to
  3,205.369 tonnes. The largest daily difference was 147.05 kg on
  2024/009. Export on 925 remained 618.129 kg. Deck 1641 still retained
  all sediment internally. The two P11 histories retained all operation
  keys with zero final pending chemistry and maximum scaled residual
  below 6 × 10⁻¹⁶. Their exports fell from 1.266 and 1.664 kg to 0.648
  and 0.938 kg.
- **Kamloops.** Only H45 changed among 53 passes. The 366-day watershed
  outlet fell from 5,585.781 to 5,585.381 kg. The largest daily channel
  class residual stayed at 2.49 × 10⁻¹³ kg.

The [head and side comparison](../20261222_side_inflows/package.md)
used regenerated distributed passes for both hills.
Keep the original tests tied to their revisions. Retain mixed winter
precipitation and delayed runoff as limitations for field evaluation.

The 645 locked workspace tests, four focused clock tests and seven
subhourly harness tests passed. The grid replay matched the clean 2 m
pass byte for byte.

## Reproduction

Run manually with the project Python, an offline Cargo cache and the
[original hill 45 trace](../20261222_hill45/package.md#reproduce-manually),
[Kamloops staging](../20261222_kamloops/methods.md) and
[eight controls](../20261222_connected_routing/methods.md). The scratch
directory for this check was `/home/workdir/interrill-61SoAsfN`.
For the isolated runoff comparison, omit the `day.melt` adjustment
in a scratch build of the corrected revision and repeat deck 1.
Use the actual pass class loads across dates, since suspension can
cross midnight.

```sh
set -e
p=.venv/bin/python
s=docs/work-packages/20261222_interrill
k=/home/workdir/kamloops-4C68BpsE
c=/home/workdir/connect-gw-I8oy2B
old=/home/workdir/hill45-aV6ujYnY
w=$(mktemp -d)
bin=target/release/wepp-forest-rs
cargo build --release --locked
"$p" -B "$s/replay.py" "$w" "$k" "$c"
"$p" -B "$s/refine.py" "$w" "$k"
mkdir -p "$w/net/8"
cp -r "$k/runs" "$w/net/"
"$bin" hillslopes "$w/net/8/output" "$w"/net/runs/h{1..53}.toml --threads 8
"$bin" watershed "$w/net/runs/ws8.toml" "$w/net/8/output"
"$bin" totalwatsed3 "$w/net/8/output"
"$bin" run "$c/control/1/runs/hill.toml" --trace 4 353 > "$w/winter.csv" 2> "$w/winter.log"
cp -r "$c/control/1/runs" "$w/std1"
sed -i '/^distributed_hydrology/d' "$w/std1/hill.toml"
"$bin" hillslopes "$w/std1/out" "$w/std1/hill.toml" --threads 1
"$p" -B "$s/native.py" /workdir/wepp-forest "$old" "$w"
"$p" -B "$s/audit.py" "$w" "$k" "$c"
cmp "$s/histories.csv" "$w/histories.csv"
cmp "$s/grid.csv" "$w/grid.csv"
cargo fmt --all -- --check
cargo test --workspace --locked
cargo test --locked --test subhourly_clock
python3 -B tools/test_subhourly.py -v
```
