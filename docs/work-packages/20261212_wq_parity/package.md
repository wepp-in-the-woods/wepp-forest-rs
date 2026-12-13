# Hillslope chemistry parity

**Phosphorus update order repaired. Full parity remains open.** Rust
`af2015f6f973bb67289d8dd44f841c5e7932a7c3`, parent
`f6e62375200cfe031425c7ee2afabd3128ce4df4`. The release replay paired all
100,414 species/OFE/day rows in 22 histories, including three unequal OFEs.
Applications, wet deposition and dry deposition agreed on every day within
the screen below. The largest remaining N differences are at Pullman.

## Reproduce

Run from the Rust root with a Forest repository containing the indicated
objects. The archive supplies the code, and the replay stages historical
inputs from `4c46152ccd91a7de8a55fc417b9dbc20814c527e`. The library builder
archives published WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`
and applies the Forest patches. The openWEPP search at `ce22bcd` found no
Rust equivalent of computeNutrientMineralization.

```sh
set -euo pipefail
forest=${FOREST:-../wepp-forest}
rev=86924d1f7728f2d5676e8e0584d0e38326ce1508
work=$(mktemp -d)
mkdir "$work/source"
git -C "$forest" archive "$rev" src fpm-src tools | tar -xC "$work/source"
unset WQ_RESEARCH_REV
bash "$work/source/tools/build_wepp_wq_pair.sh" /workdir/WEPP-WQ "$work/bin"
cargo test --workspace --locked
python3 -m unittest discover -s tools -p 'test*.py'
cargo build --release --locked
python3 tools/replay_wq.py "$forest" "$work/pair" --native "$work/bin/wepp_hill" --washington
for file in comparison.csv first.csv; do
  diff "docs/work-packages/20261212_wq_parity/$file" "$work/pair/$file"
