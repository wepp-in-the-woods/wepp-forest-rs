# Physical calibration controls

26 December 2026 · [Hourly snowpack package](package.md) · [Transfer study](qualification.md)

Expose four quantities with distinct physical effects. Three already
have public names. Add one rate multiplier to the candidate. Use the
same values everywhere for the first generalization study. **No fit
has been performed.** The ranges below are for subsequent sensitivity
analysis, separate from parser validity and from any adopted calibration.

| Proposed control | Reference | Initial sensitivity range | What can constrain it |
|---|---:|---:|---|
| `hp_phase_temperature_offset_c` | 0 °C | −1 to +1 °C | Reported phase during wet hours near freezing |
| `albedo` | 0.50 | 0.50–0.84 | Reflected and incoming shortwave over snow |
| `fresh_snow_density_kg_m3` | 100 kg/m³ | 60–110 kg/m³ | New SWE and new depth during cold snowfall |
| `compaction_rate_multiplier` | 1 | 0.5–2 | Depth loss in dry periods with stable SWE, starting from measured mass and depth |

## Run-file contract

**Proposed syntax for N3.** The current [reader](../../../src/runfile.rs)
does not accept `snowpack_model` or `compaction_rate_multiplier`.
Keep the same table on each participating hillslope and the watershed
for its local channel planes. Regenerate passes from the original start.

```toml
[inputs.snow]
snowpack_model = "single_layer_hourly"
precipitation_phase = "harder_pomeroy_hourly"
hp_phase_temperature_offset_c = 0.0
albedo = 0.50
fresh_snow_density_kg_m3 = 100.0
compaction_rate_multiplier = 1.0
```

