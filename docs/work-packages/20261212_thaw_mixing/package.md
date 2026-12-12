# Thaw retains pre-melt conductivity after mixing

## Repair and verification

Forest [work package and verified remote merge](https://github.com/wepp-in-the-woods/wepp-forest/blob/e6d4b98c07380bd4a0a38ddfdb334e7363912447/docs/work-packages/20261212_thaw_mixing/package.md)
at `e6d4b98c07380bd4a0a38ddfdb334e7363912447`. Rust
`3f478d8ace6560d198579164e40a3e615f714a2d` repairs the same issue on
parent `dfc59c265b5b72c80adc350f50707c67450ccf9c`.
The pinned openWEPP ce22bcd helper reevaluates its path from depth.
The port uses Forest fine-cell conductivities. Both repairs preserve
the resistance above the working cell and recalculate that whole cell
from its mixed liquid content at each crossing.

The Rust regression failed on the parent. Both models now leave
2.0211117 mm in cell 2 in the original day 5 probe. The tests also
cover unchanged moisture, wetting, two crossings in one hour and a
deeper start. The Forest checker found 15 errors among 28 direct
transitions before repair and zero among 28 after repair.

~~~bash
export PATH=/usr/bin:/bin:$PATH
cargo test --workspace --locked
cargo build --release --locked
d=$(mktemp -d)
python3 docs/work-packages/20261211_agricultural_management/replay.py "$d/ag"
rust=$PWD/target/release/wepp-forest-rs
# Use the Forest merge above in the sibling checkout.
(cd ../wepp-forest && bash docs/work-packages/20261212_thaw_mixing/reproduce.sh "$rust")
~~~

All 251 Rust tests and 25 schedules passed. Across 19,349 matched days,
14 Rust schedules changed printed runoff. The largest change was in
alfalfa with cuttings, OFE 1 year 5 day 359 (0.35904256 to 0.31570905 mm).

The repaired five-year sums are 43.0669134 mm in Forest and 43.08010073 mm
in Rust. The largest changes occurred on year 5 day 362, from 0.8668929
to 0.3466767 mm in Forest and 0.7799768 to 0.34988043 mm in Rust.
On day 348 the new runoff values are 11.05798 and 11.058245 mm.
The largest remaining gap is 0.0085482 mm on OFE 1 year 5 day 343
(0.5522696 versus 0.5608178 mm). Start there on the repaired histories
if the investigation resumes.

## Original investigation

Forest `2de9d13a68038ce3b7cdba57af5d874a1945bc09` and Rust
`aaa60721b6763a833d634464b169fce4c91d9913` produced the historical
failures below.

## First recorded failure

OFE 1, year 1, Julian day 5, hour 13 in the five-year larger-future-pasture
alfalfa replay. MLTTP receives a 7.74303265 mm thaw depth, 8.82621574 °C
surface temperature, 5.37146302 mm of residue with conductivity 0.05 W/(m K),
no ponding, and zero frozen-zone liquid reserve. The top layer has ten
10 mm cells, density 1200 kg/m³ and conductivity multiplier 1.

| Cell | Liquid concentration | Frozen thickness (mm) | Ice water (mm) | Flag |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0.259235233 | 2.25696689 | 0.537114625 | 3 |
| 2 | 0.254438132 | 10 | 2.31112028 | 1 |

The initial thaw depth exceeds the 1 mm threshold. The previously
repaired half-cell minimum never enters this calculation. The two-cell
probe omits deeper frost because the available top heat cannot clear
the second cell. It isolates top thaw before bottom thaw and redistribution.

After 2323.64038 s the first cell is fully liquid. Forest src/mlttp.for
line 460 mixes the liquid and melted ice into one concentration,
(0.259235233 × 7.74303265 + 0.537114625) / 10 ≈ 0.254438162.
The resistance to the top of cell 2 must now equal the residue resistance
plus the whole first cell at its current conductivity. Re-entering MLTTP
at that boundary with exactly the same cell stocks must produce the same
flux. The driver restores cell 2 to its incoming state for this check.
Only the flux is compared across calls because their remaining times differ.

Line 239 includes the previously open length at the initial conductivity.
Line 288 adds only the newly thawed length at the mixed conductivity.
Rust Frost::thaw_fine_top_with_resistance_feedback likewise extends the
old resistance by the retreat distance divided by the new conductivity.
Neither updates the old portion after mixing.

The conductivity law (0.5096 + 7.4493 θ − 8.7484 θ²) ×
(0.0014139 × 1200 − 1.0588) gives 1.18186605 before mixing and
1.17282242 W/(m K) after. The current series resistance is
0.00537146302 / 0.05 + 0.010 / 1.17282242 = 0.11595570 m² K/W.
The residual ice follows from 2.31112028 mm minus the surface flux
times (3600 − 2323.64038) seconds divided by 335000 J/m² per mm.

| Quantity | Crossing | Fresh boundary or heat budget |
| --- | ---: | ---: |
| Forest resistance (m² K/W) | 0.115905173 | 0.115955696 |
| Forest surface flux (W/m²) | 76.1503143 | 76.1171417 |
| Forest cell 2 remaining ice (mm) | 2.02098536 | 2.02111181 |
| Rust cell 2 remaining ice (mm) | 2.0209854 | 2.0211117 |

The control uses 0.585085338 mm of initial ice in cell 1 so its liquid
concentration remains unchanged after melting. Both models pass.
The observed case fails at 5e−8 m² K/W resistance tolerance in Forest
and 2e−6 mm ice tolerance in Rust.

## Reproduce

Run in Bash from wepp-forest-rs with sibling wepp-forest, Cargo, GNU
Fortran, Python and a writable TMPDIR.

~~~bash
bash docs/work-packages/20261212_thaw_mixing/replay.sh
~~~

The script archives both revisions to scratch. It expects STOP 2 from
the recorded native case and a failed Rust assertion. It then builds
the traced native executable and replays all preceding days from the
committed grazing-cycle archive with the donor sidecars, hourly balance,
soil format 7778, mukey 68497 and climate station 454338. The final
checker exits 1 on the recorded mismatches. It restricts the sample to
direct crossings from a partially thawed first cell into a fully frozen
second cell. Of 28 qualifying calls, 15 differ by more than 1e−7 m² K/W.
The largest flux error was on year 1 day 41 hour 12 (64.6306686 versus
64.5456648 W/m²).

## Remaining runoff difference

The five-year totals over 1,826 matched OFE/year/day keys are 43.3014281 mm
in Forest and 43.31784528 mm in Rust (seven significant digits and
round-trip f32 for daily Q). The largest gap is 0.112930 mm on year 5
day 348, 10.94589 versus 11.05882 mm. Both receive 8.50 mm precipitation
plus 8.40 mm carried snow water and have zero canopy cover. Additional
scratch traces at the INFPAR exit and corresponding Rust storm inputs show
residue cover 0.341486603 versus 0.3414819, top ST 0.630519178 versus
0.63030067 mm, FRZW 7.10060727 versus 7.1124444 mm, conductivity
3.06032200e−9 versus 2.9445146e−9 m/s and suction 0.128724679 versus
0.12850328 m.

At year 5 day 344 hour 24 the entering thaw depths are 158.545539 and
158.5381 mm. By the next hour Forest reaches 161.0024 mm while Rust
remains at 160 mm. The first observed difference in hourly frost branch
is year 5 day 346 hour 11 (Forest 2 and Rust 1). The shared mixing
defect's contribution to those differences remains unquantified.
