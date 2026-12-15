# Cedar P296 sediment compatibility

**Resolved the native stops.** Forest and Rust finished all 864 hillslopes
independently at both frost-off settings. P296 also finished at both
frost-on settings. The [six events](events.csv) that interrupted Forest
match in Rust at the printed outlet precision of 0.001 kg/m. A separate
winter sediment difference remains open.

| Model | Parent | Corrected |
| --- | --- | --- |
| Forest | `076cfc22597e92e5ba6fd8151b5cc6797dfd05ba` | [23918d27f](https://github.com/wepp-in-the-woods/wepp-forest/tree/23918d27f54dde8e45ee55b244080f1091fec517/docs/work-packages/20261214_cedar_p296) |
| Rust | `0a61c7a` | `60ca123d49a26907d1f1569cf7500b08c7d8738c` |

## Conservation checks

On 1981 day 49, OFE 2 segment 4 of P296, Forest DEPEND repeated a
negative trial rate at x = 0.806844354 until it exhausted the ten
iterations. The wet endpoint rate was positive. Continuing deposition
to that endpoint raised the dimensionless sediment load from 3.138141
to 35.729164 without a sediment source. The ENRICH supply check stopped
the run correctly. Bracketing the missed crossing gave x = 0.806844413
and load 3.122903 with the captured inputs.

This exposed a second problem on 1983 day 321 and 1994 day 46. Rounded
capacity polynomials can disagree at a shared coordinate. Reusing a
negative rate across the join changed the implied entering load.
Both models now use the arriving load and receiving capacity to
initialize the rate on wet interior joins. Neither change adjusts
the supply check or convergence tolerances.

The [Rust tests](../../../third_party/openwepp/erosion/erosion_continuity.rs)
check all four Forest captures against adjacent native REAL coordinates
and bound the exiting load by supply. Double precision already avoided
those four stops. Two independent tests failed on the Rust parent and
now pass. One solves the decreasing-flow rate polynomial
`1.675 x² − 0.7 x − 0.05`. The other checks conservation of
`(load − capacity) (x + qostar)^phi` on constant-capacity segments
with lower, equal and higher receiving capacity.

## Deck impact

The [original Cedar setup](../20261214_cedar_calibration/package.md)
uses hourly balance, V7778 soils, initial saturation 0.75, horizon
anisotropy ratios 1 and 10 and a −2 °C snow threshold. Calibration
changes the crop coefficient from 1.2 to 1.1, bedrock multiplier from
1 to 0.25 and daily baseflow coefficient from 0.04 to 0.12.
The [frost variant](../20261214_cedar_calibration/frost/README.md)
enables hillslope KSFlag with default frost controls. Each run began
in January 1980 and ended in December 2003.

[Independent HBP comparisons](network.csv) match hill, receiving element,
calendar year and Julian day across 7,573,824 hill-days per setting.
Volumes are encoded in increments of 10⁻⁹ m³ with upstream single
precision. Sediment sums five concentrations times event volume.
Differences are Rust minus Forest. These totals precede channel routing.

| Frost off | Forest sediment, kg | Rust sediment, kg | Largest daily difference, kg | Hill and year/day |
| --- | ---: | ---: | ---: | --- |
| Default | 56,071.416142 | 56,071.425543 | −0.008323 | P296 1994/300 |
| Calibrated | 134,855.328247 | 134,855.756816 | +0.389345 | P790 1983/194 |

[Parent comparisons](parents.csv) use the archived Forest passes
(`network`, 863 common hills because P296 stopped) and Rust passes
(`rust`, 864 hills, `3d6fc57` with the same Rust source as `0a61c7a`).
Daily surface, lateral and baseflow volumes were unchanged within
each model. Native net sediment changed by −0.000045 and −0.000109 kg
over 36 and 60 hill-days respectively. The largest Rust change was
2.31 × 10⁻¹¹ kg or less. Cross-model surface flow differences of
−6,389 and −22,049 m³ remain. Their largest daily differences are
on P653 and P835. Neither discharge calibration nor routing was rerun.

[P296 daily results](p296.csv) cover both OFEs, 8,766 days each,
matched by OFE, year and Julian day. Forest runoff uses WAT in mm.
ELEMENT sediment uses kg/m, with zero on absent event days. Daily
rounding accumulates in totals. Rust runoff was unchanged from its
parent and the largest sediment change was 1.66 × 10⁻¹³ kg/m.

## Next action

Trace storm and return runoff before erosion on 5 December 1991
(1991/339), calibrated frost, OFE 1. Previous soil water was
1,125.84 mm in Forest and 1,125.8405 mm in Rust. Rain was 127.8 mm.
Total runoff was 99.14658 and 99.15161 mm respectively. Forest printed
zero effective intensity and zero sediment. Rust reported 18.121141 mm
of storm runoff and 1.549707 kg/m of sediment. At OFE 2 the sediment
values were 0 and 0.514967 kg/m. The difference was present with the
first Forest correction alone and with the parent Rust executable.
The largest runoff difference was on a separate date, 1996/365,
OFE 1, at 50.89582 mm in Forest and 52.247128 mm in Rust.

## Reproduce

Use the archived snapshot, a fresh workspace and the WEPP-WQ checkout
at `f2a99bf7906db066763f27a8f0bbb65ce84750c3` for HBP support.
Chemistry is inactive. The workspace tests passed 415 tests with three
ignored. The release build supplied the Rust comparisons.

```sh
pkg=docs/work-packages/20261214_cedar_p296
work=$(mktemp -d /home/workdir/p296-replay.XXXXXXXX)
git worktree add --detach "$work/previous" 0a61c7a
git -C ../wepp-forest worktree add --detach "$work/forest" 23918d27f
bash "$work/forest/tools/build_wepp_wq_pair.sh" ../WEPP-WQ "$work/bin"
(cd "$work/previous" && cargo build --release --locked)
cargo test --workspace --locked
cargo build --release --locked
py=/workdir/wepppy/.venv/bin/python
"$py" -B "$pkg/replay.py" /workdir/warming-rrinit-20261006/snapshot \
  "$work/cedar" "$work/bin/wepp_hill" \
  "$work/previous/target/release/wepp-forest-rs" --network
```

Omit `--network` for just the four P296 histories. To regenerate
`parents.csv` after the network run, use
`"$py" -B "$pkg/parents.py" "$work/cedar" "$calibration"` with the
original calibration workspace containing `final` and `selected`.
