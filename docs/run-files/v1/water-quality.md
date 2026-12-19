# Daily hillslope chemistry

In each [hillslope run file](hillslope.md#water-quality), use
`[water_quality]` with `config = "p12.wq"`. Omit that table for a hill
without chemistry. Paths in the run file start at its directory. Paths
in the chemistry manifest start at the manifest directory. Neither
ambient variables nor existing sidecars select chemistry.

Append the [default selection](../../../examples/wq/outputs.toml) to
the schema-1 **.wq manifest** to make it explicit.

```toml
[outputs]
measures = ["runoff_n", "sediment_n", "vertical_n", "runoff_p", "sediment_p", "vertical_p"]
ofes = false
soil_layers = false
```

Each omitted key has the value above, including when the table is absent.
An explicit list replaces the defaults. For example, this alternative
requests two P losses and the closing labile P pool at all three levels.

```toml
[outputs]
measures = ["sediment_p", "vertical_p", "mobile_p"]
ofes = true
soil_layers = true
```

Set either flag alone for just that detail alongside the hillslope
summary. The flags are booleans. Unknown keys, repeated keys, unknown or
duplicate measures, empty lists and invalid combinations fail. Include
at least one hillslope measure. Layer detail requires at least one
measure with a layer boundary or pool. Include a detail-only measure
only with its flag enabled.

All hillslope commands validate these choices. Only
`wepp-forest-rs hillslopes wepp/output wepp/runs/p12.run.toml` and its
multi-control form write the native dataset. With at least one enabled
hill look for `wepp/output/interchange/H.wq.daily.parquet`. Use a fresh
output directory. A failed simulation cannot publish this staged table.
The CSV diagnostics remain independent create-new files, including the
default budget beside the manifest. Give each hill distinct paths
outside interchange. After a failed batch, preserve any existing CSVs
until an authorized [batch retry](batch.md#admission-and-retry). Supply fresh paths or retire only the known generated files. `water_quality.layers` requests a
pool CSV independently of `outputs.soil_layers`. Carbon and surface
diagnostics, operation counts, thermal variables and the full species
ledger remain CSV products. The individual `run` command keeps its
stdout view. Enabling nutrient feedback can change yields. Selecting
a report leaves that feedback intact.

## Reading the table

Check `capabilities --json` for `wq_supported = true` and
`wq_daily_schema = "wepp-forest-wq-daily-v2"`. Check Arrow metadata
`wq_schema = "wepp-forest-wq-daily-v2"` and `schema_version = "2"`
before reading. This layout is distinct from historical WEPPpy daily
chemistry. The enclosing interchange remains 1.2. Older Rust readers
can reject the manifest table. Neither an older binary nor a stale file
establishes that this run produced daily chemistry.

| Ordered field | Arrow type | Meaning |
| --- | --- | --- |
| wepp_id | Int32 | Hillslope ID |
| date | Date32 | Physical proleptic Gregorian date, including leap days |
| level | Utf8 | `hillslope`, `ofe` or `soil_layer` |
| area_ha | Float64 | Sum of length × width / 10,000 for the modeled OFEs |
| ofe_id | nullable Int16 | One-based in flow order, present on both detail levels |
| ofe_area_ha | nullable Float64 | Area of that OFE in ha, present on both detail levels |
| soil_layer | nullable Int16 | One-based, top down, only on layer rows |
| bottom_mm | nullable Float64 | Lower face depth below surface, only on layer rows |

Nullable Float64 measures follow. Selected defaults come first in
the order above, then all other requested identifiers in lexical order.
Field metadata gives descriptions and applicable units. A mixed batch
uses the union of requested columns. Unrequested and physically
inapplicable cells are null. Zero is an observed value. All-off batches
omit the file. Expect one row per (wepp_id, date) at hillslope level.
Add ofe_id at OFE level and both ofe_id and soil_layer at layer level.
Filter on level first, since details repeat contributions represented
by the summary. Rows are ordered by hill ID, date, then summary followed
by each OFE's requested details in flow and depth order. Layer counts
can differ by OFE. Intermediate layers can have all measures null when
only boundary losses were requested.

For example, with the default selection, use DuckDB to read only
daily process means.

```sql
SELECT wepp_id, date, area_ha, runoff_n, sediment_n, vertical_n,
       runoff_p, sediment_p, vertical_p
FROM read_parquet('wepp/output/interchange/H.wq.daily.parquet')
WHERE level = 'hillslope'
ORDER BY wepp_id, date
```

For each of the six fluxes sum the daily means over a complete physical
calendar year. Require one non-null result per expected date and hill
for that measure. Do not turn gaps into zeros. Use snapshots or a
declared time average for stocks.

## Measure inventory

Identifiers join a key below with one supported suffix. **N** uses
`_n` in kg N/ha, **P** uses `_p` in kg P/ha and **X** uses
`_pesticide_ID` in kg active ingredient/ha. For example,
`decay_pesticide_2` tracks the parent compound with database ID 2
(ledger species 4). Use a canonical positive decimal ID active from
initialization or a scheduled spray. Resolve the ID against that
hill's database before comparing compounds across hills. Each species
has its own column. N and P are ledger species 1 and 2. Mobile forms
are nitrate-N, labile P and the modeled parent pesticide.

Except where noted, each measure has hillslope and optional OFE
values. The layer column describes additional valid cells. Each OFE
contributes one local amount per hectare. Multiply by its hectares,
sum over every OFE and divide by total hectares. This gives a daily
spatial mean of fluxes or a spatial mean of inventories at the indicated
instant. Quantities are positive in the named direction unless signed.
The source column names the Rust inventory or ledger update under
`src/continuous/wq/`. Transport uses `transport.rs` and `runon.rs`,
cycling uses `reaction.rs`, including `coupled.rs` and `surface.rs`
where enabled. Stocks and balances use `mod.rs`.

| Key | Species | Daily meaning and source | Layer |
| --- | --- | --- | --- |
| runoff | NPX | Dissolved surface departure including passed runon, Flux.runoff | Top only |
| sediment | NPX | Exported organic N, combined organic and mineral P, or attached parent, Flux.sediment | Top only |
| vertical | NPX | Mobile loss below the profile, Flux.bottom | Deepest only |
| lateral | NPX | Mobile lateral departure, Flux.lateral | Actual donor |
| tile | NPX | Drain export, Flux.tile, requires a drain in the schedule | Actual donor |
| down, up | NPX | Mobile transfer to next deeper or shallower layer, respectively, observed at withdrawal. Layer only | Donor with such a neighbor |
| surface_in, sediment_in, lateral_in | NPX | Accepted dissolved, attached and subsurface inputs, corresponding Flux fields | None |
| applied | NPX | Delivered fertilizer or spray after efficiency, Flux.applied | None |
| uptake | NP | Soil to plant transfer, Flux.uptake | None |
| harvest | NPX | Harvest removal from plant or foliage, Flux.harvest | None |
| mineralized | NP | Mineral release, Flux.mineral | None |
| immobilized | N | Mineral N immobilization, Flux.immobilized | None |
| fixation | N | Biological fixation into crop, Flux.fixation | None |
| nitrified | N | Nitrate production, Flux.nitrified | None |
| denitrification, volatilization | N | Gaseous losses, Flux.denit and Flux.volatile | None |
| sorption | P | Net labile to sorbed transfer, negative for release, Flux.sorption | None |
| decay, washoff | X | Parent degradation and foliage to soil transfer, Flux.decay and Flux.wash | None |
| mobile | NPX | Closing Pool.mobile, including the soil parent inventory for X | Local pool |
| ammonium | N | Closing Pool.ammonium | Local pool |
| organic | NP | Closing fresh + active + microbial + stable soil pools | Local pool |
| sorbed, fixed | P | Closing Pool.sorbed and Pool.fixed | Local pool |
| plant | NPX | Closing plant or foliage inventory, Species.plant | None |
| opening, closing | NPX | Local inventory at start and end including suspended and routed stocks, Species.balance | None |
| residual | NPX | Signed opening + sources − sinks − closing, Species.balance | None |
| suspended, routed | NPX | Closing attached and dissolved stocks in timed routing, Flux.suspended and Flux.routed | None |
| stress | NP | OFE only, dimensionless growth multiplier from Species.stress, 0 to 1 | None |
| pending_dissolved, pending_attached | NPX | OFE only, incoming link stock at midnight in kg N, kg P or kg active ingredient, corresponding Flux fields ending in _kg | None |

Soil pool OFE values sum the layers. Lateral and tile layer withdrawals
sum to their respective daily OFE amounts. Gross internal crossings in
both directions sum to the ledger's `vertical` diagnostic. Only
`bottom` leaves the profile. Timed stocks require hourly timed or
breakpoint rain or furrow routing. Pending stocks require multiple OFEs
and are null above OFE 1. No concentration or inferred outlet measure
is available.

## Mass accounting

The spatial statistic describes processes. A load passing two OFE
boundaries contributes at both locations. For delivery use only terminal
runoff, sediment and lateral departures times terminal hectares.
Count bottom and tile losses independently over all areas. For an
internal link in kg, opening pending + upstream departure equals
accepted input + closing pending. Dissolved mass may continue, enter soil
or remain in routed storage. Attached mass may pass, settle into the
receiving topsoil or remain suspended. Include suspended and routed
mass once through closing, then add pending link kg once outside local
inventories. See the [balanced timed example](https://github.com/wepp-in-the-woods/wepp-forest-rs/blob/09e1354ed5ebcfc840bdb3b57e656275c9f8ddcc/docs/work-packages/20261218_water_quality/package.md).
Watershed pollutant loads and annual outlet phosphorus remain unavailable.
Simple phosphorus settings play no role in these calculations.
