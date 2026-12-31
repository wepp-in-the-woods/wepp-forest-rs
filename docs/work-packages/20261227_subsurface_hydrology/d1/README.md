# D1 reference histories and water balance

27 December 2026 UTC · [Campaign](../package.md) · [Stock and flux specification](stocks.md) · [Reference inventory](manifest.csv)

## References

- **Current**. Built unmodified Rust `6a39076a5c1aa7763fd28f027ded097f0dcb22c7`. [Hill 421](stock.csv) in each basin uses the panel decks, without scratch transformations in the executable. Columns give terminal surface, lateral and baseflow totals in m³ including spin-up. Distributed uses binary64 stocks, standard binary32. Geometry and placement differ from the experimental solver. See [native attribution](stocks.md#clocks-and-recipients).
- **Matched histories**. Rust `69ba651b` with [partial depths](../../20261226_hourly_snowpack/partial/README.md), [same-index receipt](../../20261226_hourly_snowpack/lateral/README.md), [contact instrumentation](../../20261226_hourly_snowpack/contacts/observe.py), [source restoration](../../20261226_hourly_snowpack/roots/panel.py) and [Kcb](../../20261226_hourly_snowpack/kcb/README.md). The [Control and Room panel](../../20261226_hourly_snowpack/drainage/passes.csv) uses the contact build and the separate Room build in `extra`. [Planes](../../20261226_hourly_snowpack/spacing/planes.py) use the root observer for Control. The [80-cell extension](../../20261226_hourly_snowpack/invariance/README.md) and [surface build](../../20261226_hourly_snowpack/surface/build.py) separate soil and surface resolution. [Geometry and hashes](../../20261226_hourly_snowpack/surface/runs.csv) identify each comparison. Plane hill 1 repeats the first OFE on 80 × 160 m at grade 0.20. Field hills keep their own geometry.
- **N5**. Preserve `69ba651b` [legacy and combined](../../20261226_hourly_snowpack/n5/methods.md) with original settings, including Cedar Kcb 1.1 and prepared hydraulics. The Blackwood distributed legacy run failed on 20 February 1986, OFE 11 of hill 180. Only that pass comes from the [centered numerical sensitivity](../../20261226_hourly_snowpack/n5/precision.md) in retry. Keep [masks](../../20261226_hourly_snowpack/n5/masks.csv), [storm centers](../../20261226_hourly_snowpack/n5/centers.csv) and [survey support](../../20261226_hourly_snowpack/n5/surveys.csv) frozen.
- **S12**. Preserve the [calibrated Blackwood experiment](../../20261223_blackwood_diagnosis/calibrated/methods.md) at Rust `fd748085` and native `wepp_260430` at `dac3c950`. It retains ratio-25 calibration soils and the legacy pack. F25 is the native folder for this comparison. The 31 Blackwood field climates equal the N5 copies. Comparing each to the raw WEPPpy project confirms positive precipitation was already multiplied by 1.20 before N5. Never multiply it again.

[Inventory code](manifest.py) verified 7,452 Rust pass references across studies, including overlapping entries, and 601 F25 passes. Restaging N5 from raw inputs took 102.50 s and matched both published tables, including zero temperature inversions. Sidecars include empty Cedar tc.txt and wepp_ui.txt placeholders in the original archive. The distributed and standard panels span 1980–2003 at Cedar and 1980–2025 at Blackwood. Use 1982–2002 and 1982–2025 respectively for annual hillslope summaries. The fixed [controls](../controls.md) govern the split gauge record.

## Replay

From the repository root with the project analysis environment and the original offline archives, run

```sh
work=$(mktemp -d /workdir/scratch/forest-subsurface.XXXXXX)
bash docs/work-packages/20261227_subsurface_hydrology/d1/replay.sh "$work"
```

Manual only. Original scratch is `/workdir/scratch/forest-subsurface.pMVG3G`. The [recipe](replay.sh) specifies paths and commands. Python 3.12.3, NumPy 2.5.5, pandas 3.1.2, PyArrow 26.0.1 and rustc 1.92.0. Group digests use sorted path, NUL and raw SHA-256 bytes per file. Scratch paths change on repeat. Compare the individual payload digests in `files.sha256` after mapping paths. The original inventory file hashes to `f457b53f661d60001ce9212a5a18a20036251ab7b8da0f9b6c5bbdb6daa42c49`. All 14 [reading copies](../../20261226_hourly_snowpack/interflow/sources.csv) passed the [PDF checks](../../20261226_hourly_snowpack/interflow/README.md#article-collection).

All ten archived and regenerated tables matched byte for byte. The nine-table bootstrap took 171.38 s and the separate writable gradient reduction 14.87 s. Inventory took 207.35 s. Current release build took 89.88 s, then hill 421 took 7.43 and 1.13 s at Cedar and 108.18 and 12.46 s at Blackwood in distributed and standard order. The two private [daily observers](observe.py) ran concurrently in independent trees. Build and replay took 292.04 s at 1 m and 591.46 s at 2 m. All 22 distributed histories matched HBP, WAT and PASS bytes, target logs and strip counts. No abandoned launch entered the comparison.

## Checks

There were 34 distinct histories, 68 event rows, 1,056 hourly rows and three byte-identical repeat comparisons. The archived hourly maximum was 5.68434 × 10⁻¹³ mm. The [receiver probe](../../20261226_hourly_snowpack/surface/boundary.csv) transferred 0.162152, 2.309841 and 2.309841 mm below, at and above 95%. The [October sweep](../../20261226_hourly_snowpack/surface/switch.csv) changed from 6.472560 to 6.044298 mm between 60 and 30 s. The [Blackwood history](../../20261226_hourly_snowpack/surface/antecedent.csv) gives 5.29 mm more December lateral delivery and 2.72 mm less January 1 surface export on finer soil. These checks describe synthetic planes with Room.

[Paired audit](paired.py) took 45.24 s. The largest [standard hourly column residual](standard.csv) was 0.00006155 mm. Signed sums pool column hours without area weighting. On May 3, 1999, Cedar's second of two columns retained 34.58 mm for tomorrow, while column one retained zero. Adding the pending change to assigned precipitation restores 49.4 mm in each case. Winter activation depends on each column's pack and frost state. Rejoining project land use and plant records reproduced the [five 0.3 m exceptions](../../20261226_hourly_snowpack/roots/exceptions.csv), including sampled hill 561 OFE 2. Their intended assignment remains unresolved.

## D8 reservation

[Inventory](reserve.csv) · [Selection script](reserve.py) · [Prior routing use](../../20261212_watershed_validation/package.md)

Reserve barred-pro in Utah and clogging-starch in Oregon before examining scores. The first hill receives 54.87% and 3.13% of precipitation respectively on days with mean of daily extremes at or below freezing. This forcing proxy identifies the snow-dominated case. It is not observed snowfall. Both networks have prior router comparisons using common Forest passes. Use fresh matched hourly legacy drainage and the frozen candidate in both modes, holding each supplied material and management fixed. No fitting, fire specialization or substituted climate. Retain failures if the V9002 decks cannot support the candidate.

Keep complete calendar days after two spin-up years, 1988–2024 and 2002–2015. Neither project provides outlet observations. The nearest entries in local USGS GageLoc (SHA-256 `4d7a872436c4b17b2d6c5d428037e0838074119f02906900f371c42666f2b13a`) are about 3.2 and 3.9 km from the supplied outlets. The observed masks are empty. Do not transfer nearby flows or claim predictive skill. Report water closure, seasonality and timing with paired calendar-year resampling and disclose forcing, soil and management uncertainty. A gauged transfer claim would require verified catchment identity, drainage area and concurrent measured records. No scores opened.

## Independent closure

[Ledger results](ledger.csv) took 40.49 s. Each peak is the signed value at maximum absolute residual. Drift sums signed checks within a run. Layer, column, root and event checks are in m, all other residuals in m³. Summed local depths are diagnostic only. Use hill drift for physical accumulation.

- All 165,552 layer updates and 20,448 column hours closed. Largest layer and column residuals were 5.56 × 10⁻¹⁴ and 1.67 × 10⁻¹³ mm or less. The worst receiving credit discrepancy was 1.16 × 10⁻¹³ m³. The worst hourly hill residual was 1.01 × 10⁻¹¹ m³.
- Across 281,248 hill days every reconstructed close matched the next opening. Peak daily hill error including groundwater was 2.89 × 10⁻¹⁰ m³ or less. Largest signed cumulative magnitude was −7.66146 × 10⁻⁸ m³ on Cedar 601 at 2 m. Peak transit reached 81.06 m³ and pending water 7,745.06 m³.
- Maximum absolute surface, lateral and baseflow differences against published PASS were 0.001248, 0.00003052 and 0.000001898 m³ or less, within the separate publication bounds. The hourly HBP check used the original parser. These checks support proceeding to D2. They do not explain the conductivity jump.
