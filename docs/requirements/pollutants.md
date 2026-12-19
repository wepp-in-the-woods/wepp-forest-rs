# Pollutant export and routing v1

**Hillslope-only sources confirmed · 19 December 2026** · [Work package, evidence and checks](../work-packages/20261219_pollutants/package.md)

The primary goal is to estimate **how much hillslope-derived pollutant
reaches the watershed outlet**. Map annual hillslope export, see where
hillslope sediment accumulates and follow daily delivery at the outlet.
Reporting frequency leaves the water and sediment routing clock unchanged.
This branch implements v1 in the Rust CLI. Try the
[connected example](../run-files/v1/README.md#add-a-pollutant-panel).
The installed WEPPpy release does not select it yet.

## Scope and assumptions

**Only hillslopes supply pollutant mass in v1.** Concentration measurements
may be sparse on hillslopes and unavailable for channels. Users can share
a panel across similar hillslopes without estimating channel chemistry.

- Runoff generated on the channel adds water and can lower dissolved concentrations.
- Fresh channel erosion adds sediment that competes for transport capacity.
- Neither adds pollutant mass. Deposited hillslope sediment retains its
  associated pollutant mass and can carry it downstream when remobilized.

This boundary defines what the model estimates. Actual channel material
may contain pollutants. Where those sources matter, the modeled hillslope
contribution can be lower than the measured whole-watershed load.

A concentration on each water pathway and a concentration on exported dry
sediment describe one constituent. The user supplies these independently.
The dissolved fraction varies with water volumes and sediment yield. The
coefficients do not predict adsorption, desorption, chemical transformations,
crop uptake or exhaustion of a source. Do not interpret their ratio as a
calibrated equilibrium constant. WEPP-WQ has a separate input and mass budget.
Never combine its loads with these estimates implicitly.

- Support multiple named constituents, including phosphorus. Size arrays from
  the input. Use 1, 50 and 100 constituents as test cases. There is no
  fixed model limit.
- Use explicit TOML paths. Ignore `phosphorus.txt` in Rust. No automatic
  migration, filename probing or special treatment of a phosphorus ID.
- Keep coefficients in hillslope binary pass (HBP) metadata once per hill.
  Daily and hourly payloads stay independent of the number of constituents.
- Report hillslopes and channels annually and the outlet daily. Existing
  water, sediment, EBE, LOSS and WEPP-WQ reports retain their meanings.

Use the same IDs and names on all hillslopes. Allow concentrations to vary
by hill. Tile drainage uses the lateral concentration because the four
coefficients distinguish three water pathways and one sediment pathway.
Keep tile volume separate in the underlying water reports.

## Inputs and ownership

Add an optional entry to the existing hillslope run file's `[inputs]` table.
Resolve it relative to the run file, as for [other inputs](../run-files/v1/README.md).
Hillslopes can share a file or use different concentrations.

```toml
[inputs]
pollutants = "forest.pollutants.toml"
```

Example pollutant file with illustrative values. Define the mass basis
explicitly in the ID and name, particularly for elemental versus compound mass.

```toml
schema = "wepp-forest-pollutants-v1"

[[constituent]]
id = "TP"
name = "Total phosphorus as P"
surface_mg_l = 0.003
lateral_mg_l = 0.004
baseflow_mg_l = 0.005
sediment_mg_kg = 1000.0

[[constituent]]
id = "NO3_N"
name = "Nitrate as N"
surface_mg_l = 0.5
lateral_mg_l = 1.2
baseflow_mg_l = 0.8
sediment_mg_kg = 0.0
```

The file reader owns validation. Require a supported schema, at least one
entry, unique nonblank case-sensitive IDs, nonblank names and four finite
nonnegative concentrations per entry. Reject unknown fields. Zero explicitly
excludes a pathway. Flag the file, ID and field on error. A missing named
file is an error. Omitting the input on every hill retains the original run.

The watershed reads all pollutant inputs from hillslope passes. There are
no channel concentration fields or watershed pollutant file in v1.

### Pass boundary

The [Rust writer](../../src/continuous/hbp.rs) and
[reader](../../third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/layout_parser.rs)
use **Forest Rust HBP 2.3** for configured passes. The producer marker is
`wepp-forest-rs/interval-pollutants-v1`. Every day carries payload minor 2.
The [HBP contract](../work-packages/20261219_hbp23/package.md#file-format)
preserves the 2.2 directory, daily bytes and compressed blocks. EVENT
records retain 24 hourly volumes, 24 hourly sediment masses and 144 rows
of water and five class masses. Regenerate the older
`wepp-forest-rs/pollutants-v1` prototype from its original deck.

Daily 2.0, historical 2.1 and ordinary hourly 2.2 keep the four legacy doubles
after particle diameters. Only 2.3 replaces those slots with this table.
Numbers use little-endian encoding. Strings start with a u32 byte count
followed by UTF-8 bytes.

```text
count: u32
repeat count times, in ascending ID byte order
    id: string
    name: string
    surface_mg_l, lateral_mg_l, baseflow_mg_l, sediment_mg_kg: f64 each
```

The whole-file CRC covers this table. Check lengths against available
bytes before allocation. Reject unknown layouts. Keep event timing, calendar,
water, sediment and state payloads intact. Each panel adds 32 bytes of
coefficients per constituent per hill plus identifiers, names and framing.
Changing a file requires refreshing the corresponding passes.

At watershed intake, join by ID and check names and the complete ID set
across the hillslope passes. Allow different coefficients
and file order. Fail before routing on missing hillslope panels, duplicate
IDs, mismatched definitions or incompatible layouts. An entirely unconfigured
network continues on its existing path. Regenerate passes when requesting
pollutants from an old project. A legacy four-double block never enables v1.

## Calculation and conservation

All stocks and transfers below use kg of the named constituent. Accumulate
in double precision before rounding for display. Use the fluxes that cross
the [pass boundary](../../src/pass_day.rs), including subsurface-only days.
For water volume V in m³ and exported dry sediment S in kg,

```text
surface     = 0.001 × V_surface × C_surface
lateral     = 0.001 × (V_lateral + V_tile) × C_lateral
baseflow    = 0.001 × V_baseflow × C_baseflow
dissolved   = surface + lateral + baseflow
particulate = 0.000001 × sum(S_class) × C_sediment
total       = dissolved + particulate
```

One m³ contains 1,000 L and one kg contains 1,000,000 mg. The water factor
is their ratio. Apply the sediment coefficient once to the delivered interval kg.
Rounding water to the nearest 10⁻⁹ m³ leaves those kg unchanged. A surface
delivery rounded to zero omits its associated mass. Round lateral, tile
and groundwater volumes separately on their actual dates.
Use [Forest hillslope accounting](https://github.com/wepp-in-the-woods/wepp-forest/blob/21b838a04/src/endchn.for#L129-L145)
as a check for matching inputs. Hillslope detachment alone cannot establish delivery.

### Channel routing

1. Sum upstream exports and local hillslope inputs at each confluence.
   Baseflow carries the original hill's load to the [first admitting
   reach](../../src/channel.rs). If no reach admits the water, the load
   appears only in hillslope production. This includes runs with groundwater
   enabled on the hills but disabled in the watershed. Exclude that bypass
   when reconciling network inputs against export, loss and storage.
2. **Dissolved.** [Mix once per reach per day](../../src/channel_pollutants.rs).
   Add admitted inputs to the opening stock. Divide that mass among
   discharge, closing water storage and positive net transmission loss in
   proportion to their volumes. These destinations are available on the
   daily water balance. A negative net loss supplies clean water. Carry
   the stored share to tomorrow. If all volumes are zero, the mass must
   also be zero.

   With a closed water balance the sum of destination volumes equals the
   available water. The existing MC4 solver can leave a [water residual](../work-packages/20261219_pollutants/package.md#water-accounting).
   Using the destination sum keeps that discrepancy from creating or
   destroying chemical mass. It leaves the underlying water discrepancy
   visible and can affect predicted concentrations. V1 does not resolve
   within-day dissolved peaks.

3. **Particulate.** Follow the [existing sediment exchange](../../src/channel_storage.rs)
   every 600 seconds by particle class. Keep head and side arrivals separate
   in suspension. Both [R3 updates](../../src/channel_r3.rs) apply their
   accepted passage, bed pickup and capacity fractions to the tracer.
   Capacity rejects return to the bed. Fresh erosion supplies zero chemical. When a fraction of the hillslope sediment in a
   class settles or moves off the bed, the same fraction of its pollutant
   moves with it. Preserve that association through repeated deposition and
   release. Never apply a hillslope concentration to total channel sediment.
4. Closing inventories become the next opening inventories, including across
   years. Reset only the reporting sums. Use zero constituent stock for a
   clean cold start and document any initial water or sediment assumption.
   Preserve the [midnight invariants](midnight-rollover.md#what-must-stay-true).

## Interchange reports

Write exactly these pollutant tables under `output/interchange/` for a
configured, connected run. Keep internal transfers and balance residuals
in development checks. Label loads and concentrations in WEPPpy as
**hillslope-derived**. Discharge and outlet sediment include all sources.

| File | Frequency | Question |
| --- | --- | --- |
| `pollutant.hill.parquet` | Annual | How much did each hillslope supply? |
| `pollutant.channel.parquet` | Annual | Where did hillslope sediment accumulate or leave the bed? |
| `pollutant.outlet.parquet` | Daily | How much reached the outlet each day? |

Use calendar years and include dry periods. Write Parquet `schema_version = "1"`
and field units. Use Arrow `Int16` for `year`, `julian` and `water_year`,
`Int32` for `wepp_id`, `Utf8` for `constituent_id` and `Float64` for
measurements. Only outlet concentrations can be null. In each table,
`total_kg` is the sum of `dissolved_kg` and `particulate_kg` from hillslopes.

### pollutant.channel.parquet

One row per **(year, wepp_id, constituent_id)**. Join to
[annual channel LOSS](../../src/interchange/loss.rs) by year and element ID.

| Column | Meaning |
| --- | --- |
| `year` | Calendar year |
| `wepp_id` | Channel element ID |
| `constituent_id` | Pollutant ID |
| `hillslope_sediment_end_kg` | Dry hillslope sediment in this reach's bed at year-end |
| `hillslope_sediment_change_kg` | Year-end stock minus stock at the start of the year |
| `discharge_m3` | Annual volume of water leaving the reach |
| `dissolved_kg` | Pollutant exported in water |
| `particulate_kg` | Pollutant exported on hillslope sediment |
| `total_kg` | Annual pollutant export |

**Read the sign.** A reach that starts with 250 kg and ends with 150 kg
reports −100 kg. Positive change means net accumulation. Zero means the
same amount remained, even if sediment moved during the year.

Count material originating on any contributing hillslope, including grains
that previously settled upstream. Exclude sediment eroded from channels.
Sum the [stored hillslope mass](../../src/channel_storage.rs) across particle
classes after the final routing step. Use the actual opening stock for the
first year and the preceding year-end stock thereafter. The current clean
start has zero stored sediment. Exclude suspended material from these bed
columns. For a mass balance include the change in both bed and suspension.

Sediment stocks, their changes and discharge repeat across constituents.
WEPPpy should use one value per reach and year for maps and totals. Do not
sum those values across pollutants.

### pollutant.hill.parquet

One row per **(year, wepp_id, constituent_id)** at the hillslope boundary
before channel admission. Include `area_ha`, `surface_kg`, `lateral_kg`,
`baseflow_kg`, `dissolved_kg`, `particulate_kg`, `total_kg` and
`yield_kg_ha` (total divided by hillslope area in hectares). Produce this
table from the hillslope run so stand-alone hillslopes also have results.

### pollutant.outlet.parquet

One row per **(year, julian, constituent_id)** for every simulated calendar
day, including leap days and days without flow. Use the [watershed calendar](../../src/interchange/mod.rs).
Sum the terminal reach's routing steps for each day before computing concentrations.

| Column | Meaning |
| --- | --- |
| `year` | Calendar year |
| `julian` | Day of year starting at 1 |
| `water_year` | Water year of the reporting date |
| `wepp_id` | Outlet channel element ID |
| `constituent_id` | Pollutant ID |
| `discharge_m3` | Daily outflow volume |
| `sediment_kg` | Dry sediment exported that day from all sources |
| `dissolved_kg` | Daily pollutant export in water |
| `particulate_kg` | Daily pollutant export on sediment |
| `total_kg` | Daily pollutant export |
| `dissolved_mg_l` | Flow-weighted dissolved concentration |
| `total_mg_l` | Flow-weighted total concentration |

Compute each concentration as 1,000 times its daily load in kg divided by
daily discharge in m³. On zero-flow days retain the row with zero exports
and null concentrations. Annual sums of discharge and pollutant loads must
match the outlet reach's annual row for that constituent.

## Release sidecars and WEPPpy

Both role sidecars carry this subset of `features`. Version 1 binds the hillslope-only source rule, TOML schema and the
three report schemas and frequencies above. It is independent of run-file and
HBP version numbers.

```json
{
  "pollutants_supported": true,
  "pollutants_version": 1,
  "pollutants_hbp_schema": "2.3",
  "phosphorus_txt_supported": false
}
```

The [CLI](../../src/main.rs) owns these declarations. The
[release generator](../../tools/release_sidecars.py) copies its
`capabilities --json` result to both role sidecars after checking the
pair. The default HBP fields describe ordinary hourly 2.2 output.
`pollutants_hbp_schema` describes configured passes. Issued releases
remain unchanged.

**WEPPpy pollutant integration is on hold for a separate work package.**
The pinned checkout reads the new tables through its generic preview and rejects the unpinned build.
The following rules describe the required selection behavior.

WEPPpy must verify both executable identities, roles and hashes using its
existing release checks. Compare declarations on **both** roles. Require a
JSON Boolean for support, an integer version of 1 for the enabled model,
and compatible run-file and pass capabilities. Keep the version separate
from the Boolean selection API.

| Verified pair | WEPPpy behavior |
| --- | --- |
| Both declare pollutants v1 and legacy false | When requested, write only hillslope pollutant references, then read annual hillslope and channel rows and daily outlet rows by ID and date. Skip legacy P staging and parsing. |
| Known legacy Forest pair with established `phosphorus.txt` support | Keep the existing legacy adapter and reports. Reject a multi-constituent request. |
| Both omit the new declaration or both disable it | No v1 support. Absence alone establishes no legacy capability. Keep ordinary runs available. |
| Partial, conflicting, malformed or unknown declarations | Report the incompatible pair or version. Never silently drop a requested panel or retry using the legacy file. |

An enabled binary can still run an unconfigured deck. Expect reports only
for configured runs. A missing requested table or incompatible output schema
is an integration error. Never infer support from a release date, nullable
legacy report columns, file presence or WEPP-WQ availability.
