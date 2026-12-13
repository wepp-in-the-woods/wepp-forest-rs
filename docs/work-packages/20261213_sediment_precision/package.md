# Sediment units, π and the Mallorca outlet

**Mallorca replay complete.** The largest daily sediment gap fell from 0.74 to
0.42 kg. The absolute difference between the 30-year totals rose from 0.05
to 0.31 kg. A separate hourly tile regression remains open below.

| Run | Forest | Rust |
| --- | --- | --- |
| before | 6a4945003b2b1dfb8fd785710a7afbf38c902d07 | ae42e28fb93f70349475834dff0b7304aefd2ee6 |
| mass | 6ea93ee8a0075f9eb8ba600a75ddc745f357e1b5 | 3f13c3082676a132a0e721a48c87b5637b152efc |
| final | 5bd90a9daeb3ddd49fff3f48f96fa09c9948a5ee | c0c8db750c679d88e7973349de3b888ab8618db5 |

## What changed

The [previous repair](../20261212_channel_sediment_units/package.md)
removed the 2.2064 head multiplier. This comparison begins after that fix.
The international pound is exactly 0.45359237 kg. Both routers now use
that definition for sediment and its reciprocal at entry. Head and lateral
sources share a factor. CHNRT uses its existing hydraulic scale of 35.31984
for discharge, outlet load and the inverse concentration conversion. The
hydraulic scale itself remains approximate. Channel and pond mass reports
use the same pound. No exchange equations or input parameters changed.

The invariant is recovery of each supplied class in both reported mass
and downstream concentration times volume when there is no bed exchange.
The Forest probe passes 100 m³ at 1 m³/s, with class concentrations
[0.01, 0.02, 0, 0.04, 0.05] kg/m³. Converting class one's GGS pounds
independently gives 0.999989674 kg on the parent and 0.999999948 kg
afterward. SEDCON times volume gives 0.999999978 kg afterward.
Rust exercises the whole reach. The archived transport checks preserve
their original lb/s forcing and rescale the kg reports.

Both models replace literal 3.14 at native single precision. Forest uses
acos(-1.0) in DRAIN, INIT1, SNDRFT, TMPFUN, FROSTN and MLTBTM.
Rust uses PI or TAU in the corresponding geometry and seasonal temperature
calculations. Other approximations such as 3.14159 are outside this change.

## Mallorca event and history

[Results and input hashes](mallorca.csv) cover declassified-ruse at
/wc1/runs/de. Each pair starts at year 1 day 1. Regenerate all 58 Forest
hillslope passes and give both routers identical bytes within each run.
Match all 10,957 dates at outlet 81, channel 23. The network uses hourly
balance, MC4 at 600 s, V7778 hillslope and channel soils, original sidecars,
no ponds and WQ off. Channel ksflag is 1, initial saturation 0.75 and
footer `1 10000 0.0001`. The exercise tests routing on shared inputs.
Soil properties remain unverified.

Year 18 day 269 had 253.8 mm precipitation and the largest daily export
gap in every run. The table rounds Rust daily exports to Forest's 0.01 kg
output precision before summing. The balance uses unrounded Rust inlet
plus detachment minus deposition minus export, in kg.

| Run | Forest event | Rust event | Rust balance | Forest total | Rust total | Different days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| before | 458375.25 | 458374.51 | −2.94500 | 495769.64 | 495769.59 | 7 |
| mass | 458372.00 | 458371.58 | +0.02969 | 495766.09 | 495766.40 | 8 |
| final | 458372.00 | 458371.58 | +0.02969 | 495766.09 | 495766.40 | 8 |

The mass change left all routing input hashes intact. π altered the
regenerated passes. The maximum daily outflow difference stayed at
0.19 m³ on the event (574033.50 Forest, 574033.69 Rust). The printed
30-year water sums moved from 4063773.58 and 4063774.60 m³ to
4063773.55 and 4063774.61 m³ respectively. The remaining sediment
difference between models exceeds Rust's internal balance residual.

## Reproduce

From this Rust checkout use fresh directories on a host with the archived
runs, the two repositories, and published WEPP-WQ
f2a99bf7906db066763f27a8f0bbb65ce84750c3. Build with system gfortran
13.3.0 and locked Cargo dependencies.

~~~bash
set -euo pipefail
work=$(mktemp -d /workdir/precision-XXXXXXXX)
export TMPDIR="$work"
unset WQ_RESEARCH_REV
p=docs/work-packages/20261213_sediment_precision
u=docs/work-packages/20261212_watershed_validation
while read -r run forest rust; do
  d="$work/src-$run"
  mkdir -p "$d/forest" "$d/rust"
  git -C ../wepp-forest archive "$forest" src fpm-src tools | tar -xC "$d/forest"
  git archive "$rust" | tar -xC "$d/rust"
  PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran bash "$d/forest/tools/build_wepp_wq_pair.sh" /workdir/WEPP-WQ "$d/bin"
  (cd "$d/rust" && cargo build --release --locked &&
    python3 -B "$u/replay.py" "$work/$run" "$d/bin" --project declassified-ruse)
done <<'REVS'
before 6a4945003 ae42e28
mass 6ea93ee8a 3f13c30
final 5bd90a9da c0c8db7
REVS
python3 -B "$p/compare.py" "$work" | diff "$p/mallorca.csv" -
python3 -B "$p/native.py" "$work/src-final/forest" "$work/check"
for file in "$p"/*.txt; do cmp "$file" "$work/check/${file##*/}"; done
cargo test --workspace --locked
~~~

All 298 ordinary workspace tests passed. The agricultural sediment
integration check passed with 25 regenerated native ASCII histories.
The native fixture generator uses the archived DRAIN inputs and the
production FROSTN temperature expression. For P143 2011 day 19 at 5 mm
the temperature moved from 3.258688 to 3.2610774 °C.

## Open hourly tile check

Use a complete Forest checkout at the final revision for the B2 fixtures.
Run these separately. The final HBP comparison in the first command fails.

~~~bash
cargo build --release --locked
python3 tools/replay_tile.py "$FOREST" "$work/src-final/bin/wepp_hill" "$work/tile"
python3 docs/work-packages/20261212_tile_inlet/b2_steps.py "$FOREST" "$work/tile" "$work/steps"
~~~

The parent matched each of the five-year daily, rotating and hourly
histories. With precise π, daily volumes still match. The hourly series
differs on 2016 day 33, OFE 1, with 15.637661934 m³ in Forest and
14.926859856 m³ in Rust. The 0.710802078 m³ gap exceeds the 0.0001 m³
limit. Sums are 26689.294128816 and 26688.583326738 m³. Changing only
DRAIN's π in both models kept every schedule matched. Updating seasonal
temperature alone also exposed a difference on this date.

At step 18292 (hour 4), layer 6 liquid was 0.0382034853 m in Forest
and 0.038197834 m in Rust. Relative to the saturation threshold, Forest
was 0.00445 mm above and Rust 0.00120 mm below. Withdrawal was
0.00000789781 m versus zero over 90000 m². On identical inputs all
1,826 daily and 43,824 hourly calls matched in depth, saturated thickness
and eight closing stocks. Next trace the independent histories before
the threshold crossing, including layer redistribution on 2016 day 26.
Retain the strict test and original soils.

The [B2 follow-up](../20261213_hourly_tile/package.md) corrects two shared donor defects and records the remaining independent history differences.
