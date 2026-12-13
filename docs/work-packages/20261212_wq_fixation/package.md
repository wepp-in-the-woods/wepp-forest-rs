# Pullman pea nitrogen fixation

**Investigated.** With Forest's entering state, the Rust routines
reproduce soiln year 9 day 208 uptake and fixation within 0.000002 kg
N/ha. Earlier nitrate supply explains the fixation gap on that day in
the [combined diagnostic](../20261212_wq_rotation/package.md#what-separates-the-histories).
The two full production histories still differ substantially. This
investigation added one regression and left production equations intact.

## Full histories and matched inputs

[Totals and peak dates](comparison.csv) cover OFE 1, 30 years starting
in calendar year 1. Nitrogen values are kg N/ha. The peak is the largest
absolute daily difference, earliest date on ties. Plant demand is a
stock target, so its period total is blank.

| Deck | Forest fixation | Rust production | Rust combined diagnostic | Rust with daily Forest inputs |
| --- | ---: | ---: | ---: | ---: |
| soiln | 1913.422 | 2209.351 | 1874.969 | 1910.055 |
| stock | 1944.617 | 2211.456 | 1911.890 | 1941.522 |

In **production**, the largest gap on each deck is 6 kg N/ha on year
6 day 208. In soiln, Forest already had 215.172 N in the plant against
a target of 213.213. Rust had 203.074 against 213.286, with only 0.042
taken up that day. This gives zero and the full daily cap respectively.
A change to the fixation curve cannot resolve the entering plant stock.

The **combined** replay uses the previous scratch substitutions for
residue placement, senescence, immobilization, daily nitrate transport
and surface exchange. It has its own evolving stocks. The **matched**
column instead resets the routine inputs from Forest each day. The
942 live, rooted pea days in each deck include every positive native
fixation event. The totals there measure local equation sensitivity.
They cannot be subtracted from the production gap to allocate causes
over 30 years.

## Year 9 day 208 in soiln

[Entering states](states.csv) include the ten nitrate pools, ordered
from the surface down. Water, field capacity and roots are mm. Biomass
is kg dry matter/ha. Heat is the fraction of potential heat units.

| Quantity | Forest | Rust combined | Rust production |
| --- | ---: | ---: | ---: |
| Root depth | 614.925 | 614.925 | 614.925 |
| Profile liquid water | 358.827 | 358.827 | 357.465 |
| Profile nitrate | 61.234 | 63.447 | 2.604 |
| Opening plant N | 176.358 | 174.337 | 170.634 |
| Target plant N | 178.723 | 178.723 | 178.575 |
| Nitrate uptake | 0.999918 | 1.159548 | 0.090009 |
| Fixation | 1.104129 | 2.609178 | 6.000000 |

The combined plant began day 190 within 0.00004 kg N/ha of Forest.
Both fixed 6 per day through day 207 inclusive, adding 108 each.
Forest took up 6.245716 from soil over those 18 days and the combined
run took up 4.225334. Opening plant plus uptake and fixation agrees
with the day 208 opening within 0.000008 in Forest and 1e-10 in Rust.

The vertical distribution matters. At the start of day 190 roots
reached 322.688 mm. The combined run had 0.353 less nitrate in layer
one. On day 198 roots reached 449.690 mm, exposing about 25% of layer
four. That layer held 3.598 in Forest and 2.043 in the combined run.
The extra 1.958 in layer five remained below the roots. When roots
crossed 600 mm on day 208, the combined run took up 0.160 more that
day, still leaving a larger deficit.

With the Forest inputs the accessible supply equals the first four
pools plus 14.925/200 of the fifth pool. Uptake gives 0.999918,
leaving 1.365134 demand. Water limits fixation by a factor of 0.808807.
Heat and nitrate are nonlimiting. Rust gives 1.104130, Forest 1.104129.
The regression checks root access, conservation of soil plus plant N,
zero demand and the 6 kg N/ha/day bound.

## Remaining differences on matched inputs

Maximum absolute daily uptake differences were 0.00000139 or less.
Largest fixation gaps were 0.267156 on soiln year 21 day 183 and
0.192769 on stock year 18 day 184. Two known equation choices account
for these differences.

- At 114.866 kg N/ha after uptake on soiln year 21 day 183, Rust uses
  the [existing linear decline](../20261212_wq/package.md#decisions-and-follow-up)
  from 100 to 300, giving 0.92567. The assembled Forest library uses
  `1.5 - 0.0005 * nitrate` in this interval. Its unit cap yields 1.
- The early growth factors use slopes 1/0.15 and 6.67 respectively.
  Recomputing fixation with both native factors on the matched Rust
  uptake results reduces the maximum absolute gap to 0.00000127 or
  less (`matched_native_factors`). This is an arithmetic check. The
  [previous full diagnostic](../20261212_wq_rotation/package.md#what-separates-the-histories)
  changed the 30-year soiln sum by less than 0.01 when substituting
  those factors. No evidence here warrants changing either equation.

## Why nitrate diverges in the combined diagnostic

The original combined experiment moves harvest N and P into the top
layer but leaves dry root placement and residue decay unchanged.
Forest refreshes soil residue from the physical host in
`initializeChemicalSimulation`. Rust retains a separate residue stock
in the chemistry state. The stock controls the C:N and C:P limits on
fresh mineralization and contributes to the soiln gas calculation.

On soiln year 1 day 227, Forest had 591.9995 kg dry matter/ha in the
top layer before mineralization. The combined Rust run had 1036.3711.
The next opening profile nitrate was 0.190479 in Forest and 0.148111
in combined Rust. Giving the combined calculation Forest's daily dry
residue brought that opening to 0.190486.

| Residue substitution | soiln fixation | stock fixation |
| --- | ---: | ---: |
| Forest reference | 1913.422 | 1944.617 |
| Combined, original dry stocks | 1874.969 | 1911.890 |
| Combined, substitute on year 1 day 227 only | 1875.205 | 1912.061 |
| Combined, substitute every day | 1911.043 | 1941.803 |
| Production, original dry stocks | 2209.351 | 2211.456 |
| Production, substitute every day | 2184.402 | 2182.227 |

Under the daily substitution in the combined run, the soiln layer-four
nitrate difference at year 8 day 156 fell from −2.4543 to +0.0002.
By year 9 day 208 the entering plant deficit relative to Forest was
0.00756 instead of 2.02042. Fixation was 1.110275 against 1.104129.
The one-day substitution barely changes the 30-year result. Applying
daily substitution alone to production leaves gaps of +270.980 and
+237.611. The response depends on the other model choices.

**Decision.** Keep the independent Rust stocks. Overwriting dry matter
from a different host breaks the continuity of the carbon inventory
and provides no independent validation. The next useful check is a
paired accounting of physical buried residue and chemistry dry matter
through the first harvest and following tillage, including roots,
incorporation and decomposition. Require an identifiable loss, duplicate
credit or unit error before changing production behavior.

## Reproduction and verification

Rust parent `c27dce6f1acf709addb07d0cc1abcf005b63466f`. Forest
`86924d1f7728f2d5676e8e0584d0e38326ce1508` with patched WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`. The openWEPP
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` crate search found no
corresponding fixation code. The [pinned build and replay](../20261212_wq_parity/package.md#reproduce)
use deck archive `4c46152ccd91a7de8a55fc417b9dbc20814c527e`.
Preserve each Pullman manifest, management, fertilizer rates and
sidecars. V7778, soil 68563, `ksflag=1`, saturation override 0.75,
footer `1 10000.0 0.01`, hourly balance, soiln 0.0096 or stock 0.0055.
The soil is an input assumption.

```sh
cargo test --locked --lib pullman_peas_fix_only_the_deficit_after_rooted_uptake
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_wq.py "$forest" "$work/pair" --native "$work/bin/wepp_hill" --washington
python3 tools/check_wq_rotation.py "$work/pair" "$work/budgets.csv"
diff docs/work-packages/20261212_wq_rotation/budgets.csv "$work/budgets.csv"
for file in comparison.csv first.csv; do
  diff "docs/work-packages/20261212_wq_parity/$file" "$work/pair/$file"
done
```

For the detailed traces, use scratch copies and the prior
[experiment protocol](../20261212_wq_rotation/package.md#trace-and-experiment-protocol).
Run each history from initialization. Match OFE, calendar year and
Julian day. Native REAL traces retain nine significant digits. Ledgers
use 17 significant digits.

1. In assembled `computeNitrogenUptake.f90` immediately after `deficitN`,
   save phuacc, bio_ms, wq_root_depth_mm, plantN, requiredUptakeN,
   profileWater, profileWaterFC, idc and each layer's bottomDepth,
   sol_no3 and soilWater. Sample uptake after the layer loop and
   fixation from the daily ledger. In Rust record the same state in
   `State::crop` directly before N uptake. Confirm ledgers unchanged.
2. For each native class 2 record with positive root depth and biomass,
   call Rust `concentration` using the pea tissue fractions 0.05, 0.03,
   0.02. Compare the resulting demand independently. For `uptake`
   use the native nonnegative deficit, measured layer thicknesses from
   successive depth differences, nitrate stocks, root depth and
   `ubn=20`. Supply the recorded liquid depths and preserve the profile
   field capacity sum. Call `fixation` with remaining demand and the
   post-uptake pools. Check the bounds and soil plus plant mass each day.
3. In a separate copy of `chemical.f90` record all soilResidue layers
   immediately before computeNutrientMineralization. Rebuild the library
   and host, rerun both histories and require identical native ledgers.
   In a scratch Rust copy copy the recorded dry masses into
   state.residue just before state.react, matching year and Julian day.
   Leave all nutrient pools and water forcing untouched. Repeat with
   the combined diagnostic each day, with the combined diagnostic only
   on the first harvest, and on production inputs each day. The CSV
   labels are `combined_native_dry`, `combined_native_dry_once` and
   `native_dry_only` respectively.
4. For the arithmetic check, substitute the two native factors above
   in the remaining-demand calculation while holding uptake fixed.
   Sum daily fluxes and retain both values on the maximum-gap date.

293 workspace tests passed, plus both fixture-dependent tests separately.
The release replay reproduced all 22 daily histories and 44 paired
ledgers byte for byte, including the Indian Head spray. The original
peak, first-difference and rotation budget reports matched.
