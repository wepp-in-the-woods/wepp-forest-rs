# Hillslope WQ inventory hunt

Historical stop before the authorized repair. Rust `7da5f744d9688ae1cb847d820bd7b25fbcaaab10`, Forest `48e50aa5b3c6bd3d17d820ca565e981163bf1a7a`, published WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3` with the ordered Forest patches and replacement reader. No model edits.

## First failing boundary

Grand Lake control, V9003, hourly UI, stock rate 0.8, OFE 1, January 1, 2005 (Julian 1), species 3 (pesticide ID 1). The opening inventory must equal foliage plus the sum of the declared layer inventories, regardless of density or thickness. Forest's `docs/specs/source/palouse-wq-host.md` lines 63–65 distinguishes pesticide inventories from N/P concentrations.

`src/wepp_wq/readSoilChemicalInputFile.f90:73` assigns soil_kg_ha to sol_pst. Assembled `SRC/initializeSoilChemistry.f90:55–59` then multiplies it by dry bulk density (Mg/m³) times thickness (mm) divided by 100. This converts a concentration to mass a second time for an input already in kg/ha. The 200 mm bottom layer at 1.505661 Mg/m³ makes a unit inventory approximately 3.011322. Rust `src/continuous/wq/mod.rs` in Simulation::add takes the inventory directly. This difference is present before any daily reaction, export or application. A ledger closing against its own opening cannot detect the error.

| Identical soil inputs, surface first | Foliage | Expected and Rust opening | Forest opening | Forest / Rust first-day decay | Forest / Rust 1,095-day decay |
|---|---:|---:|---:|---:|---:|
| [1, 1, 1] | 1 | 4 | 7.013629675 | 3.506298602 / 2 | 7.976807308 / 4.983598486 |
| [1, 0, 0] | 0 | 1 | 1.501153469 | 0.750466228 / 0.5 | 2.500791573 / 1.999817396 |
| [0, 0, 1] | 0 | 1 | 3.011322737 | 1.505439758 / 0.5 | 3.977056453 / 1.986035817 |
| [0, 0, 0] | 1 | 1 | 1 | 0.499926388 / 0.5 | 2 / 2 |

All figures are kg active ingredient/ha. Both ledgers print 17 significant digits. The largest control daily decay gap was 1.506298602 on day one. The later 1 kg/ha spray remains on 2007 day 59 in all histories. Decay totals include subsequent differences in kinetics and transport. See the [full control comparison](../20261212_wq/comparison.csv). The control opening and decay totals reproduced at this revision.

## Reproduce

Run the [pinned build and replay](../20261212_wq/package.md#reproduce) from the Rust root. Then use the same work directory and binaries for the isolated bottom-layer case.

```sh
set -euo pipefail
root=$PWD
for model in Forest Rust; do
  mkdir -p "$work/$model/output"
  cp -r "$work/results/control/runs" "$work/$model/runs"
  (
    cd "$work/$model/runs"
    sed -i 's/^foliage_kg_ha = 1$/foliage_kg_ha = 0/;s/^soil_kg_ha = .*/soil_kg_ha = [0, 0, 1]/' p1.chm
    export WEPP_WQ_CONFIG="$PWD/p1.wq" WEPP_WQ_BUDGET_FILE="$PWD/../ledger.csv"
    if [ "$model" = Forest ]; then
      "$work/bin/wepp_hill" <p1.run >../native.log
      grep 'COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' ../native.log
    else
      "$root/target/release/wepp-forest-rs" run p1.run >../daily.csv
    fi
    python3 - <<'PY'
import csv, math
with open('../ledger.csv') as stream:
    rows = [r for r in csv.DictReader(stream) if int(r['species']) == 3]
assert len(rows) == 1095
print(rows[0]['opening'], rows[0]['decay'], math.fsum(float(r['decay']) for r in rows))
PY
  )
