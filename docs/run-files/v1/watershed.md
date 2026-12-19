# Watershed run file v1

Run the [hillslopes](hillslope.md) first. Each pass supplies one hillslope's water and sediment history. The structure file defines the receiving channels and tributary connections. Start with the [editable example](../../../examples/run-files/pw0.run.toml). See [shared fields, migration and commands](README.md).

```toml
schema = "wepp-forest-watershed-runfile-v1"
run_name = "Two hillslopes"
unit_system = "metric"
years = 3

[inputs]
structure = "pw0.str"
channel = "pw0.chn"
chaninp = "chan.inp"
management = "pw0.man"
slope = "pw0.slp"
climate = "pw0.cli"
soil = "pw0.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"

[inputs.channel_sediment]
settling_factor = 1.0
remobilization_share = 1.0

[[inputs.hillslopes_block]]
hillslope_id = 1
pass_file = "../output/H1.hbp"

[[inputs.hillslopes_block]]
hillslope_id = 2
pass_file = "../output/H2.hbp"

[outputs]
format = "parquet"
outlet_timing = true

[outputs.channel_sediment]
budget = "sediment_budget.csv"
storage = "bed_storage.csv"
steps = "sediment_steps.csv"
```

## Connect inputs

| Required entry under `inputs` | Meaning |
| --- | --- |
| `structure` | Watershed `.str` topology. Use an unimpounded network. |
| `channel` | Native `.chn` geometry and erosion properties. The 99.1 file remains unchanged. |
| `chaninp` | Routing and channel reporting file. Use parabolic MC4 channels, a 600 s step, zero constant channel base inflow and peak or timestep reporting. |
| `hillslopes_block` | Repeat the double-bracket table once per pass. Supply `hillslope_id` as an integer and `pass_file` as a path. Include each ID from 1 through the hill count exactly once, in any order. |

The four shared paths describe channel management, profiles, weather and soils. Use stable fallow management and a non-breakpoint climate. The router checks the HBP header ID and exact calendar. Keep all hillslope passes aligned. Mixed daily and hourly surface event histories fail. A fully dry network uses interval routing for all minor-version-1 passes unless the Forest sources layout is selected.

## Tune sediment exchange

For [pollutant routing](../../requirements/pollutants.md#channel-routing),
use paired hourly HBP 2.3 from every hill, interval sediment and Parquet.
The watershed reads the panel from each pass. Use matching IDs and names.
There is no channel chemical input. The annual channel report tracks
year-end hillslope sediment and its change. The outlet report is daily.

For paired hourly HBP 2.1 and 2.3 passes, deposition and remobilization are active at every 600 s routing step. Stored mass carries across days by reach, particle class and original source. The initial loose stock is zero. Fresh channel material can erode from the start.

Both coefficients are finite, dimensionless and apply to every reach. Omit `[inputs.channel_sediment]` for two unit defaults or supply both keys.

| Parameter | Range | Interpretation |
| --- | --- | --- |
| `settling_factor` | ≥ 0 | Multiplies effective settling area. Increasing exposure promotes settling. |
| `remobilization_share` | 0 to 1 inclusive | Fraction of the shear-driven erosion allowance available first to stored sediment. Unused allowance remains available for fresh erosion. |

Example calibration values are site specific. See the [Blackwood study](../../work-packages/20261215_channel_sediment_storage/calibration/README.md). Changing a report selection never changes either coefficient. For HBP 2.0, SRC3 or an explicit daily comparison, omit both channel sediment tables. Daily routing cannot provide these interval controls or reports.

## Choose outputs

Run `wepp-forest-rs watershed runs/pw0.run.toml output --threads 8`. Workers are optional, from 1 to 16. `outputs.format` defaults to `"parquet"`. It appends channel and watershed tables to `output/interchange`. Set `outlet_timing = true` for optional Parquet timing when outlet volume exceeds 0.005 m³. The default is false. Use `format = "text"` with a new directory for `chanwb.out`, `chan.out` and `water_events.csv`. The command-line `--parquet` overrides text for comparisons.

Each optional key under `[outputs.channel_sediment]` names one CSV directly under the command's output directory, in either format. Choose distinct filenames ending in `.csv` without directories. `water_events.csv` is reserved. Omit any key to save its I/O. Omitting the table produces no extra CSVs.

| Key | Rows and interpretation |
| --- | --- |
| `budget` | One per day for the network. Check hillslope arrivals + fresh detachment + release − deposition − outlet export against `residual_kg`. The separate water residual is in m³. |
| `storage` | Daily by selected element and class. Element 0 is the network total. Check opening + deposition − release = closing by original source, in dry kg. Do not sum network totals with reach rows. |
| `steps` | Outlet mean discharge (m³/s) and mass per class (kg) for each 600 s interval. Sum the masses over a day to compare with outlet export. |

To inspect incoming fluxes without routing, run `wepp-forest-rs pass-boundary runs/pw0.run.toml > boundary.csv`. That diagnostic reads the structure and pass histories. Full climate and channel checks occur during routing.
