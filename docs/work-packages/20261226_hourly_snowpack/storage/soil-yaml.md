# A readable soil file for Forest-RS

See the [implemented compatibility contract](resolver.md) for editable OFE specializations. This earlier draft remains a reference for the water-basis investigation.

26 December 2026 · Design for review · [Cedar hill 1 YAML](cedar-1.soil.yaml) · [Storage study](README.md) · [Snowpack package](../package.md)

Use one self-contained `.soil.yaml` file per hillslope. Keep the existing TOML run file and its single `inputs.soil` path. Continue reading existing `.sol` files under their own rules. **The example is a draft. The current executable requires a [legacy soil file](../../../run-files/v1/README.md).** No conversion or new calculation runs in production.

## What a person edits

Read the OFEs in slope order. Each layer lists its bottom, material and hydraulic properties. The example reproduces the prepared surface treatment on Cedar hill 1.

```yaml
layers:
  - bottom_mm: 200
    material: Zygore-H1
    vertical_ksat_mm_h: 100
    lateral_to_vertical_ratio: 10
  - bottom_mm: 330
    material: Zygore-H1
    vertical_ksat_mm_h: 32.4
    lateral_to_vertical_ratio: 10
```

The same material occurs on both sides of the surface break. A change to surface conductivity belongs on the first layer. A correction to H1 density belongs in one material record. Materials live in the same file and can be shared across OFEs. Use ordinary names and references, without YAML anchors, implicit inheritance or external files.

## Proposed responsibilities

- **WEPPpy** writes the material and layer records after applying the management map. Keep the 200 mm surface split. Preserve actual retained depths and source identifiers. Label mass, volume, units and water basis. The example uses archived sieve-derived dry rock mass before text rounding and whole-soil volumetric retention at 33 and 1,500 kPa. Each source adapter must establish that basis, including any fallback. Record missing evidence without inventing observations.
- **Forest-RS** reads one versioned document, resolves material references, checks topology against slope and management, and builds numerical cells. Bottoms are cumulative from zero. The final bottom is the only profile depth. The bottom boundary describes the hydraulic condition below the soil. Its thickness adds no soil. Keep the existing coupled frost and conductivity control visible, with frost parameters supplied through the run file. Report the actual cell depths.
- **Provenance** identifies source records without changing the calculation. The example identifies one survey component. Mixed-source files will need provenance per material. The [WEPPpy rock contract](https://github.com/rogerlew/wepppy/blob/ef5fa09bc/docs/schemas/rock-fragment-representation-contract.md) distinguishes rock mass, fragment volume and surface cover. Preserve raw volume observations and near-saturation estimates as evidence until their use is qualified. The [whole-soil water contract](https://github.com/rogerlew/wepppy/blob/ef5fa09bc/docs/schemas/whole-soil-water-capacity-contract.md) documents the legacy preparation and the checks required for a replacement.

## Before implementation

1. Agree on the treatment of partial terminal cells, a measured restrictive contact, missing water limits and mixed-source provenance. The example has a 1,600 mm bottom. The archived consumer extended it to 1,800 mm. The example is not a specification for truncating or extending a profile.
2. Require a schema identifier. Reject duplicate and unknown keys, multiple documents, aliases, nonfinite values, unresolved materials, unordered or repeated bottoms, invalid retention pairs and inconsistent OFE counts. Point errors to the file and offending field. Keep the draft identifier unsupported in production.
3. Test serialization separately from science. A lossless migration test must retain the prepared legacy water values and legacy depth behavior. **The physical example cannot serve as that test.** H1 in the [source table](source.csv) has field capacity 0.259 and wilting point 0.135. The prepared file has 0.3841 and 0.2002 before Forest applies its volume factor. Feeding the whole-soil pair through the existing conversion would multiply it by that factor again.
4. Before activating a physical reader, compare zero-rock, rocky, restricted and freeze–thaw histories in both hydrology modes. Verify cell stocks, infiltration, conductivity, drainage and conservation. Keep defaults and existing projects stable. Coordinate the WEPPpy writer, Forest run-file documentation, validation commands and migration tests together.