* Omitted model or `legacy_forest` preserves the existing pack,
  [validation and aliases](../../run-files/v1/README.md#snow-and-precipitation-phase).
  Keep the existing all-three override rule in that path. Reject the
  new compaction control on legacy. Selecting H–P alone must never
  switch snowpacks. Omitted phase stays `legacy_rst` in either pack.
* In `single_layer_hourly`, allow fresh density on its own. Keep the
  `newsnw` alias and the 100 kg/m³ default. Require a finite positive
  value up to the inherited 522 kg/m³ fresh-snow ceiling. Reject
  out-of-range candidate inputs instead of silently mapping different
  values to the same density. Check representability in the water
  precision at input conversion. Existing legacy capping is unchanged.
* Remove `ssd` or `settling_density_threshold_kg_m3` when migrating
  to this candidate. Reject either spelling there. The continuous law
  has no stopping density. A rate multiplier of 1 retains the published
  reference viscosity. Require a finite positive multiplier.
* Keep `rst` or `rain_snow_threshold_c` for RST comparisons, and the
  finite temperature offset for H–P. No simultaneous adjustment.
  Report which setting is active for the selected phase. Keep the
  current finite albedo fraction in [0, 1]. Reject unknown keys and
  duplicate aliases. Put defaults and validation in the run-file
  reader. No secondary CLI, environment or sidecar settings.

## Rationale

**Phase.** The [existing hourly rule](../20261223_blackwood_snow/phase.md)
adds the offset to solved hydrometeor temperature. Every +1 °C
multiplies rain-to-snow odds by almost eight. The initial range already
spans most of the transition at its midpoint. Leave it at zero without
independent phase evidence. The [earlier +3.25717 °C fit](../20261223_blackwood_snow/calibration/README.md)
may have compensated for other errors. It reduced discharge skill in the
[watershed comparison](../20261223_blackwood_snow/watershed/README.md).
Do not transfer it to the new pack.

**Albedo.** Retain 0.50 for [legacy compatibility](../20261221_snow_albedo/package.md)
and a matched first comparison. A common fraction does not imply
identical absorbed energy. The legacy calculation embeds an empirical
conversion coefficient. The candidate uses incident energy directly.

[Col de Porte measurements](albedo.csv) give a sunlight-weighted
reflectivity of 0.646 for 21,561 hours with measured snow, albedo and
positive sunlight. These cover 94.01% of incident energy over measured
snow. The 18 winter values span 0.590–0.684. Calculate the ratio of
summed reflected to incoming sunlight for each day with more than
five usable hours. The 5th and 95th percentiles of 2,319 daily ratios
are 0.500 and 0.838. These describe variability within this record.
A fixed seasonal value should be checked against seasonal measurements.
The rounded 0.65 case is an informative sensitivity. No Blackwood
optimum follows from French field data.

**New volume.** [Helfricht et al. (2018)](https://hess.copernicus.org/articles/22/2655/2018/)
found a mean hourly new-snow density of 68 kg/m³ with a standard
deviation of 9 kg/m³ and summarized reported means of 70–110.
The trial range rounds the lower hourly comparison to 60 and includes
the existing 100. A daily depth increment includes settling. Prefer
short accumulation intervals, check gauge and temperature agreement
and account for compression of any opening pack. Do not infer fresh
density directly from total pack SWE divided by depth.

**Settling.** Multiply the load-driven rate inside the analytic
[creep calculation](../20261223_blackwood_snow/load/README.md#continuous-hourly-update).
This divides the reference viscosity by the multiplier. Preserve
the stress, density and temperature dependence from
[Vionnet et al. (2012), section 3.4](https://gmd.copernicus.org/articles/5/773/2012/gmd-5-773-2012.pdf#page=7).
Apply it before integration, never to final depth or SWE.
The half-to-double bracket is a proposed reciprocal sensitivity test.
For scale, the 5.05 °C separation between mean modeled and buried
temperatures in the [joint nighttime sample](../20261223_blackwood_snow/coupled/temperature.csv)
corresponds to a factor of 1.66 in the rate at otherwise fixed state.
That comparison cannot establish actual snow viscosity. Changing the
multiplier to hide a thermal bias would compromise transfer.

**Keep longwave separately testable.** In the [earlier audit](../20261223_blackwood_snow/radiation/README.md)
the empirical net flux discrepancy at freezing was +35.8 W/m² on
dry nights and −0.5 during rain. A constant heat adjustment would
affect both. Hold emissivity, latent heat and heat capacity fixed.
No general melt multiplier, free longwave offset or drainage threshold.

## One-hour checks

Use these independent values when implementing the interface.

| Fixed input | Vary one parameter in table order | Expected response |
|---|---|---|
| 10 mm precipitation at 0.441202716 °C particle temperature | Offset −1, 0, +1 °C | 8.88884, 5.00000, 1.11116 mm snowfall before melt. Rain is the remainder. |
| 300 W/m² sunlight at snow | Albedo 0.50, 0.65, 0.84 | 150, 105, 48 W/m² absorbed. Zero effect in darkness. |
| 10 mm new SWE on bare ground without heat input | Density 60, 100, 110 kg/m³ | 0.16667, 0.10000, 0.09091 m fresh depth before later settling. |
| 200 mm SWE in 1 m of snow at −2 °C, one dry hour at fixed mass and temperature | Rate 0.5, 1, 2 | Final depth 0.99763624, 0.99530894, 0.99075985 m. SWE stays 200 mm. |

At identical imposed forcing in the isolated immediate-release column,
changing either geometry parameter must leave ice mass, temperature,
melt and delivery unchanged. Check the [earlier comparison](../20261223_blackwood_snow/load/pairs.csv).
Connected frost and soil responses may change with snow geometry.

## Reproduction

The [script](evidence.py) reads the [pinned observations](../20261223_blackwood_snow/outflow/sources.py)
and [complete-day history bounds](../20261223_blackwood_snow/col_de_porte/coverage.csv).
Data adapted from [Morin et al. (2012), PANGAEA](https://doi.pangaea.de/10.1594/PANGAEA.774249)
under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
Use the published [albedo sampling procedure](https://essd.copernicus.org/articles/4/13/2012/essd-4-13-2012.pdf#page=6).
The archive stores fractions despite its percent heading.

Run from the repository root with the [analysis group](../../python.md).
Reuse a verified source directory containing 774238.tab and 774240.tab
or acquire the earlier archive with the command shown. The script
prints the one-hour examples and writes both inventory tables in scratch.

```sh
b=docs/work-packages/20261223_blackwood_snow
n=docs/work-packages/20261226_hourly_snowpack
src=$(mktemp -d)
work=$(mktemp -d)
sha256sum --quiet -c tests/fixtures/snow.sha256
.venv/bin/python -B "$b/outflow/sources.py" "$src"
.venv/bin/python -B "$n/evidence.py" "$src" "$work"
cmp "$n/albedo.csv" "$work/albedo.csv"
cmp "$n/stations.csv" "$work/stations.csv"
```

All 362 fixture checks passed. Both independently verified copies
of the Col de Porte archive produced identical tables and examples.
