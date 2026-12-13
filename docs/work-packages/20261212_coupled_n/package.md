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

Keep experimental. Next isolate residue N supply timing and live-to-retained
partition against the tracer. Check ammonium persistence and NH₃, Cook gas,
stress and ET and independent observations before proposing a default.
