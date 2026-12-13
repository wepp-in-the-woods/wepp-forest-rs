# Experimental surface residue model

**Status** Tested in Rust, opt-in only. The [placement experiment](../20261212_surface_residue/package.md)
supports testing two fractions. The settings below increased microbial N
uptake and lowered harvested N on three hillslopes. Independent prediction
of both decay and crop response remains open. Forest is unchanged.

## Configuration and accounting

Set `model = "coupled"` under `[denitrification]` and append
[surface.toml](surface.toml) to the manifest. Omit that table to retain
the original proportional release. One composition applies across all OFEs.

| Parameter | Meaning and allowed values |
| --- | --- |
| carbon_fraction | C per unit dry matter, positive through 1 |
| nitrogen_fraction | N per unit initial or added dry matter, 0 through 1 minus carbon_fraction |
| fast_c_fraction | Share of new C in the fast pool, strictly between 0 and 1 |
| fast_n_fraction | Share of new N in the fast pool, 0 through 1 |
| turnover_rate | Optional daily fraction of opening microbial N at full activity, 0 through 1. Inherits the coupled rate when omitted |

The first four values are required. The example keeps 44% C and 0.15% N
for initial and added material and uses the rape assay's fast fractions
and turnover. These are sensitivity settings, without measured wheat
chemistry. Growth returns use the positive change in standing plus flat
residue across growth and the actual N transferred from the plant after
root allocation. This assumes net cover change represents returned shoots.

The host supplies the fractional loss of standing plus flat dry matter.
Apply that fraction to loose C, exhausting fast C first. Each fraction
releases its own N in proportion to C lost. Removal and burial take
proportional shares of both loose fractions in management order.
Burial credits fresh soil N and layer C using the site's burial weights.
The soil reaction represents that C as dry mass at 44% C. Roots enter
soil separately. Pending substrate, microbes and unresolved turnover C
remain at the surface during removal and burial.

When topsoil temperature, water or saturation capacity is nonpositive,
hold decayed substrate pending. Process the whole queue on the next
active day before plant uptake. This can create a thaw pulse. The host
already controls physical decay, so the soil decay multiplier applies
only below ground. Topsoil activity scales microbial turnover. The
coupled efficiency, microbial C:N, fresh retention, ammonium share and
turnover return apply to both placements. Growth draws ammonium then
nitrate from the top layer, limited by available donors. Credit retained N
to active soil organic N. Gas production stays in the soil routine.
Residual processed C after growth is implied respiration. This assumes
no separate wash-off or fine organic C transfer.

Set `WEPP_WQ_SURFACE_FILE` to a new path for one CSV row per date and
OFE. The checks also run without a file. Values are kg C or N per local
ha with 17 significant digits. Closing stock sums fast, slow, pending
and live pools plus unresolved dead microbial C. Opening plus added
and returned mass less removal and burial gives the pre-reaction
balance. Subtract respiration for C. For N add immobilization and
subtract mineralization and active transfer. The budget's surface N
already includes all surface pools. Burial is internal when combining
this file with the optional `WEPP_WQ_CARBON_FILE` soil ledger.

## Evidence

Rust parent 997026ea4ff886caefa76d35cb2f81f74be1ec96. The implementation
is the commit introducing this package. Forest decks come from
4c46152ccd91a7de8a55fc417b9dbc20814c527e via replay_wq. The native
control uses Forest 86924d1f7728f2d5676e8e0584d0e38326ce1508.

The production surface routine repeats the [Coppens column schedules](../20261212_surface_residue/columns.csv)
with 2,300 mg dry residue/kg soil, 42.2% C, 1.45% N, fast shares 39%
and 71%, turnover 0.022/day and otherwise default coupled parameters.
The assay assumes full activity, 10 mg/kg initial mineral N, 0.1 mg/kg/day
background input and complete nitrification of remaining mineral N.
Turnover was selected on incorporated material in the prior study.
The two schedules use measured coarse C or a curve fitted to final
dry mass. Both reproduce the [earlier calculations](../20261212_surface_residue/scores.csv)
within 0.0001 in the listed units. Each passes the ±50% relative error
criterion on all seven positive surface observations. They share
observations and neither independently predicts physical decay.

| Quantity | Observed | Measured C schedule | Dry mass schedule |
| --- | ---: | ---: | ---: |
| Coarse N remaining %, days 21/42/63 | 55.9 / 51.2 / 43.1 | 71.42 / 62.13 / 52.30 | 74.84 / 53.15 / 34.46 |
| C mineralized %, days 21/42/63 | 9.1 / 12.9 / 18.4 | 9.42 / 12.48 / 15.72 | 8.29 / 15.44 / 21.60 |
| Mineral N gain mg/kg, day 63 | 10.7 | 9.77 | 10.51 |

Full-history comparisons below use OFE 1 and default coupled parameters
without and with the example table, in that order. Values are kg N/ha,
rounded to six decimals. The date marks the largest absolute daily
difference by calendar year and Julian day. Immobilization includes soil
and surface uptake.

| Deck and years | Quantity | Period totals | Peak date | Daily values |
| --- | --- | ---: | --- | ---: |
| Annual 2005–07 | Harvest | 17.146889 → 12.798331 | 2006/227 | 3.723785 → 1.869862 |
| Annual | Immobilization | 32.338375 → 43.549466 | 2007/066 | 0.026588 → 1.176579 |
| Silage 2005–07 | Harvest | 15.940482 → 12.008110 | 2006/227 | 3.659048 → 2.023916 |
| Silage | Immobilization | 32.529680 → 44.247617 | 2007/066 | 0.022839 → 1.028341 |
| Indian Head spray 2017 | Harvest | 38.014624 → 36.208364 | 2017/241 | 38.014624 → 36.208364 |
| Indian Head spray | Immobilization | 55.782045 → 96.377486 | 2017/085 | 0.239001 → 1.028643 |

The three-OFE 2000–02 control has zero harvest and immobilization
throughout. Largest absolute surface residual across all four cases
was 4.55e-13 kg/ha. Daily burial matched summed soil C credits and
the N budget. Annual, silage and spray transferred 883.733297,
578.489805 and 459.029144 kg C/ha respectively. A two-layer unit
test also checks non-44% C, unequal weights and shoot N.

## Reproduction

Run from the repository root with a fresh destination. The optional
baseline executable is a release build of the Rust parent.

```sh
cargo test --workspace --locked
cargo build --release --locked
work=$(mktemp -d)
python3 tools/replay_surface.py ../wepp-forest "$work/surface" --baseline "$parent_binary"
python3 tools/replay_wq.py ../wepp-forest "$work/wq" --native "$forest_hill" --washington
python3 tools/replay_coupled_decks.py ../wepp-forest "$work/calibrated" \
  --calibration docs/work-packages/20261212_coupled_calibration/wheat.toml
```

The workspace passed 281 tests and the separately enabled agricultural
sediment replay passed. The four coupled histories matched parent daily,
budget and soil C files byte for byte with the table omitted. Enabling
surface CSV output left those three files identical to the same model
without that writer. The 22 legacy histories matched previous daily and
budget files byte for byte. Nine native controls ran. The buried calibration
replay and original placement score regeneration passed.

**Next action** Use withheld residue chemistry, cover loss, mineral N,
respiration and harvest measurements from the same treatment to check
the ±50% criterion. Test topsoil access and the size of thaw pulses
before considering a Forest backport.