done
```


## Authorized repair

Forest default branch `wepp_260430_negmeltfix_comparator` advanced from
`48e50aa` to `4eb3cb95b5b020950fdf6a22d8de66f02ec968b0` (verified remote HEAD).
See Forest `docs/work-packages/20261212_wq_pesticide_inventory` for the
production probe, failing parent and six regressions. The Forest build
now preserves kg/ha per layer. Rust already does so in Simulation::add.
Both retain N/P conversions and sorption. No Rust model change was needed.

[Paired evidence](comparison.csv) uses Rust `c1d78312ad152260a136541d831fadc1e848ba24`,
the corrected Forest revision and the same WEPP-WQ source as above. Opening
and closing use endpoints. Fluxes use full-period sums. The last six columns
identify the largest absolute daily gap and both values in kg/ha.
Species 1 is N, 2 is P and 3 is pesticide 1. Historical results above remain
tied to the parent.

From Rust with Forest and WEPP-WQ checked out at these revisions, run

```sh
work=$(mktemp -d)
PATH=/usr/bin:/bin:$PATH \
bash ../wepp-forest/tools/build_wepp_wq_pair.sh ../WEPP-WQ "$work/bin"
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_wq.py ../wepp-forest "$work/results" --native "$work/bin/wepp_hill" --washington
diff docs/work-packages/20261212_wq_hunt/comparison.csv "$work/results/comparison.csv"
```

All 17 histories and malformed input checks passed. The Forest budget
checker passed all four native histories. Grand Lake opens at 4 in both
models. The largest daily decay gap is now 0.000294447 (2005 day 1,
1.999705553 versus 2). Forest and Rust cumulative decay are 4.983011421
and 4.983598486. Both retain the day 59 spray in 2007.

## Treated Indian Head wheat

The original 2017 soiln control remains intact. The separate indian_spray
case uses its ten layers, hourly UI, fertilizer schedule and weather.
The June 8 pesticide treatment is synthetic. Both models start at zero
and deliver 0.75 kg active ingredient/ha once on day 159 (1 kg/ha nominal).
Rust partitions to foliage and soil, washes 0.000933911 kg/ha off foliage
on June 9 with 10.2 mm rain and reproduces the untreated daily host file
byte for byte. Maximum scaled residual across the three species is 5.29e-16.

On June 14 (day 165, OFE 1), 49.8 mm falls in both histories.

| Quantity | Forest | Rust |
|---|---:|---:|
| Opening pesticide kg/ha | 0.608523679 | 0.608496629 |
| QOFE mm | 6.986540 | 6.9344697 |
| Dissolved runoff kg/ha, also annual total | 0.000405580 | 0.000511950 |
| Annual decay kg/ha | 0.749020291 | 0.748914933 |

The entire runoff export gap occurs that day. Forest QOFE is from
H2.wat.dat at seven significant digits. The higher Rust concentration
requires investigation even though total entering mass is close.

## Grand Lake nitrogen

On 2005 day 1 Forest stock() in forest_wq_budget excludes surface residue.
Rust includes 5.691360533 kg N/ha there. Subtracting it for comparison
gives 19.540888475 versus Forest 19.540889134. Preserve both raw ledgers.

Both hosts show 4.30 mm of precipitation stored as snow with zero liquid
input. Forest initializeChemicalSimulation passes rain to
computeAtmosphericDeposition. A scratch call to that production routine
at 2 mg nitrate N/L, zero ammonium and dry input, with method 1 gave
0 and 0.086000003 kg N/ha for 0 and 4.3 mm respectively. Rust uses all
precipitation and holds 0.086 kg N/ha in snow. The difference originates
in forcing and storage policy. No change to either model was made.

Across 1,095 days Forest and Rust wet N total 9.626 and 19.144 kg/ha.
The largest gap occurs on 2005 day 102 (0 versus 0.306). Setting only
air line 10 to zero in no_wet removes wet deposition throughout both
histories. Final N changes from 7.568984 to 7.440711 in Forest and
15.542331 to 13.770004 in Rust. The raw closing gap shrinks by 1.644054
kg/ha. This includes downstream reactions and different accounting boundaries.

## June 14 transport repair

Rust parent 7a2d906, corrected fc852504f71954719ee88713ec01e84d318d95c9,
Forest 4eb3cb95b and WEPP-WQ f2a99bf79 as above. Run the paired replay above
at the corrected Rust commit and compare with [transport.csv](transport.csv).
The earlier comparison.csv stays pinned to the pre-repair code.

Scratch builds reproduced the original ledgers byte for byte with tracing
enabled. On 2017 day 165, Indian Head OFE 1, after decay and before dissolved
transport, Forest and Rust had 0.587393463 and 0.587363056 kg/ha in layer 1.
Both had zero in layer 2. Saturated depth was 48.49548 mm, Kp 49.10844,
density 1.609496 Mg/m³ and thickness 100 mm. Downward transfers from
layer 1 totaled 2.605055 and 2.590661 mm with zero lateral withdrawals.

For the matched test, use the Forest state above with Q = 6.98653984 mm,
D = 2.60505486 mm, percop = 0.5 and solubility 2.5 mg/L. A one-layer
call to the linked computeSolublePesticideTransport routine gives the
following exports in kg active ingredient/ha. The Rust regression also
splits D into two withdrawals and tests a third, lateral outlet.

| Identical forcing | Runoff | Downward |
|---|---:|---:|
| Forest single precision | 0.000405579893 | 0.000302455242 |
| Rust parent | 0.000515819528 | 0.000192216470 |
| Shared pool calculation, double precision | 0.000405580345 | 0.000302455600 |

Rust previously applied percop only to the solubility cap. For horizontal
depth H (runoff plus top lateral), compute one mobile mass using H+D,
divide by D+percop×H and cap the concentration at solubility. Horizontal
concentration is percop times vertical concentration. This preserves total
uncapped mobile mass as percop varies with positive D. A zero weighted
depth exports nothing. Transfer each share in recorded order.

Full-history Rust runoff now totals 0.000402416975 kg/ha versus Forest
0.000405579893, a 0.78% gap. The largest daily difference is 0.000003162917
on day 165. The remaining difference is consistent with the measured
carrier depths and stocks. All 268 workspace tests, release build, 17
histories, disabled comparisons and invalid input checks passed. Changed
Rust file passes rustfmt. Package formatting still flags four unchanged
regions of src/impoundment.rs.

In Grand Lake no_wet the surface N stock stays at 5.691361 kg/ha. Excluding
that stock leaves a final gap of 0.637932 kg N/ha. Forest gas loss exceeds
Rust by 0.617439 kg N/ha. This diagnostic does not establish a rate defect.

## Forest zero organic-N defect on the parent

Same revisions as the transport repair. In the staged Grand Lake hourly
control change only surface organic N from 1 to 0 mg N/kg. Keep organic P
at 1 mg P/kg. This is an accepted measured zero under Forest schema 1.
OFE 1 layer 1 on March 2, 2005 (day 61) has zero stable plus active
organic N entering humus mineralization. The active organic P term divides
by totalOrganicN in assembled SRC/computeNutrientMineralization.f90:107.
Forest exits with SIGFPE (shell 136) after 180 species rows ending March 1.
The unchanged control produces 3,285 rows. Valid zero inventories must
give finite donor-limited fluxes without introducing mass. Rust
reaction.rs skips this P transfer when the denominator is zero and
completes all 3,285 rows. This test does not explain the nonzero control gap.

After the paired replay, from the Rust root, reproduce in separate copies.

```bash
root=$PWD
for model in rust forest; do
  cp -a "$work/results/control" "$work/zero-$model"
  (
    cd "$work/zero-$model/runs"
    sed -i 's/^organic_n = .*/organic_n = [0, 1, 1]/' p1.chm
    export WEPP_WQ_CONFIG="$PWD/p1.wq" WEPP_WQ_BUDGET_FILE="$PWD/../zero.csv"
    if [ "$model" = rust ]; then
      "$root/target/release/wepp-forest-rs" run p1.run >../zero-daily.csv
    else
      "$work/bin/wepp_hill" <p1.run >../zero.log
    fi
  )
