# Harvest, root turnover and burial on the Pullman rotations

**Investigated.** No lost transfer or duplicate credit was apparent in
60 harvests and 120 tillage dates across two 30-year production runs.
The chemistry inventories differ before the first harvest. A regression
now covers unequal ridge and rill mixing rates. Production code is unchanged.
The [nitrogen fixation differences](../20261212_wq_fixation/package.md)
remain open.

## Where the histories separate

All quantities below are kg dry matter/ha on OFE 1. These are production
runs with the original sidecars. The earlier combined experiment changed
several chemistry inputs and has different entering stocks.

* **Year 1 day 1, soiln.** Both physical buried stocks fall from 1000 to
  999.6045. Forest hands 999.6045 to chemistry. Rust starts chemistry
  at 1000.0000. The top layer is at −0.823 °C in Rust and processes
  none of the initial residue. By day 226 the physical stocks are still
  close (594.1640 and 594.3479), while the chemistry stocks before
  mineralization are 594.1640 and 981.4729.
* **Day 227, grain harvest.** Forest has 3298.9332 live shoots, removes
  1319.5734 and returns 1979.3598 to the surface. Rust has 3647.6365,
  removes 1459.0546 and returns 2188.5821. The shallow dead-root
  increases are 409.5143 and 446.3612 respectively.
* **That day's chemistry.** Forest supplies 591.9995 from buried
  shoots. Rust brings forward 981.3747 and credits 911.9091 of dead
  roots across the rooted layers once. This gives 1893.2838 in the
  profile, including 1042.1822 in the top layer. Rust's physical root
  increase comprises 446.3612 shallow and 465.5480 deep. Adding the
  physical and chemistry inventories together would count roots twice.
* **Year 2 days 95 and 100.** Surface stocks entering day 95 are
  3114.7347 and 3263.4937. Forest buries 863.8909 and Rust 915.7592.
  The next operation buries 289.2844 and 304.5323. With identical
  Forest inputs, Rust reproduced both flat stocks, the resulting
  buried stock and the burial increment at single precision for all
  356 cohort calls. The difference in full runs is already present
  in the inputs to mixing.

[Selected days](events.csv) include the first harvest, next tillage
and largest profile gap. [Daily maxima and period comparisons](comparison.csv)
give both values on the earliest maximum absolute gap date. Fluxes sum
across 10,957 days per deck. Shoot returns there include harvest only.
Stocks use the final day, with `physical` the host's buried shoot stock,
`top` and `before` the top layer and profile before mineralization,
and `close` the profile immediately after. Blank fields are unavailable
or inapplicable. Forest's physical root check covers the top 15 cm only.

## Two inventories

In Forest, `src/contin.for` subtracts the day's burial from the stock
sent to `initializeChemicalSimulation.f90`. The latter applies the
layer fractions and restores the increment via `WEPP_del_res`.
The grain branch in `harvestKillOperation.f90` sets `newResidue` to zero.
The physical shallow roots in `rtm` are separate from `smrm`. The next
day refreshes chemistry from the host, so summing chemical decay as a
persistent loss would misrepresent Forest's dry balance.

In Rust the physical surface, buried and dead-root pools decay in
`src/continuous/plant.rs`. Chemistry initializes once from the buried
pool, accepts burial and terminated roots in `wq/reaction.rs`, then
applies its own decay per layer. These runs use the standard chemistry
path. Initial physical dead roots are outside the initial chemistry
stock. Each new physical cohort starts with 0.1 kg/ha buried, about
3 kg/ha over the rotation in each model. Track this minimum separately
from the burial event.

| Rust chemistry | Initial | Root inputs | Burial | Processed | Final | Final physical buried |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| soiln | 1000.00 | 70244.95 | 110042.85 | 164528.46 | 16759.34 | 6653.85 |
| stock | 1000.00 | 72023.85 | 113063.21 | 169317.99 | 16769.06 | 6752.87 |

[Period balances](balances.csv) use initial plus inputs and cohort
minimum less net loss and final stock. For physical pools net loss
measures the change across host decay, including floors. Chemistry
uses the sum of entering layer dry mass times its reaction fraction.
The chemistry residual is below 1e-9 on both decks using unrounded
values. Physical burial uses the difference of the two observed stocks.
The event sent to chemistry rounds that subtraction to f32 before
conversion to kg/ha. This accounts for the small difference in totals.

