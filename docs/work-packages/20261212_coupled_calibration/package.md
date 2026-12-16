# Coupled N and C calibration

**Calibration goal.** Expose parameters that let WEPP-WQ reproduce
the mechanisms controlling N and C, with plausible timing and magnitudes.
Evaluate each process at the temporal resolution the observations support.

- **Mechanism.** Identify the source, destination and limiting resource.
  Compare treatment responses and the direction of net transfer. Test
  competing explanations by changing one process at a time.
- **Timing.** Check the onset, duration and reversal of immobilization
  and release relative to temperature, moisture, management and crop
  demand. With sparse sampling, compare changes over observed intervals.
  Leave peak dates unresolved when the data cannot locate them.
- **Magnitude.** Compare stocks, changes between samples, cumulative
  fluxes and treatment differences in physical units. Report uncertainty
  in forcing and measurements. Distinguish prescribed inputs from
  independently predicted responses.

Aim for agreement within ±50% most of the time. Report the fraction of
positive observations with |simulated − observed| / observed ≤ 0.50
for each quantity, along with the largest miss. This is a diagnostic.
A reversed seasonal response warrants investigation even with complete
coverage. A missed sampling date can be consistent with a plausible
event when timing is uncertain and the integrated response agrees.
Use an absolute tolerance tied to analytical resolution for zeros.
Keep one parameter set across dates and distinguish fitted from
withheld observations.

Daily mass closure, nonnegative stocks and donor limits still apply on
every step. Keep exact regression checks on the historical calculations
below. Their counts have not changed. For example, the wheat fit covers
20/24 residue C increments (83%) and 4/6 live fertilizer N observations
(67%). The [independent field check](../20261212_surface_field/package.md)
shows why direction matters even when both sampling dates fall in range.

Starting point is Rust 880784d, Forest archive 4c46152c and comparison
build f0ce3349e. That Forest build predates the calibration table. Existing manifests
preserve their previous reaction and defaults.

## Runtime inputs

