# Pullman fresh organic nitrogen

**Hillslope chemistry audit closed.** With identical inputs the largest daily difference in
gross fresh N release was 0.000080 kg N/ha or less across both 30-year
histories. Net nitrate still differs because Rust immobilizes nitrate.
The full production runs also place harvest N in different pools.
The checks found no lost transfer, duplicate credit or unit error.
Production equations and parameters are unchanged.

## First harvest

OFE 1, year 1, Julian day 227, top layer. The comparison begins after
humus mineralization and ends before denitrification. Dry matter is
kg/ha. N stocks and transfers are kg N/ha. Gross is fresh N released
to nitrate. Net subtracts nitrate immobilized in this step only.

| Deck and run | Dry | Fresh N | Entering nitrate | Fraction decayed | Gross | Immobilized | Net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| soiln Forest | 592.00 | 5.979 | 0.012639 | 0.012717 | 0.060828 | 0 | 0.060828 |
| soiln Rust on Forest inputs | 592.00 | 5.979 | 0.012639 | 0.012715 | 0.060816 | 0.012639 | 0.048177 |
| soiln Rust production | 1042.18 | 1.571 | 0.021912 | 0.000100 | 0.000126 | 0.002261 | −0.002135 |
| stock Forest | 592.09 | 6.109 | 0.012614 | 0.013152 | 0.064278 | 0 | 0.064278 |
| stock Rust on Forest inputs | 592.09 | 6.109 | 0.012614 | 0.013150 | 0.064266 | 0.012614 | 0.051653 |
| stock Rust production | 1104.10 | 1.697 | 0.021870 | 0.000100 | 0.000136 | 0.002392 | −0.002256 |

On soiln the temperature and moisture factor is 0.622802 in Forest
and 0.623044 in Rust production. The P limit is 1 in both. The N
limit uses residue carbon divided by fresh N plus nitrate. This ratio
is 57.31 in Forest and 379.44 in Rust. Rust reaches the minimum decay
fraction. Changing just dry matter to Forest's value gives 0.000199
gross release. Changing just fresh N gives 0.018253. Changing both
gives 0.060989. These [single-step calculations](inputs.csv) hold the
other Rust inputs fixed and have no subsequent history.

Both routines credit 80% of decomposed fresh N to nitrate and 20% to
active organic N. Rust also moves existing nitrate to active organic N,
up to the smaller of entering nitrate and the positive carbon demand
shortfall times the decay fraction. On the matched soiln harvest this
uses all 0.012639 entering nitrate. The 0.060816 just released is still
present at exit. Forest finishes with 0.073467. This explains why
agreement on gross release does not establish agreement on net supply.

## Full histories

| Deck | Forest gross | Matched Rust gross | Production Rust gross | Production Rust immobilized | Production Rust net |
| --- | ---: | ---: | ---: | ---: | ---: |
| soiln | 2062.789 | 2062.722 | 1103.171 | 2178.155 | −1074.984 |
| stock | 2065.769 | 2065.700 | 1118.043 | 2249.278 | −1131.235 |

These are profile totals in kg N/ha for the fresh residue step. Active
humus, surface residue decay, uptake, gas and transport are outside
this balance. Negative net means a transfer from nitrate into organic
stocks. The matched totals sum independent calls on Forest inputs.
Their nitrate debits do not carry forward.

The largest daily production gross gaps occur in year 18 on day 227.
On soiln Forest releases 4.690105 and Rust 0.394232 across the profile.
The [harvest record](../20261212_wq_rotation/harvest.csv) shows plant
exports of 37.929 and 37.934. Forest returns 172.253 to top-layer fresh
N. Rust returns 39.772 to roots and 132.036 to the surface. At the
reaction boundary the top layer has 186.558 versus 21.675 fresh N.
Giving the Rust calculation only Forest's fresh N stock raises top-layer
release from 0.030372 to 4.691077. Stock shows the same response.
The largest net gaps follow on day 228, at 4.817 and 4.795 respectively.

Forest limits fresh turnover to layers 1 and 2. These decks supply no
Forest fresh N or dry matter below layer 2. In Rust production the
deeper layers release 294.175 and 298.168 and immobilize 582.562 and
602.671 respectively. On Forest inputs their fresh transfers are zero.
This comparison cannot validate the depth rule for other inputs.

## Reproduce and verify