## Reproduction and checks

Rust `e11ca0b8fe7c04f7b724069c16fb2c96b53afd02`, Forest
`86924d1f7728f2d5676e8e0584d0e38326ce1508`, patched WEPP-WQ
`f2a99bf7906db066763f27a8f0bbb65ce84750c3`, decks
`4c46152ccd91a7de8a55fc417b9dbc20814c527e`. Reviewed openWEPP
`ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2` direct runtime
`decomposition.rs` for physical carryover. Follow the
[pinned build](../20261212_wq_parity/package.md#reproduce) and
[Washington replay](../20261212_wq_fixation/package.md#reproduction-and-verification).
Keep Pullman soil 68563 V7778, ksflag 1, initial saturation override
0.75, footer `1 10000.0 0.01`, hourly mode, management and sidecars
including soiln 0.0096 or stock 0.0055 and the top-only burial fractions.
The soil properties remain unverified.

In scratch copies record the following from initialization. Join by
OFE, calendar year 1–30 and Julian day. Keep nine significant digits
for Forest REAL, round-trip Rust f32 and f64, and convert kg/m² to
kg/ha by multiplying by 10,000. CSV summaries retain up to 12
significant digits. Check each traced species ledger against its
unmodified run byte for byte.

1. In Forest `contin.for` record vdmt, rtmass, rtm15, rmagt and
   sums of rmogt, smrm, rtm and wq_buried before and after DECOMP and
   before chemical. In Rust `continuous/mod.rs` sample the corresponding
   plant, standing, weighted flat, buried and shallow and deep root
   stocks before and after decay, after operations and after growth.
   Restrict harvest to the confirmed day 227 each year as Forest yield
   can persist. Check live shoots minus grain and surface return, and
   dead-root gain minus incoming roots. Compare Rust's last live root
   mass in chemistry independently with physical roots at termination.
2. In DECOMP and Rust record standing plus weighted flat after natural
   flattening and after the implement. Compare this loss and the buried
   gain separately with the burial event. For [matched calls](matched.csv)
   use each cohort after standing partition, before flat mixing. Replay
   ridge, rill, buried, cf, mfo, rmfo and ridge weight through Rust
   `tillage::mix` as f32. This file preserves examples in **kg/m²**.
   Burial is ridge loss times its area fraction plus rill loss times
   the remaining fraction.
3. Record Forest soilResidue around computeNutrientMineralization
   in `chemical.f90`. Compare the incoming profile with physical smrm.
   In Rust record each layer at entry, before and after reaction,
   plus each Bury event, last root depth and mass, and reaction fraction.
   Check that openings equal previous closings, including year boundaries.
   Subtract top-layer burial and root mass prorated by rooted thickness
   from each layer's increase. Use bottoms of 100, 200, 400, 600, 800,
   1000, 1200, 1400, 1600 and 1800 mm. Check nonnegative stocks and
   closing dry mass against entering dry mass times one minus the
   processed fraction across all 219,140 Rust layer-days.

[Maximum signed residuals by magnitude](checks.csv) cover surface loss,
host gain, shoot and root transfers, Rust root source, chemistry inputs,
layer allocation and reaction losses. The largest daily discrepancy
within a balance is 0.00127 kg/ha for Rust surface loss on soiln year 9
day 268. These checks test transfers and arithmetic. They do not
validate decomposition rates or field conditions.

`cargo test --locked --lib pullman_burial_weights_ridge_and_rill_losses_once`
covers soiln year 3 day 100. `cargo test --workspace --locked` passed
294 tests, with both ignored fixture tests passing separately in release.
After `cargo build --release --locked`, both Pullman daily outputs and
ledgers matched the original release byte for byte. The edited file
passes rustfmt. Repository formatting differs in `src/impoundment.rs`
identically on the parent.

**Next action.** Isolate fresh organic N mineralization on the first
Pullman harvest using identical dry matter, fresh N and P, mineral
stocks, temperature and water in both production routines. Compare
limiting fractions and N transfers before attributing the remaining
gap to kinetics. Keep the different stock histories intact unless
an independent balance or units check demonstrates a defect.
