# Hillslope chemistry across rotations

**Investigation complete.** Matched inputs reproduce the tested grain,
silage, phosphorus stress and pesticide transport calculations. Full
histories still differ. Keep the explicit surface and root donors,
immobilization, rooted uptake and the recorded order of water withdrawals.
No new rate calibration, microbial model, watershed routing or wepppy change
was made. The grain and silage refactor preserved every production ledger.

## Scope and gates

Rust `dce79c0f5dc4b4a486ab93a68f2b53e7f5c093a4`, parent and diagnostic
source `538b2fb1e2a596be08c8bcfd064d4f35c83e4a92`. Forest
`86924d1f7728f2d5676e8e0584d0e38326ce1508` with its patched published
WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`. Deck archive
`4c46152ccd91a7de8a55fc417b9dbc20814c527e`. The openWEPP search at
`ce22bcd` found no corresponding Rust harvest or nutrient stress routine.

Use the [pinned build and full replay](../20261212_wq_parity/package.md#reproduce)
through the tile run. Then run from the Rust root in the same shell.

```sh
python3 tools/check_wq_rotation.py "$work/pair" "$work/budgets.csv"
diff docs/work-packages/20261212_wq_rotation/budgets.csv "$work/budgets.csv"
cargo test --locked --lib continuous::wq::reaction
cargo test --locked --lib pesticide_outlets_share_the_daily_mobile_pool
```

The full paired run checks all 22 histories and invalid inputs. The new
audit covers six single-OFE histories with 54 budget rows, including each
year of the first three-year Pullman rotation. Both Pullman decks run all
10,957 days. V7778, hourly, same soil and climate. The stock deck uses
0.0055 and the soiln deck uses 0.0096. They also differ in p2.man lines
16 and 28 and AN34 application rates in p2.chmmgt (379.11141224 and
329.6620976 kg product/ha). Compare each deck to its own native history.
Grand Lake annual and silage use V9003 hourly with stock 0.8. Indian Head
uses V7778 hourly with soiln 0.0006. Preserve all staged sidecars.
No soil profile was treated as independently verified.

[Budgets](budgets.csv) use kg per local hectare and OFE 1. Species 1 is
elemental N, 2 is elemental P and 3 is pesticide active ingredient.
Sum fluxes over the stated period. Use the first opening and final closing.
Positive residual means opening plus inputs exceeds closing plus outputs.
Both ledgers print 17 significant digits. Native chemistry mixes precisions,
Rust uses f64 over f32 physical state. Blank fields mean unavailable.
Forest excludes surface nutrients and returns harvest residue to fresh
soil pools. Rust includes the surface. Burial is an internal transfer.
The ledger audit independently checks plant stocks, cumulative harvest,
calendar continuity, common inputs and external closure. For Pullman the
change in nitrate, ammonium and snow N after day one must equal mineral
applications, deposition and mineralization less immobilization, uptake,
gas and dissolved exports. The mineral check uses the previous closing
pools and skips initialization. First-day whole inventories are checked.

## Harvest and carryover

[Harvest transfers](harvest.csv) cover 68 harvests with both N and P.
Dry weights are kg dry matter/ha. [Selected days](days.csv) show entering
mobile stocks (nitrate or labile P), uptake, stress and residue transfers.
The first Rust day has no prior printed mobile stock. Calendar years and
Julian days match across the two ledgers.

Pullman soiln, year 1 day 227, entering plant N 22.537323 Forest and
25.259453 Rust kg/ha. Both remove 80% (18.029860 and 20.207562).
Forest credits 4.507464 to top-layer fresh organic N. Rust returns
1.485850 to rooted layers and 3.566040 to the surface. The independent
root fraction is 911.9091 / (911.9091 + 3647.6365 − 1459.0546).
After surface decay and before harvest, 3.787009 remained. The closing
surface holds 7.353050. On year 2 days 95 and 100, 1.428594 and
0.475074 move from surface to soil. The second transfer precedes
fertilization. The first burial already starts with different nitrate
inventories (8.847669 Forest and 3.871568 Rust).

For matched inputs, allocate one crop, layer and OFE in a scratch driver
using the pinned library. Set wq_harvest_phase to 1, fresh pools to zero
and use the first Pullman soiln and Grand Lake silage rows from harvest.csv.
Set plantN and plantP to the Rust donor columns. Grain uses
wq_grain_kg_ha with cnyld 0.023 and cpyld 0.0022. Silage uses
wq_silage_kg_ha and the cut divided by entering biomass. Call
harvestKillOperation and read yieldN, yieldP, sol_fon and sol_fop.
The Rust test records all four pairs of single-precision results.
Both exports and remainders agree within 0.000002 kg/ha.
The grain N cap binds and the P grain composition binds. The silage
cut removes the same fraction of both nutrients.

## Nitrogen availability

Immobilization first debits 0.002170 kg N/ha on year 1 day 8. The
[earlier matched turnover check](../20261212_wq_hunt/package.md#residue-turnover-and-nitrate-transport)
separates the common fresh release from this donor-limited transfer.
The crop inventory already differs before the first harvest. Soiln
mineralization minus immobilization is +12.086, −19.862 and −13.432
kg N/ha in the first three years. Year 2 plant N at harvest is
113.098 Forest and 71.825 Rust. Year 3 fixation supplies 224.540
and 228.177 kg N/ha respectively.

Over 30 years Rust soiln stores 2156.635 kg N/ha more than it opened
with. Forest stores 474.643. Higher Rust inputs account for 295.929
of this difference, almost entirely fixation. Lower external losses
including harvest account for 1386.059. The remaining 0.0045 is
mixed-precision closure. Gross immobilization of 2178.155 is internal,
paired with 2257.517 gross mineralization. For stock the respective
inventory changes are 2222.306 Rust and 480.185 Forest. These are
model budget comparisons. They cannot determine field accuracy.

## What separates the histories

[Full-period comparisons and largest daily differences](experiments.csv)
give dates and both values for each diagnostic. Units are kg N/ha for
Pullman and kg P/ha for Indian Head. Ties take the earliest day.
Each experiment starts at initialization. See the
[unaltered daily peaks](../20261212_wq_parity/comparison.csv) for all
species and histories, including the spray.

| Pullman, 30 years | Harvest | Gas | Runoff | Bottom |
| --- | ---: | ---: | ---: | ---: |
| Soiln Forest | 2732.41 | 1191.60 | 269.50 | 40.68 |
| Soiln Rust | 2100.38 | 654.69 | 89.97 | 4.88 |
| Soiln top-layer returns only | 2220.76 | 766.43 | 211.47 | 5.50 |
| Soiln omit N immobilization only | 2727.34 | 1165.82 | 196.42 | 44.16 |
| Soiln combined diagnostic | 2732.41 | 1169.85 | 262.04 | 41.09 |
| Stock Forest | 2728.81 | 1193.52 | 255.25 | 233.76 |
| Stock Rust | 2186.78 | 648.92 | 85.06 | 21.84 |
| Stock combined diagnostic | 2728.69 | 1183.06 | 247.48 | 232.36 |

In the stock deck, most of the first-year harvest gap is already
explained by transport timing. Year 1 bottom N totals are 40.739 in
Forest and 7.851 in Rust. Daily mixing alone raises Rust to 40.612
and reduces harvest from 45.970 to 19.899 versus 18.550 in Forest.
The [day-one matched test](../20261212_wq_parity/package.md#pullman-nitrogen)
shows why. Daily mixing lets arrivals later in the day support earlier
withdrawals. Production Rust credits a recipient when its water arrives.
That preserves the carrier sequence and donor bounds.

In the combined diagnostic the largest daily harvest N differences
are 0.08266 soiln and 0.06225 stock. Annual agreement can conceal
offsetting daily errors. Soiln fixation still differs by 38.45 over
30 years. Substituting the native legume response changes that total
by less than 0.01. No adjustment to that curve is supported by this
experiment. The remaining differences have not been attributed to
a specific defect.

## Phosphorus and pesticide checks

In the Indian Head zero-soil-P treatment, the original surface P stock
is 1.279152 kg/ha. The first surface loss on 2017 day 48 releases
0.000072954 to labile P (80% of the loss). The other fifth enters
active organic P. Both withdrawals are limited to material actually
lost from residue. Plant P on day 132 is 0.000395479 Forest and
0.010399081 Rust. At common demand 0.015916196 kg P/ha, separate
calls to computeNutrientStress and Rust stress give 0 and 0.654032
for those two stocks. The stress calculation agrees.

Harvest P is 0.0027122635 Forest and 0.2406340037 Rust kg/ha.
Retaining surface P during decay alone lowers Rust to 0.00358218.
Removing the P root limit alone raises it to 0.24743453. Combining the
five P substitutions below yields 0.0027122640. The rooted donor test
and the surface mass split justify keeping both constraints. A zero
initial soil profile still has surface and buried nutrient donors.

Indian Head spray, 2017 day 159, 1 kg/ha × 0.75 delivery at LAI
0.170710862. After first decay the native canopy and soil contain
0.002334808 and 0.721867025 kg/ha. Rust gives 0.002334777 and
0.721861650. Forest uses 0.693 and Rust uses ln(2), which halves
parent mass after the specified half-life. Rust washes 0.000933911
from foliage on day 160. The day 165 event carries the entire runoff
export of 0.000405580 Forest and 0.000402417 Rust. The
[matched water and stock check](../20261212_wq_hunt/package.md#june-14-transport-repair)
gives 0.000405580 in both. Opening stock, decay and harvest are included
in budgets.csv. The remaining parent mass closes to 3.44e-8 kg/ha
in Forest and better than 1e-15 in Rust.

## Trace and experiment protocol

Run only in disposable source copies. The compiled native trace and the
unmodified Rust diagnostic branch each reproduced the corresponding
uninstrumented ledgers byte for byte.

* In assembled SRC/chemical.f90 record simulationYear, julianDay, iofe,
  plantN/P, sol_fon/fop in layer one and profile sums of sol_no3 and
  sol_labp after getCropNumber. Sample fresh pools again immediately
  before computeSoilTemperature. Their differences give harvest returns.
  After computePhosphorusUptake record plant stocks, stress and uptake
  sums. Read day 159 canopy and top soil after computePesticideDecay.
  Match the calendar year as first year plus simulationYear minus one.
  Native traces retain nine significant digits.
* In Rust State::crop record surface pools before and after the residue
  event loop, last biomass, prior shoot, root mass and yield. Record
  plant stocks before and after the harvest debit, root return and
  remainder before termination resets the plant. Check harvest plus
  both returns against the donor and check closing surface against
  the post-event stock plus shoot return. The selected days have no
  added or removed residue. Surface decay is the pre-event stock
  minus the post-event stock and burial. Mobile openings use the
  previous Rust ledger close. Preserve the original trace precision.
* For each experiment restart the same staged deck with the normal
  WEPP_WQ_CONFIG and a fresh WEPP_WQ_BUDGET_FILE. In reaction.rs,
  **place** directs all remaining harvest N and P into fresh layer one
  with unit weight, leaving physical dry roots unchanged. **hold**
  skips the nonharvest senescence transfer. **omit** passes zero N
  demand to decompose. **daily** uses the previous package's bulk
  nitrate calculation. **freeze** skips surface decay and burial
  events for both nutrients. Those five together are the combined
  Pullman diagnostic. **legume** uses the native 6.67 early growth
  slope and nitrate factor 1.5 − 0.0005 × nitrate between 100 and
  300 kg/ha with the native unit cap.
* For P limitation, **retain** skips only P surface decay, **nobury**
  skips only P burial, **proot** supplies a root depth beyond the
  profile for P uptake, **hold** suppresses senescence as above and
  **nomob** passes zero P immobilization demand to decompose. Skipped
  surface transfers leave nutrients in the surface stock. These
  interventions isolate individual effects and their interactions.
  None is a production switch or a proposed calibration.

## Verification and handoff

292 workspace tests and ten Python tests passed. Both ignored regressions
passed separately with the agricultural fixtures and newly staged tile
histories. Forest's check_wepp_wq_budget passed the six native histories.
The maximum absolute Rust daily residual across the full suite was
1.46e-11 kg/ha. The rebuilt release produced byte-identical daily and
species ledgers to the parent on all 22 histories (100,414 rows per
model), including the three-OFE and spray cases. The original paired
reports reproduce exactly. The changed Rust file passes rustfmt.
Workspace formatting reports the same four pre-existing differences in
src/impoundment.rs as the parent.

Close this scoped comparison. Retain the [baseline](../20261212_wq_baseline/package.md)
and these gates. For further attribution the largest soiln fixation gap
under the combined assumptions is year 9 day 208. Compare pre-uptake
mineral N, root depth and pea demand from the full history. Field
calibration and the watershed cutover remain separate work.
