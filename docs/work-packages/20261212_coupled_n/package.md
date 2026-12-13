# Coupled microbial N experiment

Use Forest 4c46152c measured-fields synthesis and oxygen/retention.py to
test one fixed parameter set. Preserve stock and soiln. Require bounded
donors, closed N and tracer budgets, persistent biomass, no activity on
dry or frozen days, and separate checks of early gas, late gas and nitrate.

## Opt-in equations

Set `model = "coupled"` under `[denitrification]` in a schema 1 WQ manifest.
Existing rate keys apply only to their named models. This experiment replaces
the residue and gas steps after humus exchange in each layer. It leaves crop
uptake, nitrification, volatilization, deposition and routing in their existing order.

* Liquid divided by total saturation gives w in [0,1]. Activity is
  min(1,2^((T−20)/10)) min(1,w/0.6) for positive water and temperature.
  Multiply the crop decay coefficient by activity and bound at one. Zero
  decay leaves fresh stocks alone. Fresh N and P release 80% to mobile
  and 20% to active humus. P follows decay without a P demand constraint.
* At 44% C by dry mass, 40% assimilation and microbial C:N 8,
  draw NH4 then nitrate up to growth demand. Opening live N turns over at
  0.05 times activity, half to NH4 before uptake and half to active humus.
  Microbial N is protected from particulate export. The coupled layer file's
  microbial_n is a subset of active_organic in kg N/ha. Count it once.
* Respired C equals decomposed C less eight times actual N uptake. Compare
  it to one air inventory (1.05 kg C equivalent/ha per mm air assuming
  0.28 g oxygen/L and 12/32 mass ratio). Interpolate between w⁶ and w³
  by respiration/(respiration + air). This empirical response R replaced
  the initial w⁴ to w trial after inspecting the same data. Neither is a
  measured oxygen profile. Gas takes 1−exp(−0.08 × stock thermal factor ×
  soil C percent × R) of remaining nitrate, capped by 14/15 × R times
  respiratory C plus background donor C (0.0003 of soil C times activity).
  The cap represents five carbohydrate C per four nitrate N. Background
  is a proxy without a dynamic C ledger. Zero soil C gives zero kinetic
  potential even with fresh residue.

## Reproduce

From the Rust root with a Forest checkout containing 4c46152ccd91a7de8a55fc417b9dbc20814c527e,
use new output directories.

```sh
cargo test --workspace --locked
cargo build --release --locked
python3 tools/replay_coupled.py ../wepp-forest /tmp/incubations
python3 tools/replay_coupled_competition.py ../wepp-forest /tmp/competition
python3 tools/replay_coupled_decks.py ../wepp-forest /tmp/coupled-decks
python3 tools/replay_wq.py ../wepp-forest /tmp/controls --washington
```

[Observed and predicted values](assays.csv) use the Forest measured-fields
process archive at that revision. See oxygen/{straw-phase,tracer-wheat,rohe}.csv,
oxygen/retention.py and denitrification/run.py for treatments, tracer fractions,
units and sample windows. The probe runs the production Rust layer transfers.
All removals of individual mechanisms use scratch copies. The rate-only
and fourth-power controls keep the new supply and uptake and omit the donor
cap. For the older full reaction see [straw controls](../20261212_wq_hunt/straw.md).

Isolate residue and gas without humus resupply, oxidation, plants or transport.
Use decay 0.05, the same carbon fraction for both straws and the archived
straw-core pore volume scaled by soil mass, including for wheat where air
volume is assumed. Only wetness matters for cores without straw. Remove
15/283 of remaining Fuhrberg nitrate after day 13. Track proportional
fertilizer transfers in Qiu with unlabeled residue. Each day checks donor
bounds and total and fertilizer N to 1e−9 kg/ha. Gas denotes N₂ + N₂O.
Scheyern N₂O is a lower bound. Compare final nitrate only across soil means.

## Development evidence

At 92 mg/kg opening nitrate, early Fuhrberg gas for nitrate alone, low,
medium and high straw was 3.84, 7.04, 8.19 and 8.08 kg N/ha versus
4.08, 5.72, 6.99 and 7.79 observed. The initial response gave 8.30 to
16.51. Without fresh respiration early gas falls to 3.08 at high straw.
Without uptake the high dose ends at 74.54 mg/kg nitrate, above medium.
With uptake final nitrate decreases across doses but high straw retains
32.17 versus zero measured. Late high gas is 5.17 versus 1.86.
Qiu high-dose day 56 organic label is 71.21 versus 73.3 mg/kg while
live label is 30.64 versus approximately 18. Hattorf treatment V falls
from 38.83 to 30.70 versus 66.6 measured with added nitrate alone.
Scheyern compacted nitrate rises from 128.43 to 140.95 versus 177.
Rohe aggregate sizes remain indistinguishable within soil and moisture.

