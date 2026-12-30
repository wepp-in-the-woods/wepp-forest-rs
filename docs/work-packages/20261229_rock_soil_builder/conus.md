# Complete CONUS soil construction

30 December 2026 · Operator decision · [Soil package](package.md) · [R10 baseline](../20261229_rock_outcrop/r10/README.md)

**Every continental US project must be able to build soils.** Sparse or inconsistent survey information can lower confidence as far as necessary. It cannot by itself prevent generation of model inputs. This is the acceptance rule for the next implementation. The pinned R10 stack preserves the earlier classification for reproducibility.

[R10a–R10b results](r10ab/README.md) · [Decision rules](r10ab/contract.md) · [RS5 remains open](#implementation-sequence)

## What changes

The [RS4 screen](rs4/README.md) identified 112,992 candidates and 218,770 units in review across the entire national release. Review was an admission decision. In the next version a recoverable data gap becomes an audit finding. Count success only when WEPPpy can stage a complete, usable input accepted by Forest-RS. An exception record alone does not meet the requirement.

Use the national corpus to exercise the producer, then report the CONUS denominator separately. Include the contiguous 48 states and DC at a minimum. Use spatial coverage to catch mixed, boundary and unmapped footprints that a map-unit count misses. Keep the national inventory, including Alaska and territories, visible. Document the spatial mask and any area it omits. Do not infer CONUS coverage from the national record fraction.

### Surface material first

Any affirmative evidence of rock or exposed rubble at the surface must affect parameterization, even if another confirming field is absent. Inspect the first horizon, designation, near-surface restriction, component kind and name, outcrop and rubble evidence **before** texture defaults, interpolation or Rosetta. Record the triggering fields, depth reference and conflicts. Preserve a top-horizon signal on a minor component when aggregating the OFE. Never discard it because a mineral soil wins the profile selection.

Keep exposed rubble distinct from intact rock in the source and parameter records. Both must influence the represented surface, available mineral area and fresh sediment supply. A rubble identification alone does not establish zero infiltration or zero mobile fines. Specify a deterministic approximation for each material, including pure rubble, before changing the producer. Keep coarse fragments in mineral soil and a buried shallow contact distinct from exposure. Retain actual overlying soil depth and mapped canopy. Avoid double counting the same area as both intact rock and rubble.

**California hypothesis.** Missing surface protection may contribute to severe sediment overprediction on shallow soils. Test this with existing California examples and matched deeper or unexposed controls. Freeze forcing, management and routing. Separate effects of reduced erodible area from changes in water supply, runon and transport. Compare sediment generated, deposited and exported, runoff and peak response against available measurements. Distinguish hillslope erosion from channel and outlet loads. Treat the explanation as a hypothesis until those comparisons exist.

### Deterministic completion

- Retain the largest eligible mineral profile, even when an excluded alternative has a larger share. Keep the selection, alternatives and exclusions in the artifacts.
- Represent the whole footprint. Preserve known shares and account for missing shares, absent horizons, unresolved classes, missing contact conductivity and unmapped area. Specify a deterministic last resort for each remaining case. Preserve measured zeros and distinguish them from missing values. Never use a generic mineral fallback to erase evidence of surface rock or rubble.
- Preserve source values, assumed shares, contact and donor decisions, substitutions, confidence and the final effective soil and specialization for each OFE. Keep the soil database, Parquet index and model input linked. A low-confidence fallback must be inspectable without rerunning the builder.
- Preserve input validity and physical accounting. A real software failure, corrupted artifact or incompatible executable still needs a visible error. Relax the scientific evidence requirement for missing information, while continuing to require finite, physically admissible inputs and conserved area and water.

## Implementation sequence

| Stage | Deliverable | Verification |
| --- | --- | --- |
| R10a | Amend the [survey contract](../20261229_rock_outcrop/r6/soil.md) with the new classification precedence, contact handling and versioned provenance. | Cover isolated and contradictory surface signals, confirmed rock, rubble, thin soil over R, Cr, multiple restrictions, zero and missing K. |
| R10b | Complete the fallback hierarchy for every remaining footprint. Rebuild the national inventory using the same native routine as WEPPpy. | Report successes, substitutions by cause and area, unresolved generation failures and deterministic replay. Require zero CONUS failures attributable to missing survey information. |
| RS5 | Exercise the complete inputs in real projects. | Include all 14 Cedar and 34 Blackwood keys, Cedar 61829, 61859 and pure rubble 61718, Blackwood 1652136 and 464804, California shallow sites, merged OFE footprints, manual edits, restart and exports. Preserve the R10 comparison. |

These stages have no new performance gate. Independent watershed validation is follow-on work. The operator has not selected a numerical rubble conductivity, exposure multiplier or new calibration parameter.