done
```

## Authorized thaw repair and buried residue comparison

Verified remote HEAD on wepp_260430_negmeltfix_comparator at
`4c46152ccd91a7de8a55fc417b9dbc20814c527e`. Forest work package
`docs/work-packages/20261212_wq_zero_organic_n` records the bounded
reproducer, parent trap, four guard trials and native gates. The correction
leaves active P in place when humus N is empty, removes the artificial
active N floor and handles empty residue N and zero rtn. The positive-N
control retains its expected P transfer. Rust already implements these
limits. No Rust chemistry equation changed.

[Six paired histories](thaw.csv) use Rust
`f1270b945a0a30aef25c2397bdf02df2f6a507b7` and the same published WEPP-WQ.
Reproduce from Rust with a Forest clone containing the new remote commit.

```sh
set -eu
work=$(mktemp -d)
mkdir "$work/forest"
git -C ../wepp-forest archive 4c46152ccd91a7de8a55fc417b9dbc20814c527e src fpm-src tools | tar -xC "$work/forest"
bash "$work/forest/tools/build_wepp_wq_pair.sh" ../WEPP-WQ "$work/bin"
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_wq.py ../wepp-forest "$work/results" --washington --native "$work/bin/wepp_hill"
diff docs/work-packages/20261212_wq_hunt/thaw.csv "$work/results/comparison.csv"
```

All 268 workspace tests and 19 histories passed, including malformed inputs
and separate disabled comparisons against the original executable. The
native budget checker passed all six histories. The four pre-existing paired
native ledgers stayed byte-identical to the parent. Both models now produce
3,285 species rows for zero_organic_n. Rust verifies that on day 61 the
top-layer active P change equals the retained residue share plus
immobilization. The full-profile mineralization flux includes deeper layers.

For Grand Lake OFE 1, 2005–07, both no_wet cases disable wet deposition.
In no_wet_unburied only the second value on line 41 of p1.man changes
from 0.1 to zero kg/m² (INFILE smrm1). Root mass is unchanged. Rust daily
output and Forest H1.wat.dat each matched their respective no_wet controls
byte for byte. Gas loss in kg N/ha follows.

| Buried mass kg/m² | Forest total | Rust total | Peak gap date | Forest day | Rust day |
|---:|---:|---:|---|---:|---:|
| 0.1 | 14.565383 | 13.947944 | 2007 day 162 | 0.060862 | 0.056698 |
| 0 | 14.482770 | 14.503256 | 2005 day 61 | 0.121388 | 0.122179 |

Rust cumulative immobilization drops from 0.666042 to zero kg N/ha.
This isolates a residue-sensitive difference. It does not establish which
treatment is physically correct. Next compare fresh residue turnover,
carbon demand and nitrate immobilization at the first thaw with matched
layer inputs. Keep tile drainage and watershed chemistry deferred.
