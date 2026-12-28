# Editable Forest-RS soils

Use the [Cedar hill 1 file](cedar.soil.yaml) as a working example.
The supported schema is `wepp-forest-soil-v1`. Set the one soil path in
the existing [hillslope run file](hillslope.md).

```toml
[inputs]
soil = "p1.soil.yaml"
```

## Changing a treatment

Keep the base soil under each OFE. Change just its optional
`specialization` object. Cedar's first survey horizon ends at 330 mm and
conducts 32.4 mm/h. This treatment sets the upper 200 mm to 100 mm/h.
The 200–330 mm interval retains 32.4 mm/h.

```yaml
specialization:
  lookup: 61857-loam-forest
  land_use: forest
  texture: loam
  surface_ksat_mm_h: 100
  interrill_erodibility_kg_s_m4: 400000
  rill_erodibility_s_m: 0.00002
  critical_shear_pa: 3.5
```

A number sets a value. A mapping such as `surface_ksat_mm_h: {multiply: 2}`
doubles the base value to 64.8 mm/h. Erosion, shear and
`bottom_conductivity_mm_h` accept the same syntax. Replace the complete
object for another treatment or remove it for untreated soil. Each load
starts from the base. The lookup label identifies the selection and does
not cause a second table lookup. WEPPpy supplies the actual land use,
including any treatment suffix, and its texture class.

## Resolution order

1. Read the OFEs in flow order. Keep `frost_and_conductivity_adjustment`
   as the V7778 KSFlag. The run file still supplies the frost input.
   Each layer includes an absolute bottom in mm. Require positive,
   increasing bottoms. The last bottom defines total depth. The boundary
   below the profile adds no soil. Prepared FC and WP are the existing
   V7778 fractions. Rock is dry mass percent. Do not substitute whole-soil
   survey water fractions for these compatibility inputs.
2. Split a layer spanning 200 mm, copying its material. Apply the erosion,
   shear and surface conductivity changes. If supplied, remove the first
   layer when its organic matter percent reaches or exceeds
   `remove_first_layer_at_organic_matter_pct`. Preserve cumulative bottoms.
   Apply `first_layer_bulk_density_g_cm3` (0.6–2.2) to the surviving first
   layer. Only with that override can `first_layer_retention` supply
   `prepared_wp_m3_m3` and `prepared_fc_m3_m3`, with 0 ≤ WP ≤ FC ≤ 1.
   WEPPpy supplies any Rosetta estimates. Apply the bottom override.
3. Restore the 200 mm break as needed. Optional hillslope `preparation`
   values set `initial_saturation_fraction` and `bottom_conductivity_mm_h`.
   Preserve the bottom for a specialization whose land use contains
   “developed”, ignoring case. Then extend the final layer to
   `minimum_depth_mm` if necessary and clip to `maximum_depth_mm`. An exact
   clip ends on the existing bottom. Never add a zero-thickness layer.
4. Set `upper_lateral_to_vertical_ratio` for bottoms through 500 mm and
   `lower_lateral_to_vertical_ratio` below that zone when provided. These
   overrides must be finite and at least one. Restore the surface break
   if a minimum-depth extension crossed it. Check the final profile with
   the same V7778 parser used for existing decks. Forest requires the same
   resolved bottom condition on all OFEs. Conflicts stop the run.

## Computational depth

The [distributed model](hillslope.md#distributed-hourly-model) uses the
last prepared bottom up to 1,800 mm. Divide this depth into 200 mm cells,
retain the final remainder and split the first cell into two equal parts.
A 580 mm profile therefore has cells 100, 100, 200 and 180 mm thick.
A 160 mm profile has two 80 mm cells. The 200 mm treatment boundary
does not require rounding the bottom. D6 cannot recover a surveyed depth
that an upstream producer already rounded or extended. Standard hydrology
retains the historical depth extension and whole-cell rule.

For water quality, provide one `buried_residue_fractions` entry per
computational cell in each OFE. Distributed chemistry credits incoming
lateral solutes at daily close using the same depth overlaps as water.

## Migration and export

Existing .sol inputs continue through their original parser. A .yaml
extension selects the YAML reader. Unknown and repeated fields fail. Keep
only one soil reference per deck. Check `capabilities --json` for
`soil_yaml_schema` and `soil_export_format` before choosing a consumer.

```sh
cargo build --release --locked
target/release/wepp-forest-rs export-soil docs/run-files/v1/cedar.soil.yaml > /tmp/cedar.sol
```

For batch publication, `export-soil -` reads a JSON array of pairs
`[identity, yaml_text]` on standard input and returns the same ordered
identities paired with V7778 text. Use unique, nonempty string identities.
An invalid member fails the batch before output. The exporter reads no
project paths from the batch. WEPPpy verifies its installed paired capacity,
binds the export to the YAML and publishes both files. The exported text
has already received the specialization. Never use it as a new base.

See the [full-history checks](../../work-packages/20261226_hourly_snowpack/storage/resolver.md).