Rust `0ba0b83e5d3c7fdeb1f2703f5b315022428f507e`, Forest
`86924d1f7728f2d5676e8e0584d0e38326ce1508`, assembled WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`, decks
`4c46152ccd91a7de8a55fc417b9dbc20814c527e`. Searching openWEPP
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` found no equivalent
fresh mineralization routine in the Rust crates.

Use the [pinned build](../20261212_wq_parity/package.md#reproduce)
and [Washington replay](../20261212_wq_fixation/package.md#reproduction-and-verification)
for both Pullman rotations. Keep the original management and chemistry
sidecars, hourly V7778 soil 68563, ksflag 1, initial saturation override
0.75, footer `1 10000.0 0.01`, top-only burial and rates 0.0096 soiln
or 0.0055 stock. Soil properties are unverified input assumptions.
Start each 10,957-day run at initialization. Match OFE, year, Julian day
and one-based layer. All instrumentation and substitutions stay in scratch.

1. In assembled `SRC/computeNutrientMineralization.f90`, record temperature
   in °C, water and field capacity in mm, crop coefficient and rootCombinedFactor.
   Save soilResidue, sol_fon, sol_no3, sol_aorgn, sol_fop, sol_labp and
   soilActOrgP immediately before the upper-two-layer branch and again
   before denitrification. Save CNRfactor, CPRfactor and decayRate inside
   the branch. Keep nine significant digits for REAL. Recover gross N
   as single-precision 0.8 times the single-precision product of decayRate
   and incoming fresh N. Verify the resulting fresh and nitrate stocks
   against both native outputs. Repeat for P.
2. In `src/continuous/wq/reaction.rs`, add a matched call to the
   standard branch of `State::react` for each warm native layer. First,
   widen native f32 values to f64, supply temperature, liquid water,
   field capacity and decay coefficient before computing the factors,
   then load the seven native stocks after the humus step. Capture the
   two limits, fraction, stock changes and flux increments around the
   two `decompose` calls. Restore the Rust pools, residue and fluxes
   before the production call on its own inputs. Apply each model's
   temperature gate independently. No warm native layer had zero water.
   Require unchanged production ledgers.
3. [Selected events](events.csv) retain up to 12 significant digits.
   Limits are capped at 1. For deeper Forest layers zero limits and
   fraction denote a skipped branch. [Input checks](inputs.csv) recompute
   the top layer with the named stocks from Forest on Rust production
   inputs. The endpoints reproduce the production and matched calls.
   Convert dry matter to carbon with 0.58. For N and P use the smaller
   of 1 and exp(k × (1 − carbon / available / target)), with targets
   25 and 200. Available is fresh plus mobile. Use 1 for zero carbon
   and 0 for positive carbon without the nutrient. Multiply the smaller
   limit by the crop coefficient and environment factor and bound the
   fraction to [0.0001, 1].
4. [Period totals and peak dates](comparison.csv) sum by day before
   locating the earliest maximum absolute gap. The fraction is unitless
   and has no period total. The independent `rounded` calculation uses
   0.693 for k in place of Rust's ln(2) on matched inputs, in the top
   two layers. This reduces the largest gross difference to less than
   0.00000071 kg N/ha. The constant explains a small numerical difference.
   It cannot explain the production gaps.
5. [Layer checks](checks.csv) use fresh plus mobile plus active stocks
   before and after the transfer, separately for N and P. Dry residual
   compares final mass with entering mass times one minus fraction.
   Across 207,759 matched warm layer-days, maximum absolute N residuals
   are below 0.000016 kg N/ha in Forest and 1e-12 in Rust. Rust nitrate
   and labile P debits stayed within their entering pools. Daily Rust N
   immobilization summed from layer increments agrees with the ledger
   within 1e-10 kg N/ha on both decks.

`cargo test --workspace --locked` passed 294 tests. Both fixture-dependent
tests passed separately in release. After `cargo build --release --locked`
both Rust release daily outputs and ledgers reproduced the controls byte
for byte. The instrumented native and Rust ledgers also matched their
respective controls.

**Decision.** Close this investigation with the production differences
documented. Keep the [separate inventories](../20261212_dry_residue/package.md)
and existing donor bounds. The comparisons establish arithmetic and
transfer behavior, without field validation or full nitrogen parity.
Retain the [rotation and spray comparisons](../20261212_wq_rotation/package.md)
and the [tile checks](../20261212_tile_inlet/package.md). Reopen for
independent evidence of a defect. No further chemistry development
or field calibration is scheduled. The next assignment is
[watershed parity and validation](../20261212_watershed_validation/package.md).
Watershed chemistry remains deferred until the WEPPpy cutover.