Set `model = "coupled"` in the existing `[denitrification]` section
of the schema 1 manifest. Add any subset of the keys under
`[denitrification.coupled]` in that file. They apply to all OFEs, layers
and days. Keep the stock and soiln rate fields for their respective
models. Neither controls this reaction. See the [default example](../../user-guide.md#water-quality-on-continuous-hillslopes).

| Key | Default | Meaning |
| --- | ---: | --- |
| decay_multiplier | 1 | Nonnegative multiplier on the crop's daily residue decomposition coefficient. Activity applies afterward and the daily fraction cannot exceed one. Fresh P follows residue loss. |
| efficiency | 0.4 | Potential fraction of processed C incorporated into microbial biomass. Mineral N supply limits actual growth. |
| microbial_cn | 8 | Positive kg C per kg microbial N, used for demand, respiration and all live C accounting. |
| turnover_rate | 0.05 | Fraction of opening live biomass turning over per day at full activity. |
| turnover_return | 0.5 | Fraction of turnover N returned as ammonium before uptake. The rest enters active organic matter. |
| fresh_retained | 0.2 | Fraction of released fresh N that enters active organic matter. |
| ammonium_share | 0 | Fraction of remaining fresh mineral N credited to ammonium. The rest enters nitrate. |
| gas_rate | 0.08 | Nonnegative multiplier in the daily denitrification exponent, per percentage point of soil C at unit thermal and moisture response. |

Fractions accept 0 through 1 inclusive. Inputs must be finite. Multipliers
and microbial C:N have an upper limit of f32::MAX, with C:N at least
f32::MIN_POSITIVE. These numerical limits do not define plausible values.
Residue C remains 44% of dry mass. The optional WEPP_WQ_CARBON_FILE
still tracks only incorporated residue, live and unresolved turnover C.
It cannot predict total soil respiration by itself.

## One calibration across three wheat doses

[Qiu et al. (2015)](https://doi.org/10.1080/00103624.2015.1044112),
[Figures 2, 3 and 6b and sampling methods](https://iarrp.caas.cn/en/docs/2021-07/20210709144816727926.pdf).
The [nitrate data](../20261212_nitrate_dilution/qiu.csv) and
[24-hour CO₂-C rates](respiration.csv) are approximate manual readings.
Units are mg nitrate N/kg, nitrate atom % ¹⁵N and mg C/kg/day. For total
CO₂-C the comparison adds the observed no-straw control on that date to
the simulated residue flux. This assumes an additive background and ignores
priming. The residue comparison subtracts the control from the observation.

[Results](scores.csv) for 1,000, 2,500 and 5,000 mg added C/kg at days
1, 3, 7, 14, 21, 28, 42 and 56. All dates and doses share one parameter
set. Counts are individual points meeting the ±50% target.

| Quantity | Defaults | [Wheat fit](wheat.toml) | Worst fitted error |
| --- | ---: | ---: | ---: |
| Nitrate N | 20/24 | 24/24 | 36.5% |
| Total CO₂-C using observed background | 0/24 | 24/24 | 49.9% |
| Nitrate atom % | 20/24 | 24/24 | 41.7% |
| Residue CO₂-C increment | 0/24 | 20/24 | 153.9% |
| Fertilizer N in live biomass | 2/6 | 4/6 | 73.6% |

The first three rows were fit. The last two are additional diagnostics.
The biomass comparison uses the prior approximate [tracer observations](../20261212_litter_supply/wheat.csv)
on days 14 and 56. The initial mineral label follows Table 2. The isolated
core starts with zero live biomass and no native mineralization, as in the
[earlier control](../20261212_preincubation/package.md). Its label accounts
only for fertilizer starting in mineral pools. The pre-incubation study
explains why absolute live label is uncertain. The tracer is a diagnostic
of the calibration tool. The hillslope executable does not simulate ¹⁵N.

[All predictions](predictions.csv) include the four residue increment
misses at low dose on days 1, 42 and 56 and high dose on day 7. The
closest total-C pass, 21.55 against ~43 at high dose on day 7, is sensitive
to graph rounding. The fitted efficiency of 0.852 and C:N of 14.38 are
high relative to the original settings. This demonstrates tuning capability
on the selected data. It does not establish field validity or justify new
defaults. Keep the example local to this assay.

## Reproduction

```sh
cargo test --workspace --locked
cargo build --release --locked
work=$(mktemp -d)
python3 tools/calibrate_wheat.py "$work/fit"
python3 tools/replay_coupled_decks.py ../wepp-forest "$work/default"
python3 tools/replay_coupled_decks.py ../wepp-forest "$work/tuned" --calibration "$work/fit/wheat.toml"
```

The [search](../../../tools/calibrate_wheat.rs) uses the production
coupled transfers and oxidation fractions from the Rust host. It uses
the previous 0.05/day crop rate and 80 mm assay geometry, 18 °C,
50% water-filled pore space and 0.95% straw N. A fixed seed drives 80
restarts of 1,500 trials. The objective penalizes squared relative error
beyond 49.9%, with small penalties on error and departure from selected
defaults. The extra 0.1 percentage point is a rounding margin. Search
bounds are in the driver. The driver rounds to six decimals, reruns the
reported values and checks all 72 primary points at 50%. Daily total N,
label and C must close within 1e−9 in assay units.

[Deck balances](carbon-summary.csv) use the actual manifest reader. The
two pesticide-treated histories close within 1.51e−13 kg C/ha per layer-day.
Indian Head has 900.96 kg C/ha in unresolved turnover, so interpreting
that C as stable or mobile would be premature. The run with carbon output
disabled reproduces the tuned daily, ledger and layer files byte for byte.
Stock and soiln reject the new table. Both default coupled histories and
22 legacy ledgers reproduced prior outputs. The 2,044 native vectors
matched within 7.55e−15. Workspace tests passed (274 passed, one ignored).

Next test an independent series with measured residue-derived respiration
and biomass C and N before recommending a transferable parameter set.

## Forest study backport

Local Forest f767af1edc9992eb7ac087f95e8a09069203f435 on
study/coupled-n-20261212 accepts the table and optional carbon path.
See its same-named package for builds, regression results and wheat
verification against Rust 932783a. The fitted Forest reaction matched
the Rust assay within 4.27e−14 using the same oxidation fractions.
To compare both hosts, set FOREST to that checkout and HILL to its
newly built WQ hillslope executable. Use the fit directory from above.

```sh
python3 tools/replay_coupled_decks.py "$FOREST" "$work/paired" --native "$HILL" --native-carbon
python3 tools/replay_coupled_decks.py "$FOREST" "$work/paired-fit" --native "$HILL" --native-carbon --calibration "$work/fit/wheat.toml"
```

The replay checks native chemistry with the writer disabled and enabled.
Each native carbon-comparison.csv reports kg C/ha by OFE, layer, year
and Julian day at the largest absolute daily difference. Period values
use initial opening, final stocks and accumulated fluxes. The two
single-OFE pesticide cases cover 2005–07 Grand Lake and 2017 Indian Head.

Grand Lake fitted respiration was 63.504048 in Forest and 63.504058 in
Rust, with a peak difference of 1.68e−7 on 2005 day 138 in layer 1.
Indian Head respiration was 132.262366 and 176.648157. The largest
layer-day gap was 0 versus 0.685161 on 2017 day 244 in layer 2.
On day 241 Rust distributed 367.032170 kg C/ha of dry root carbon
across eight layers on termination. Forest has no separate root
transfer in its WQ harvest routine. Trace root fate in the physical
host before changing either placement or calibration. Existing defaults
and the original Rust reaction remain unchanged.

## Indian Head termination trace

**Parent failure, subsequently corrected below.** At OFE 1 on 2017-08-29
(day 241), incorporated dead roots must enter the coupled residue stock
once. Forest's physical host records a positive shallow dead-root input
while the chemical host receives zero. The carbon ledger can close
because the input is missing on both sides of its accounting boundary.

Full-year replays used Rust 95e1bab and Forest f767af1ed, soil 7778,
the synthetic June 8 pesticide application and unmodified p2.run options.
The layer carbon CSV uses 16 decimal places in scientific notation.
Physical traces below retain the printed single-precision values.

| Quantity at harvest | Forest fitted | Rust fitted |
| --- | ---: | ---: |
| Entering live roots, kg dry matter/m² | 0.0781111568 | 0.0834164 |
| Of which upper 15 cm, kg dry matter/m² | 0.0338298157 | 0.036333103 |
| Previous rooting depth, m | 1.21988809 | 1.2198881 |
| Total entering root C, kg/ha at 44% | 343.68909 | 367.03217 |
| WQ root C received, kg/ha | 0 | 367.03217 |

This is the only root input day, so daily and annual totals coincide.
The largest individual layer discrepancy is 60.174742 kg C/ha in layer 7.
At defaults the respective total live root C stocks are 357.04257 and
367.16566 kg/ha. The same missing transfer occurs.

* Forest src/resup.for lines 392–405 inserts RTM15 into RTM(1) and
  clears RTMASS and its depth classes. Total RTM rises from 0.222815156
  to 0.256644964 kg/m², confirming the shallow addition independently.
  The upper 15 cm alone represents 148.85119 kg C/ha. The deeper
  194.83790 kg C/ha is outside RTM's shallow accounting.
* src/contin.for lines 1425–1445 passes the already cleared live roots
  and zero burial. SMRM is separate from RTM. In the assembled
  harvestKillOperation.f90, wq_harvest_phase=1 suppresses newResidue.
  Soil residue stays at 34.1674309 kg dry matter/ha through this call.
  Plant N and P are 52.0706100 and 10.1198225 kg/ha. Yield removes
  35.5839691 and 5.87135506. All remaining N and P enter top-layer
  fresh pools, including the nutrients associated with the roots.
* Rust annual.rs transfers shallow and deeper roots to physical residue.
  wq/reaction.rs uses prior live roots once, with no burial that day.
  It returns 3.325493 kg N/ha and 0.953863 kg P/ha to rooted layers
  and the balance to surface residue. Its uniform depth weighting
  also needs review. The upper 15 cm gets about 45.13 kg C/ha
  by depth versus 159.87 kg C/ha in the physical shallow stock.

The proposed correction was to capture the outgoing Forest root cohorts
before reset, keep burial separate and test the transfer against the
host's own masses. The Rust check uses the same depth bands.
Avoid using the Rust total as the Forest target. Stocks already differ
entering harvest. No rate or host changes were made during this trace.

### Reproduce the boundary trace

Use the two native-carbon replay commands above and the library build in
the Forest package. Set RUST and FOREST to the revisions above, LIB to
the assembled uninstrumented Forest library directory, and work to the
paired replay directory. Apply the [trace patch](roots.patch) only in
scratch. The four traced chemistry budgets and four carbon files matched
their respective uninstrumented runs byte for byte.

```sh
set -e
export PATH=/usr/bin:/bin:$PATH
t=$(mktemp -d)
cd "$FOREST"
mkdir "$t/src" "$t/rust"
cp -r fpm-src "$t/"
cp src/{*.for,*.f90,*.inc,*.c,makefile} "$t/src/"
cp -r src/{wepp_wq,includes_watershed,includes_hill} "$t/src/"
cp -r "$LIB" "$t/lib"
cp -r "$RUST"/{Cargo.*,examples,src,third_party} "$t/rust/"
patch -d "$t" -p1 < "$RUST/docs/work-packages/20261212_coupled_calibration/roots.patch"
cd "$t/lib"
gfortran -ffree-line-length-none -O2 -c SRC/harvestKillOperation.f90
ar r libweppwq.a harvestKillOperation.o
make -C "$t/src" -j10 FC=/usr/bin/gfortran LINKER=/usr/bin/gfortran WQ_LIBDIR="$t/lib" wepp_hill
cd "$t/rust"
cargo build --locked --release
for mode in paired paired-fit; do
    base="$work/$mode/indian_spray"
    dest="$t/$mode"
    mkdir -p "$dest/output"
    cp -r "$base-native/runs" "$dest/"
    cd "$dest/runs"
    export WEPP_WQ_CONFIG="$PWD/p2.wq"
    WEPP_WQ_BUDGET_FILE="$dest/ledger.csv" WEPP_WQ_CARBON_FILE="$dest/carbon.csv" "$t/src/wepp_hill" <p2.run >../log
    WEPP_WQ_BUDGET_FILE="$dest/rust.csv" WEPP_WQ_CARBON_FILE="$dest/rustc.csv" "$t/rust/target/release/wepp-forest-rs" run p2.run >../rustday 2>../rustlog
    cmp ../ledger.csv "$base-native/ledger.csv"
    cmp ../carbon.csv "$base-native/carbon.csv"
    cmp ../rust.csv "$base/ledger.csv"
    cmp ../rustc.csv "$base/carbon.csv"
    grep -E 'ROOT_|TO_WQ|HARV_' ../log
    cat ../rustlog
done
```

## Corrected root transfer

Forest d636f4e43c2ac2eb9993b7c80d25e957a4d5d393 on the local
fix/coupled-roots-20261212 branch captures the outgoing stand before
RESUP or PTGRA clears it. See its docs/work-packages/20261212_coupled_roots
for the production driver and parent failure. Rust parent a229aa9
used uniform rooting depth. A search of openWEPP ce22bcd found no
RTPART or RTM30 routine to reuse.

Rust now carries the INIT1 and RTPART mass increments in the first
three bands. The remaining root mass lies below 60 cm. Coupled WQ
takes a snapshot before the growth step and uses it only when the
physical crop transfers roots to dead residue. It assigns each band
by overlap with active layers down to the root front. With no positive
depth, positive mass goes to the first layer. The root share of retained
N and P follows the same weights, using dry mass after yield removal.
Forest keeps remaining shoot nutrients in the top layer and Rust
keeps them on the surface. Stock and soiln retain their previous paths.

Run the paired commands above with the corrected checkouts. The replay
checks each model against its own measured entering stocks on the
archived Indian Head deck. The Rust regression also uses the five-layer
Forest driver inputs and checks the same output mass to 0.0001 kg/ha.
At the fitted settings, the first 10 cm receive 99.234126 kg C/ha in
Forest and 106.577103 in Rust. The corresponding upper 15 cm stocks
are 148.851189 and 159.865654. No root C enters on any other date.

Full 2017 OFE 1 comparison in kg/ha at CSV precision of 16 decimal
places in scientific notation, rounded here. Peak C differences are
per layer. Gas includes NH₃.

| Setting and quantity | Forest period | Rust period | Peak Julian day and layer | Forest day | Rust day | Absolute gap |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Default root C | 357.042572 | 367.165661 | 241 L1 | 103.417781 | 106.619502 | 3.201721 |
| Fitted root C | 343.689090 | 367.032170 | 241 L1 | 99.234126 | 106.577103 | 7.342977 |
| Default respired C | 704.169342 | 713.104149 | 241 L2 | 1.957002 | 2.160540 | 0.203539 |
| Fitted respired C | 198.992046 | 208.189902 | 241 L2 | 0.828723 | 1.145229 | 0.316506 |
| Default N gas | 90.489048 | 90.497557 | 167 | 0.647098 | 0.656098 | 0.009000 |
| Fitted N gas | 82.279865 | 82.216043 | 255 | 0.016900 | 0.007134 | 0.009766 |

The fitted respiration gap fell from 44.385791 to 9.197856 kg C/ha.
The verification criterion was agreement with physical stock transfers
and closure. Grand Lake has no root input. Both pesticide histories
passed with the writer on and off. Wheat scores, predictions and
settings were byte-identical, as were 19 Rust and nine native legacy
ledgers. All 2,044 isolated reactions still agree within 7.55e−15.

The locked workspace passed 276 tests. The one ignored agricultural
sediment test passed separately with the [paired corpus](../20261212_sediment_delivery/package.md).
The 25 agricultural schedules, harvest checks and contour control passed.
All 136 native WQ tests and the 36-case watchlist passed. See the Forest
package for broader regression failures reproduced on its parent.

**Next investigation.** Trace the root mass difference before termination.
In the three-year annual control staged by tools/replay_wq.py, switching
p1.wq to coupled and replaying from 2005 yields 13.923722 kg root C/ha
in Forest and 54.211011 in Rust on 2006 day 227. The corresponding
silage control yields 14.136271 and 53.641684. Check crop growth and
entering stress first. Independent N and C validation remains open.

## Winter wheat stress reset

**Original Forest defect trace.** Rust 5e83066597db141552d389ab0b76bc2ceebe80e6,
Forest d636f4e43c2ac2eb7ac087f95e8a09069203f435 and published WEPP-WQ
f2a99bf7906db066763f27a8f0bbb65ce84750c3. The assembled SRC/chemical.f90
lines 109–113 retain the upstream day-of-year comparison at lines 94–98.
It sets both growth multipliers to 1 whenever today exceeds the harvest
day number. For winter wheat planted on day 288 and harvested the following
day 227, this overrides nutrient limitation during live autumn growth.

The first override that changes a value is 2005-10-24, Julian day 297,
OFE 1 in both annual and silage controls. The top-level crop is type 3,
WQ crop 1 (WWHT). Shoot and root dry mass agree to printed precision at
0.0005826234 and 0.00011652469 kg/m². Root depth is 0.0417628 m.
Forest has 0.106912769 kg N/ha for demand of 0.418875068. Its own
computeNutrientStress returns zero. The reset changes N from 0 to 1
and leaves P at 1. Rust has 0.110586076 kg N/ha in the annual case
and 0.110151851 in silage, with demand 0.418875064. It retains zero
N growth permission in both. An actively growing crop must carry its
computed stress into the next growth call, including across New Year.

On day 298 the native GROW call uses 1 for N while Rust uses 0.
Both reach 70.85 heat units. Forest root mass rises to 0.000181383599
kg/m². Rust stays at 0.00011652469. By day 365 the annual case has
0.00113106577 versus 0.00028157354 kg/m². The direction reverses
in spring. Largest winter crop root stock gaps occur on 2006 day 226,
0.00316448230 versus 0.012320684 kg/m² in annual and 0.00321278884
versus 0.012191292 in silage. These are stocks, so the period flux
comparison is the single day 227 root C transfer recorded above.
The trace proves the first growth divergence. Attribution of the final
gap requires a corrected replay. No physical or chemical rates changed.

### Reproduction

From the Rust checkout, set FOREST to the local root fix and WQ to
the WEPP-WQ repository. Keep the unmodified hourly wepp_ui.txt,
pmetpara.txt, snow.txt, soil 9003 and other staged inputs. Use the
default coupled settings. The [trace patch](winter-trace.patch) adds
writes only. Both hosts reproduced their original budgets and carbon
files byte for byte over all 1,095 days of both controls.

```sh
set -e
export PATH=/usr/bin:/bin:$PATH
t=$(mktemp -d)
mkdir "$t/src" "$t/rust"
cp -r "$FOREST/fpm-src" "$t/"
cp -r "$FOREST"/src/{*.for,*.f90,*.inc,*.c,makefile,wepp_wq,includes_watershed,includes_hill} "$t/src/"
cp -r src examples third_party Cargo.* "$t/rust/"
bash "$FOREST/tools/build_wepp_wq_library.sh" "$WQ" "$t/lib"
patch -d "$t" -p1 <docs/work-packages/20261212_coupled_calibration/winter-trace.patch
(cd "$t/lib" && gfortran -O2 -g -fbacktrace -fcheck=bounds -ffree-line-length-none -finit-local-zero -ffpe-trap=invalid,zero,overflow -I"$FOREST/src" -Itoml-build/include -c SRC/chemical.f90 && ar r libweppwq.a chemical.o)
make -C "$t/src" -j10 FC=/usr/bin/gfortran LINKER=/usr/bin/gfortran WQ_LIBDIR="$t/lib" wepp_hill
(cd "$t/rust" && cargo build --locked --release)
PYTHONPATH=tools python3 -c 'import sys; from pathlib import Path; from replay_wq import stage; stage(Path(sys.argv[1]),Path(sys.argv[2]))' "$t/decks" "$FOREST"
for case in annual silage; do
    runs="$t/decks/$case/runs"
    sed -i 's/model = "stock"/model = "coupled"/' "$runs/p1.wq"
    for host in forest rust; do
        dest="$t/$case-$host"
        mkdir -p "$dest/output"
        cp -r "$runs" "$dest/"
        cd "$dest/runs"
        export WEPP_WQ_CONFIG="$PWD/p1.wq" WEPP_WQ_BUDGET_FILE="$dest/ledger.csv" WEPP_WQ_CARBON_FILE="$dest/carbon.csv"
        if [ "$host" = forest ]; then
            "$t/src/wepp_hill" <p1.run >../log 2>&1
        else
            "$t/rust/target/release/wepp-forest-rs" run p1.run >../daily 2>../log
        fi
    done
    grep -E 'RESET +2005 +297|GTRACE +1 +29[78] ' "$t/$case-forest/log"
    grep -E 'GTRACE +1 +29[78] ' "$t/$case-rust/log"
done
```

### Winter stress correction and Rust check

Forest fix d86530c2290641ca5a18e12e1d2b100eb21111fc merged into
the remote default at 5347dd7f61095e4d633cb04dafdea3f4d7745545,
parent 4c46152ccd91a7de8a55fc417b9dbc20814c527e.
The [Forest reproducer](https://github.com/wepp-in-the-woods/wepp-forest/blob/5347dd7f61095e4d633cb04dafdea3f4d7745545/docs/work-packages/20261212_winter_wq_stress/package.md)
records the corrected biomass guard, three parent failures, the fixed
results and six paired histories. Only the winter correction landed
in Forest. Coupled calibration remains a local study.

Reviewed Rust 48aecf78c0970acbf7c713a676ad2b941a01de14.
The crop calculation in continuous/wq/reaction.rs sets the current
multipliers. Simulation::stress takes the smaller N and P factor.
continuous/mod.rs supplies that limit to the next growth call, and
annual.rs handles a season spanning January 1. No runtime change was
needed. The new day 298 test supplies identical weather and plant
state for both limits and reproduces both native root masses above.
The annual and silage replays now check N limitation on days 297,
365 and the following January 1.

For the exact native fixture years 1–3, run the Rust release executable
with `run p1.run` from a fresh copy of each Forest test's runs directory,
with a sibling output directory, WEPP_WQ_CONFIG pointing to p1.wq and
WEPP_WQ_BUDGET_FILE pointing to a new ledger. On OFE 1, year 1 day 297,
Rust plant N is 0.019637, 0.129600 and 0.002928 kg/ha respectively for
stock, soiln and depleted P, against demand 0.418875. The resulting
N and P factors agree with corrected Forest in all three cases despite
different plant stocks. Depleted P has 0.004120 kg/ha against 0.036584.

Run from this checkout with FOREST set to the merged checkout and
HILL to its WQ-enabled wepp_hill. The replay tool reads its archived
inputs from the pinned parent.

```bash
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_wq.py "$FOREST" "$(mktemp -d)/replay" --native "$HILL" --washington
```

277 tests passed. The ignored agricultural sediment case passed separately
with WEPP_AG_PAIRED and `cargo test --release --locked --test ag_sediment -- --ignored`.
All 22 Rust histories and invalid-input checks passed.

For the local coupled trace above, change the final stress reset predicate
in scratch SRC/chemical.f90 to `bio_ms(iofe) <= 0.0` before recompiling
and relinking. Replay from 2005 day 1. The corrected day 298 root mass
is 0.00011652469 kg/m², matching Rust. Sum root_c over layers on OFE 1,
2006 day 227, in kg C/ha.

| History | Local Forest before | Local Forest corrected | Rust |
| --- | ---: | ---: | ---: |
| Annual | 13.923722 | 13.288810 | 54.211011 |
| Silage | 14.136271 | 14.136099 | 53.641684 |

The spring gap persists. Next compare entering mineral N, plant stocks,
root access, demand and uptake on the first spring day that growth
permission diverges. Keep the ±50% calibration test tied to observations.

## Missing winter wet deposition

**Original Forest defect trace.** Rust 1540b9d5, Forest default
5347dd7f61095e4d633cb04dafdea3f4d7745545 and WEPP-WQ f2a99bf7.
The earlier [snow comparison](../20261212_wq_hunt/package.md) involved
storage. This reproducer requires zero snow water on both adjacent
end-of-day reports, no irrigation and all precipitation delivered as
liquid at water report precision (0.01 mm).

First such failure on the annual control, OFE 1, is 2005-02-13, day 44.
p1.cli gives 2.3 mm and temperatures 4.5 and −12.4 °C. H1.wat.dat
reports 2.30 mm each for P and RM. Method 1 at 2 mg nitrate N/L and
zero ammonium must credit 0.01 × 2 × 2.30 = 0.046 kg N/ha exactly
once. The ledger reports zero. In src/contin.for:877–906 WINTER routes
liquid through wmelt and the host clears rain. At line 1436 the host
passes rain to initializeChemicalSimulation, which converts that zero
to mm. computeAtmosphericDeposition therefore sees zero precipitation.
This omission can coexist with perfect closure against recorded inputs.

From the Rust root use the merged WQ-enabled HILL and FOREST checkout.
The staging tool pins the fixtures at 4c46152c. Keep stock, soil 9003,
hourly UI and all staged sidecars. Both independent runs reproduced
the same 1,095-day ledger byte for byte.

```bash
run=$(mktemp -d)/decks
PYTHONPATH=tools python3 -c 'import sys; from pathlib import Path; from replay_wq import stage; stage(Path(sys.argv[1]),Path(sys.argv[2]))' "$run" "$FOREST"
mkdir -p "$run/annual/output"
(cd "$run/annual/runs" && WEPP_WQ_CONFIG="$PWD/p1.wq" WEPP_WQ_BUDGET_FILE="$run/annual/ledger.csv" "$HILL" <p1.run >../log)
python3 docs/work-packages/20261212_coupled_calibration/wet_input.py "$run/annual"
```

The filter finds 120 days with 5.364 kg N/ha missing in total.
The largest omission is 0.288 kg N/ha on 2007 day 293 (14.40 mm).
This count excludes snow storage and days with unmatched P and RM.

### Consequences for coupled wheat

Used the corrected local d636f4e43c2ac2eb9993b7c80d25e957a4d5d393
study described above. Scratch traces immediately before and after
computeNitrogenUptake and Rust uptake preserved both original ledgers
and carbon files byte for byte. First differing end-of-day N factors
precede spring. Units are kg N/ha. Each pair is Forest / Rust.

| Case and 2005 day | Entering plant N | Top nitrate | Uptake | N factor |
| --- | --- | --- | --- | --- |
| Annual 315 | 0.123375 / 0.199102 | 0 / 0.042444 | 0 / 0.038675 | 0 / 0.366035 |
| Silage 314 | 0.138317 / 0.206098 | 0 / 0.004438 | 0 / 0.004044 | 0 / 0.017397 |

Both hosts have 91.1221 mm of rooting in a 100 mm top layer and
0.4176865 demand. Rooted fraction times nitrate reproduces Rust uptake.
Day 314 delivers 2.10 mm of liquid and zero end snow. Rust credits
0.042 kg N/ha after uptake, available on day 315. Silage diverges
before that deposit. Earlier stock differences also matter.

To repeat the sensitivity, capture precipitation in mm immediately
before each Forest computeAtmosphericDeposition call with full history.
In a scratch Rust reaction.rs use those 1,095 daily values in place of
day.water[0] for deposition and set released to 1. Leave physical
water and pesticide inputs unchanged. Both cases then receive 9.620
instead of 19.144 kg wet N/ha. This deliberately suppresses real
inputs to isolate their effect. It is unsuitable for production.

| OFE 1 history | Forest | Rust | Rust with Forest deposition |
| --- | ---: | ---: | ---: |
| Annual uptake kg N/ha, 2005/297 through 2006/226 | 1.635553 | 5.041104 | 2.722217 |
| Silage uptake over the same interval | 1.739835 | 4.955666 | 2.640630 |
| Annual root transfer kg C/ha, 2006/227 | 13.288810 | 54.211011 | 20.837803 |
| Silage root transfer kg C/ha, 2006/227 | 14.136099 | 53.641684 | 20.252874 |

Largest daily uptake differences in that interval occur on 2006 day 89.
Forest takes zero and Rust takes 0.200527 annual and 0.200457 silage.
With matched deposition, the first N factor differences above 1e-5
move to days 338 and 336 respectively. The residual gap remains open.

### Winter deposition repair and Rust review

Forest parent 5347dd7f61095e4d633cb04dafdea3f4d7745545,
[merged repair and production reproducer](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/docs/work-packages/20261212_winter_deposition/package.md).
The parent fails the snow-free day 44 check with zero wet N. The
corrected build records 0.046 kg N/ha. Running wet_input.py against
both annual histories gave 120 missing days before and zero after.

Reviewed Rust 01f7e39f7bb1ac882450113695542ad6d010c927.
continuous/mod.rs supplies total precipitation, ending snow water
and local liquid input in mm at water indices 0, 2 and 5.
continuous/wq/reaction.rs credits both ions on new precipitation,
adds dry inputs, mixes stored N and releases the liquid share.
Species::total includes the snow stock. No runtime change was needed.
The daily audit in tools/replay_wq.py now reconstructs retained N for
each OFE using the previous stock and water report, including across
New Year. Annual and silage check every wet input against 2 mg N/L
and verify 0.086 kg N/ha stored January 1 and zero held on day 44.

Run the workspace, release and Washington commands under “Winter
stress correction and Rust check” above with the new Forest host.
277 workspace tests passed, plus the separate agricultural sediment
case. All 22 histories and invalid inputs passed.

### Coupled sensitivity with both Forest corrections

For reproduction start with a scratch archive of local Forest
d636f4e43c2ac2eb9993b7c80d25e957a4d5d393. Apply the src changes for
winter stress and deposition from Forest 4c46152c through 86924d1f7728f2d5676e8e0584d0e38326ce1508.
In the local budget module import wq_snow_n from forest_wq_state and
add sum(wq_snow_n(:,ofe)) to species 1 stock alongside the existing
microbial term. Build the pair and repeat the uninstrumented annual
and silage runs with the default coupled manifest described above.
The research code remains local.

All 1,095 days were replayed. Wet N totals on both decks are
19.144000 kg N/ha for both hosts. The maximum daily difference was
4.41e-8 kg N/ha on June 13, 2007 (0.3140000403 and 0.3139999962).
Both native nutrient budgets passed. Root C is summed across layers
on OFE 1, 2006 day 227 in kg C/ha. Harvest N covers 2005–07 in kg N/ha.

| History | Forest root C before | Forest root C after | Rust root C | Forest / Rust harvest N |
| --- | ---: | ---: | ---: | ---: |
| Annual | 13.288810 | 47.440077 | 54.211011 | 17.371539 / 17.146889 |
| Silage | 14.136099 | 47.653086 | 53.641684 | 16.170103 / 15.940482 |

On annual day 315 of 2005 Forest still has 0.200 kg plant N/ha
(printed to 0.001) versus Rust 0.237777. N factors are 0 and 0.366035.
On silage day 314 these are 0.177 versus 0.210142 and 0 versus
0.017397. Next trace layer nitrate entering uptake and the prior
mineralization, immobilization and transport from day 296 onward.
Agreement between hosts cannot establish the ±50% observation target.

## Surface residue N and the autumn uptake gap

**Investigation complete.** Surface residue handling explains most
of the residual winter wheat root C difference in these two histories.
The coupled layer equations agree on shared inputs. No runtime changes
or parameter fits were made. The coupled Forest code is a local study.

### Reproduction

From the Rust root, supply a Forest repository containing **both** the
local study commit and the public merge, and a WEPP-WQ repository.

```bash
export TMPDIR=/home/workdir
bash docs/work-packages/20261212_coupled_calibration/surface/replay.sh "$FOREST" "$WQ"
```

[The driver](surface/replay.sh) archives Rust 3c25b219, Forest
d636f4e43 plus both winter changes through 86924d1f7 and uses published
WEPP-WQ f2a99bf7. It stages the same annual and silage inputs from
4c46152c, OFE 1, soil 9003, hourly UI, unchanged sidecars, coupled
defaults and January 2005 through December 2007. It leaves the scratch
runs and [traces](surface/trace.patch) in the printed directory.
OPEN precedes crop and residue processing, POST precedes soil reactions,
and CLOSE follows deposition before transport. Columns after year and
Julian day are top nitrate, ammonium, fresh N, active N, microbial N,
plant N and (Rust only) surface N in kg N/ha.

The traced F and R ledgers and carbon files reproduced the original
untraced outputs byte for byte. [The report](surface/report.py) checks
dates, native budgets and Rust daily N residuals below 1e−10 kg/ha.
All 20 histories reproduced both files byte for byte in a repeat run.

### Where the difference enters

* January 3, 2005 is the first material nitrate difference. Both models
  enter with 1.109045 kg N/ha in the top 100 mm. Forest stays there.
  Rust surface N falls from 1.999462992 to 1.995645157. The 80% nitrate
  credit of 0.003054268 and 20% active organic credit of 0.000763567
  equal the surface debit. Nitrate reaches 1.112099409 before soil
  reactions. Air Tmax/Tmin are 10.8/−1.8 °C and topsoil is −6.18 °C.
  Rust plant.rs uses air and moisture to decay flat and standing cover.
  In wq/reaction.rs, State::crop transfers N before the soil temperature
  check in State::react. Forest tracks physical residue but has no
  corresponding surface N stock in its ledger. No N mass is lost from
  either declared budget. The models use different boundaries.
* April 13, day 103, is the largest daily top-layer microbial growth
  difference for both cases. Before reactions nitrate is 0.052916
  versus 0.206484, fresh N is 2.713069 in both, microbial N is 3.999714
  in both and ammonium is zero. Forest and Rust grow 0.608621 and
  1.766723 kg C/ha respectively. Full-period top-layer growth sums
  to 217.626466 versus 245.853387 annual and 204.987855 versus
  233.034442 silage. [The identical-input check](surface/same.rs)
  replays all 4,436 actual Forest coupled_transfers calls through
  Rust LayerDay::configured. Fraction, turnover, release and both
  immobilization fluxes agree exactly. Maximum absolute gas difference
  is 2.03e−16 kg N/ha.
* October 24, day 297, both annual runs open with 0.256000 nitrate
  and 41.7628 mm roots. Rust releases 0.008796 nitrate before uptake.
  Multiplying available nitrate by the rooted fraction 0.417628 gives
  0.106913 Forest and 0.110586 Rust uptake. Rust POST nitrate is
  0.154210 versus 0.149087. By day 315 plant N reaches 0.237777
  versus 0.200317, crossing the growth threshold only in Rust.

### Controlled substitutions

F and R are the traced Forest and Rust controls. H leaves decay N on
the surface for the full run. C does so only on days with topsoil
temperature at or below zero. B leaves burial N on the surface while
dry residue still moves. S places retained shoot N in topsoil fresh N
at termination. All switches affect only scratch Rust nitrogen.
These are whole-history sensitivities. Later transfers draw on changed
stocks, so their effects cannot be added independently.

| Mode | Annual root C | Silage root C | Annual harvest N | Silage harvest N |
| --- | ---: | ---: | ---: | ---: |
| F | 47.440077 | 47.653086 | 17.371539 | 16.170103 |
| R | 54.211011 | 53.641684 | 17.146889 | 15.940482 |
| C | 53.283322 | 52.853112 | 17.136792 | 15.929243 |
| H | 47.490210 | 47.706981 | 15.701228 | 14.624748 |
| B | 61.202948 | 58.972927 | 17.803527 | 16.423695 |
| S | 52.644435 | 53.099293 | 16.978258 | 15.861194 |
| HBS | 47.436971 | 47.650820 | 15.694751 | 14.611191 |

Root C is the all-layer day 227 transfer in 2006 (kg C/ha). Harvest
N is the three-year sum (kg N/ha). Holding release only on cold days
removes about 14% of the annual and 13% of the silage root gap.
Holding it throughout leaves less than 0.06 kg C/ha difference in
each case but increases the harvest N discrepancy and strands N on
the surface. The annual H ending surface inventory is 3.103 versus
1.164 kg N/ha in R. This rules out choosing H on root agreement alone.

**Next action.** Check independent surface versus incorporated residue
observations for dry mass, N retention, mineral N and respiration.
Test whether surface decay should supply microbial demand before
crediting nitrate, with explicit C and N stocks and measured initial
residue composition. See the calibration goal above. These
model comparisons cannot determine a field-calibrated release fraction.
