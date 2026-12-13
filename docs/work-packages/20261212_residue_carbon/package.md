# Residue carbon and mineral nitrogen

Start from Rust 0da9c13 and Forest archive 4c46152c. Keep coupled chemistry
and the two legacy selections unchanged. Audit the actual residue C flux
and microbial turnover before testing whether a change in access, microbial
retention or ammonium oxidation resolves the prior constraints. No routing
or atmospheric feedback in this experiment.

## Decision

Keep the [coupled implementation](../20261212_coupled_n/package.md) experimental.
Slower decay, changing microbial turnover and changing ammonium oxidation
cannot explain the high-straw nitrate result under the existing carbon
allocation. Adding more adjustable rates to those equations would leave
the mass constraint in place. No chemistry change qualified for Forest.
The [SWAT+, DSSAT-CENTURY and APSIM comparison](models.md) tests direct
absorption and alternative microbial N demand. The next Rust experiment
should limit litter decomposition by available N and track the C left behind.

### How much nitrate could the model remove?

The high maize treatment in [Senbayram et al., Tables 1–2 and sections
2.2 and 3.1](https://pure.bangor.ac.uk/ws/portalfiles/portal/23160223/Senbayram_et_al._2018_final.pdf)
ended with 0 mg nitrate N/kg and 3 mg ammonium N/kg. Day 13 was a soil
solution sample. Day 30 was a bulk KCl extraction. The earlier depletion
statement cannot establish a day-13 whole-soil inventory by itself.

Use one kg dry soil in a 14 cm vessel, so 1 mg/kg converts to 0.649612
kg/ha. Treat opening nitrate as a reconstruction after moisture adjustment.
For an intentionally generous estimate of removal, withdraw 15/283 of
the entire opening stock on day 13, credit all measured N₂, N₂O and NO
to nitrate removal, give all measured CO₂ to fresh residue and meet
all microbial demand with nitrate. Ignore nitrate supply and recycling.
The bound assumes the measured CO₂ captures the model's respiratory
loss and no other nitrate sink acts in the isolated core.

At growth efficiency e ≤ 0.4 and microbial C:N 8, every kg respired C
can support at most e / ((1 − e) × 8) = 1/12 kg of gross N uptake.
This holds for any sequence of decay and turnover rates under that
allocation. In 30 days, 307 kg CO₂-C/ha allows up to 25.583 kg N/ha
uptake. Gas removes 9.6957 kg N/ha, including 0.0427 as NO. At 92 mg/kg
start, even these assumptions leave **32.82 mg nitrate N/kg**.
Assigning the entire difference to new microbial growth at C:N 8 would
require at least 55% efficiency on the same assumptions, about 75% through
day 13 if the soil were already depleted. These are conditional thresholds,
not fitted efficiencies or evidence of the actual missing pool.

[All 18 bounds](bounds.csv) cover openings 80, 92 and 105 mg/kg and
the two sampling windows. Shift all four gas means together by zero,
one or two reported plus/minus amounts to favor removal. This sensitivity
does not provide confidence intervals. Even the most permissive day-30
case leaves 10.79 mg/kg. Runs predicting less than a given bound can do
so by exceeding the corresponding gas or respiration observations.

### Linked sensitivities

The replay uses the prior [core assumptions](../20261212_coupled_n/package.md)
without humus, crop or transport. Factorial settings are fixed across
treatments. The 5% coefficient is the existing incubation control. The
0.8% coefficient and the access case with 2.92% multiplied by
capacity / (capacity + remaining residue C) come from the earlier
Forest measured-fields residue-carbon/scores.csv comparison, fitted
to medium maize straw. Capacity is 2% of initial soil C. Retain the
coupled 44% C fraction and daily activity response for all three.
Test turnover coefficients 0.05 and 0.10 with 50% and 75% of turnover
N retained as organic, returning the balance to ammonium. Test no
ammonium processing, normal processing and 1/32 nitrification with
unchanged volatilization. The slow value is the archived 100 mm
Carneiro development case with volatilization. Use the same wet
oxidation response and a uniform layer at 1.25 g/cm³ for straw.
These are diagnostic runs in scratch copies. Daily total C, N and
fertilizer label close within 1e−9 kg/ha.

[Maize](maize.csv) includes 144 trajectories and two windows each.
The C columns compare observed CO₂-C increments above nitrate-only with
modeled fresh C respiration in kg C/ha. Soil priming could affect these
increments. Gas is N₂ + N₂O in kg N/ha, distinct from the additional NO
credited only in the bound. Final ions and post-sampling day-13 nitrate
are mg N/kg. NH₃ is cumulative kg N/ha. With normal oxidation, turnover
0.05 and half returned to ammonium, the high treatment gives the following.

| Case | Early C | Late C | Early gas | Late gas | Final nitrate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Measured | 60 | 87 | 7.79 | 1.86 | 0 |
| Coupled | 417.30 | 256.13 | 8.08 | 5.17 | 32.17 |
| Slow | 85.02 | 98.59 | 7.12 | 6.81 | 55.99 |
| Limited access | 45.61 | 59.08 | 6.13 | 6.40 | 62.57 |

Neither alternative puts both C increments within the archived ±25%
screen. All 36 high-dose scenarios leave 21.83–63.77 mg nitrate N/kg
at day 30. Slower nitrification cannot remove existing nitrate.

[Wheat](wheat.csv) follows fertilizer N in mg/kg over 108 trajectories.
The day-14 and day-56 biomass observations are approximate. At 5,000
mg added C/kg, raising retention to 75% with normal decay, oxidation
and turnover gives day-56 organic label 73.27 versus 73.3 observed.
Day-14 live label is still 48.09 versus about 24. At 2,500 mg C/kg
day-56 organic label rises to 56.42 versus 46.1. A single endpoint
would favor the wrong parameter choice. NH₃ is total N lost, not
fertilizer label, in kg/ha on the unit-scale core.

[Oxidation](oxidation.csv) isolates the Rust oxidation step for 30 and
100 mm layers. Reported ions and modeled NH₃ loss are mg N/kg. Carneiro
is amended minus control. At 100 mm the slow setting improves day-8
nitrate excess from 53.28 to 7.62 versus 7.6. At day 22 it gives 19.18
ammonium and 15.07 nitrate versus 28.7 and 28.4. For the two clays at
200 mg/kg dose, it gives day-7 ammonium 114.07 and 87.50 versus 154
and 7. A proportional oxidation model at identical temperature, water
and depth cannot match such different surviving fractions.

## Carbon stocks for future transport

NSERL DEP revision e2609d9e67757f667c603e01048e8f9890ef657c,
`src/wepp20240930/cco2.inc` and `infile.for` lines 2220–2261 define
atmospheric ppm and crop coefficients from `wepp-co2.txt`. In `grow.for`
493–518 these affect daily dry matter through radiation-use efficiency.
In `evap.for` 340–380 they affect canopy resistance. A future port should
let the resulting plant dry matter enter the existing harvest and root
paths. Adding a second CO₂-derived residue input would double count it.
`enrich.for` 192–237 already uses organic matter divided by 1.73 in
soil specific surface area. That calculation provides no carbon debit
or routed inventory. Pinned openWEPP ce22bcd had no matching Rust
microbial, immobilization, residue-carbon or co2run routine.

An independent [maize fraction series](fractions.csv) distinguishes
disappearance of litter from soil recovery. The day-7 litter fraction
is 0.201–0.229 of initial C. By day 84 it is 0.050–0.078. A constant
daily 5% disappearance leaves 0.698 and 0.013 respectively. The
equivalent constant loss rates from time zero are 19–20% per day at
day 7 and 3.0–3.5% at day 84. This is a shape comparison at full
activity in a different soil, not a calibration to Fuhrberg. Added C
also appears in particulate and mineral-associated fractions. At the
low dose on day 54 their sum is 0.384 while 0.098 remains as litter.
The most that can be unaccounted for is 0.518, below the 0.5412 required
if every unit leaving litter was metabolized with 40% assimilation.
The conditional minimum bypass fraction is 0.039. Only one of twelve
points gives a positive bound. Recovery fluctuates, so treat this as a
diagnostic and avoid inferring actual respiration from missing label.

[kou.csv](kou.csv) selects source 28, renames columns and replaces treatment
IDs with dose categories from Stefano Manzoni, Jian Jin, Xinchang Kou,
Joanna Ridgeway, Xiaoke Zhang and Francesca Cotrufo (2024),
[Bolin Centre Database version 1](https://doi.org/10.17043/manzoni-2024-residue-stabilization-1),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
See [Kou et al.](https://doi.org/10.1111/gcb.16749) and
[normalization and fractionation methods](https://bg.copernicus.org/articles/21/4077/2024/#section2).
Unaccounted is one minus the three independently rounded fractions.
Minimum bypass is max(0, 1 − litter − unaccounted / 0.6).

## Rust ledger and verification

Set `WEPP_WQ_CARBON_FILE` to an unused path alongside a `coupled` manifest.
Each calendar day, OFE and layer has one row in kg C per local hectare.
Multiply by area_ha before combining different OFEs. The boundary begins
with incorporated dry residue and receives burial and dead roots. Processed
C divides into implied respiration and actual growth. Live C equals eight
times live microbial N. Turnover moves C into a cumulative unresolved
inventory. It has no decay or transport law and must not be interpreted
as sequestered C. Opening plus burial plus roots equals closing plus
respiration. Closing equals residue plus live plus unresolved. Surface
residue, standing crop, native SOC, dissolved and sediment C and atmospheric
exchange remain outside this balance. The background electron donor proxy
does not enter the ledger.

[Two complete pesticide-treated hillslopes](carbon-summary.csv) at the
same inputs as the previous package closed to 2.15e−13 kg C/ha or better
per layer-day. Grand Lake 2005–07 had 3,285 layer-days and Indian Head
2017 had 3,650. On Indian Head, 398.47 of 571.78 kg C/ha closing was
unresolved. This is the largest uncertainty in interpreting that balance.
With the file enabled, host daily outputs, nutrient ledgers and layer
files matched the earlier coupled runs byte for byte. The 22 legacy
ledgers also matched. The 2,044 common-input Forest vectors and 24
integrated straw histories still passed. Rust workspace tests passed
(272 passed, one ignored). Verified error handling without a manifest,
with stock chemistry and with an existing destination.

From the Rust root use a Forest checkout containing 4c46152c and new
output directories. The Bolin archive is optional for offline replay.

```sh
cargo test --workspace --locked
cargo build --release --locked
work=$(mktemp -d)
curl -fsSL https://bolin.su.se/data/uploads/manzoni-2024-residue-stabilization-1.zip -o "$work/bolin.zip"
python3 tools/replay_residue_carbon.py ../wepp-forest "$work/cores" --bolin-zip "$work/bolin.zip"
python3 tools/replay_coupled_decks.py ../wepp-forest "$work/decks"
python3 tools/replay_coupled.py ../wepp-forest "$work/controls"
python3 tools/replay_wq.py ../wepp-forest "$work/legacy" --washington
```

**Next investigation.** Seek a matched residue and fertilizer tracer
series with mineral N, biomass, CO₂, remaining litter, particulate and
dissolved stocks through the early depletion window. Test a separate
physical transfer out of litter before assigning any unresolved C to
transport. Check microbial C:N and non-growth nitrate fates independently.
Do not close the gap with an unmeasured sink.