Workspace tests and 22 legacy histories passed with identical legacy
ledgers to Rust 316b098. Complete pesticide-treated histories for Grand
Lake no_wet_rich_decay (2005–07) and Indian Head spray (2017) immobilized
21.621 and 57.111 kg N/ha gross. Peak layer live stocks were 8.120 and
16.080. Maximum daily absolute ledger residuals across N, P and pesticide
were 1.14e−13 and 1.46e−11 kg/ha.

## Carbon and ammonium constraints

[Carbon allocation](carbon.csv) uses kg C/ha for C, kg N/ha for gas and
mg N/kg for final nitrate. At 92 mg/kg opening nitrate the high dose
assigns 417.30 kg C/ha to respiration from straw alone through day 13.
Observed total CO₂-C is 131. This repeats the problem identified in
Forest's measured-fields coupled/results.md for earlier turnover models.
The early gas agreement cannot validate the underlying C flux. Reducing
daily decay from 0.05 to 0.01 as a sensitivity gives 105.02 kg C/ha
before accounting for background respiration. It leaves 53.13 mg/kg
nitrate and produces 6.89 kg N/ha late gas. The slower rate was not adopted.

[Competition runs](competition.csv) use State::react with the archived
humus stocks. Fixed excludes oxidation, crop uses the normal order, and
oxidize_first moves oxidation before residue turnover in a disposable copy.
At opening 92 and day 13 sampling, high straw leaves 32.31 mg/kg nitrate
in the first two and 32.29 when oxidizing first. With normal order all
available NH₄ goes to biomass in the straw arms. Volatilization is zero
there and 0.037 kg N/ha without straw. Early and late gas and cumulative
NH₃ loss are kg N/ha and final nitrate is mg N/kg. All 432 historic
control trajectories reproduce byte for byte.

[Ammonium checks](ammonium.csv) isolate the unchanged oxidize routine
at full moisture response for 30 and 100 mm layers. Use the measured-fields
ammonium/carneiro.py and paired_clays.py assumptions, with 20 °C for
Carneiro and 75 °F for Imperial and Salinas. Units are mg N/kg. Carneiro
uses amended minus control. Day 8 modeled excess NH₄ is 0.225–0.325
against 43.1 observed and excess nitrate is 49.03–53.28 against 7.6.
At dose 50, day 7 observed NH₄ is 25 for Imperial and 5 for Salinas.
The model leaves less than 0.18 in either. No site-specific rates were fit.

## Backport verification

Use the experimental Forest checkout and its
`docs/work-packages/20261212_coupled_n/package.md` build commands.
Supply `--native-lib /path/to/lib` to replay_coupled_competition.py
and `--native /path/to/wepp_hill` to replay_coupled_decks.py.
[Maximum daily errors](native-peaks.csv) cover 24 mineralization histories,
each 30 days. The largest difference is nitrate at 105 mg/kg opening,
sampled, no straw, day 29. The largest live N difference is 9.80e−7 kg/ha. Daily host ledgers use 17 significant digits. [Paired decks](decks.csv)
give kg/ha period fluxes, first and last inventories and largest daily gaps
by OFE, calendar year, Julian day and species. Indian Head total N gas
is 90.784 in Forest versus 90.552 in Rust. Opening inventories and wet
deposition already differ. See the earlier [boundary analysis](../20261212_wq_hunt/package.md).

[Cook water years and preplant windows](cook.csv) use Forest only. Rust
rejects the V7778 internal conductivity adjustment in the original daily
configuration. Keep those inputs unchanged. The Forest backport's cook.py
compares stock and coupled on the same schema 1 decks. For water year 2016
coupled conventional ET is 459.86 mm versus 494 measured, and no-till is
471.39 versus 554. The paired separation falls short by 48.47 mm.
Conventional preplant denitrification drops sharply but about 69.92 kg
N/ha of other gas remains over the 56 days. Rounded denitrification
limits the precision of that subtraction.

**Decision.** Keep the opt-in experiment for model development. The
substrate balance fails at high straw and ammonium disappears too fast
when tested alone. Next constrain fresh C accessibility and the
live-to-retained N split jointly with measured respiration and tracer
recovery. Test the revised equations on independent data before promotion.