done
python3 tools/replay_tile.py "$forest" "$work/bin/wepp_hill" "$work/tile"
```

Use the [original staging notes](../20261212_wq/package.md) for the
treatments. Grand Lake uses V9003, P11 V9002, both stock 0.8. Indian
Head uses V7778 with soiln 0.0006. Washington uses V7778, stock 0.0055
and soiln 0.0096 at Pullman and stock 0.0075 at Wilke. Use the staged
sidecars including the hourly UI file except in the daily treatment.
The comparisons make no claim about field soil properties.

[Period totals and daily peaks](comparison.csv) report kg per local hectare
for each OFE and species (1 N, 2 P, 2 plus pesticide ID for active ingredient).
Each flux is summed across its complete history. Stocks use the first opening
and last closing. Ties use the earliest calendar year and Julian day. Both
ledgers report 17 significant digits for masses, with mixed precision in
Forest and f64 chemistry over f32 host state in Rust. [First differences](first.csv)
give both values on the first day outside Python math.isclose with absolute
tolerance 1e-6 kg/ha and relative tolerance 1e-6, and count such days. This
screen only selects diagnostic rows. Peaks include smaller differences.

Interpret stock and burial columns carefully. Forest forest_wq_budget.stock
excludes the surface residue pool, and the native ledger writes zero for
burial. Rust includes surface nutrients and tracks incorporation as an
internal transfer. Undrained Rust ledgers omit tile. The comparison fills
that column with zero. The [tile package](../20261212_tile_inlet/package.md)
covers active drains separately.

## Humus mineralization

In assembled SRC/computeNutrientMineralization.f90 lines 104–122, compute
both humus releases after active/stable exchange, before moving either
nutrient. Rust had already removed N when forming the P denominator.
The corrected routine limits both releases to their donors and retains
the zero-organic-N guard.

For the identical-input probe, use the pinned Forest
`docs/work-packages/20261212_wq_zero_organic_n/probe.f90` in scratch.
Keep its single layer at 2 °C, 20 mm water, 30 mm field capacity, no
residue and zero denitrification. Set cmn and active P to 0.25, rtn,
active N and stable N to 0.5. Read nActOrgMin and pActOrgMin after the
production call. N release is 0.0361466706 kg/ha. P release should be
1.4 × 0.25 × 0.25 / (0.5 + 0.5) = 0.0875 kg/ha. Forest returned
0.0874999985, the original Rust order gave 0.090781446985 and the
corrected code gives 0.0875. The regression also covers exhaustion
and an initially empty N donor.

On Grand Lake no_wet_unburied, OFE 1, 2005 day 61, all three layers
thaw with equal organic N and P concentrations, 2% active P and no
fresh residue. The independent check is 3 × 1.4 × 0.0003 × 0.02.
Rust changed from 0.00002520003922448 to 0.0000252 kg P/ha.
[Before and after](humus.csv) records totals and largest changes in
the Rust mineralized P field, which Forest omits from its ledger.
The largest daily correction in the suite was 4.45e-7 kg P/ha on
zero_organic_n, 2005 day 62. The high-rate probe deliberately makes
the order observable.

## Pullman nitrogen

Pullman soiln OFE 1, year 1 day 1, before the first fertilizer operation.
[Ten layer inputs and exports](day1.csv) come from the first call to
computeSolubleNitrogenTransport. Read sol_no3, soilWaterST, verticalFlow
and lateralFlow on entry, verticalNO3 and lateralNO3 on exit. No runoff,
tile or upward flow. Anion exclusion is 0.5, nperco 0.2. Top nitrate was
1.793841 Forest and 1.794299 Rust kg N/ha. Downward depths agreed to
0.000002 mm. The Rust host recorded 264 withdrawals.

With the Forest nitrate stocks substituted in scratch, Rust in withdrawal
order exported 0.0197830284 bottom and 0.0026119572 lateral kg N/ha.
Using the recorded Forest daily depths and Rust mobile once per layer
gave 0.0238367997 and 0.0029943362 against Forest 0.0238367412 and
0.0029943290. Daily mixing credits an entire day's delivery from above
before evaluating the next layer. Rust ordinarily credits only water
and nutrients already delivered at each withdrawal.

[Full 10,957-day replays](pullman.csv) restart from the original deck
without replacing initial states. Values below are kg N/ha.

| Run | Harvest | Gas | Runoff | Bottom |
| --- | ---: | ---: | ---: | ---: |
| Forest | 2732.41 | 1191.60 | 269.50 | 40.68 |
| Rust production | 2100.38 | 654.69 | 89.97 | 4.88 |
| Daily mixing | 2095.60 | 658.38 | 89.07 | 8.58 |
| Omit N immobilization | 2727.34 | 1165.82 | 196.42 | 44.16 |
| Omit P immobilization | 2100.38 | 654.69 | 89.97 | 4.88 |

Reproduce substitutions only in scratch copies of the Rust revision.

* For bulk, sum downward and lateral mm separately per layer. Ignore
  upward transfers in this diagnostic. Add runoff to layer one. Call
  nitrate mobile with the combined depth and Subsurface. Divide by
  depth when positive and multiply by each outlet depth, applying
  nperco to runoff and top lateral flow. Debit runoff, downward then
  lateral, transferring downward mass immediately. Preserve donor limits.
* For omit_n or omit_p pass zero demand to the corresponding decompose
  call in the stock/soiln branch. Keep decomposition, fresh nutrient
  release and surface recycling. Omit disables both demands and
  omit_bulk combines that with daily mixing. Sum the species 1 fluxes
  from each complete run and compare each with the unchanged native history.

The first Rust immobilization is 0.00217 kg N/ha on year 1 day 8,
consistent with 0.0001 × (580/25 − 1.5). The 30-year gross transfer
is 2178.16 kg N/ha. Removing it changes plant uptake, residue returns
and subsequent losses. It explains much of the harvest gap in this
sensitivity test. It also overshoots bottom loss and leaves a substantial
runoff difference. Keep the donor-limited transfer and ordered withdrawals.
Forest agreement alone cannot establish field accuracy.

Indian Head illustrates the treatment dependence. Original N harvest
is 38.014622 Forest and 38.014624 Rust kg/ha. The spray applies 0.75
kg/ha in both and exports 0.000405580 and 0.000402417 in runoff on
2017 day 165. In the synthetic zero-soil-P treatment, Rust surface
residue releases 0.000072954 kg P/ha on day 48. By day 132 plant P
is 0.010399 in Rust and 0.000 at native daily report precision.
Harvest P on day 241 is 0.002712 Forest and 0.240634 Rust kg/ha.

## Largest runoff difference

Pullman soiln OFE 1, December 2 of year 27, day 336. Start at year 1
and skip 9,831 calls to computeSolubleNitrogenTransport. On the next
call, read layer 1 nitrate after reactions, saturation and surface flow.
Read runoffNO3 on exit. In a scratch Rust run trace soil[0].mobile
before runoff withdrawal in Routing::route. The traced Rust ledger
matched the uninstrumented one byte for byte.

| Inputs | Nitrate kg N/ha | Runoff mm | Export kg N/ha |
| --- | ---: | ---: | ---: |
| Forest | 183.838593 | 11.547831 | 13.167989 |
| Rust | 67.474704 | 11.644188 | 4.865064 |
| Rust with Forest water | 67.474704 | 11.547831 | 4.833077 |
| Rust with both Forest inputs | 183.838593 | 11.547831 | 13.167987 |

The 100 mm top layer holds 52.089417 mm at saturation. It has no
competing outlets that day. The expected export is 0.2 times nitrate
times (1 − exp(−runoff / (0.5 × saturation))). The focused Rust test
`pullman_nitrate_runoff_with_matched_stocks_and_water` checks both
production inputs. Changing only water moves the result slightly
farther from Forest. The entering nitrate stock explains the gap
at this boundary. Omitting N immobilization throughout raises that
day's export to 9.512578. Daily mixing alone gives 4.867732.

## Verification and next action

289 workspace tests and six Python tests passed, including the added
runoff regression. The two ignored tests also passed separately with
the agricultural replay and fresh tile histories. The largest absolute
daily Rust residual was 1.46e-11 kg/ha, scaled 6.64e-16. The changed
Rust file passes rustfmt. The workspace formatting check gives the
same four diffs in src/impoundment.rs on the parent.

Next compare the partition of harvest residue between surface and soil
at Pullman and follow its incorporation through the next rotation.
Use separate inventories for each nutrient and start from the full
history. Preserve the [baseline decisions](../20261212_wq_baseline/package.md).
Watershed routing and the wepppy cutover are outside this comparison.
