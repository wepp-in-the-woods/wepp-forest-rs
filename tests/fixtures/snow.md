# Snow comparison fixtures

Prepared December 23, 2026 for [Blackwood S13–S16](../../docs/work-packages/20261223_blackwood_snow/package.md).
These are manual research inputs. Keep checksummed decks unchanged.
For historical replays use the study executable. Since `e2b06c0a`,
omitting settings selects distributed D6 and Harder–Pomeroy with the
hourly pack. In scratch, set `precipitation_phase = "legacy_rst"` under
`[inputs.snow]` for legacy snow controls and top-level
`distributed_hydrology = false` for standard hillslopes. Use the pinned
build for earlier distributed physics. See [migration](../../docs/run-files/v1/README.md#snow-migration).

From the repository root, verify the
portable files and reproduce the opening comparison with the
[analysis environment](../../docs/python.md).

```sh
sha256sum --quiet -c tests/fixtures/snow.sha256
.venv/bin/python -B docs/work-packages/20261223_blackwood_snow/baseline.py
```

## Airborne snow grids

The [2022 Truckee mosaics](blackwood_snow/aso/) from
[USBR RISE 72713](https://data.usbr.gov/catalog/6401/item/72713)
include 50 m depth and SWE in metres for March 10–11, April 8–9 and
May 14. Git LFS stores these six GeoTIFFs separately from the 362
opening checks. If only pointers are present, restore the objects from
a checkout or remote that has them. Verify the hydrated bytes before the
[spatial comparison](../../docs/work-packages/20261223_blackwood_snow/spatial/README.md).

```sh
git lfs checkout 'tests/fixtures/blackwood_snow/aso/*.tif'
sha256sum --quiet -c docs/work-packages/20261223_blackwood_snow/spatial/aso.sha256
```

## Blackwood controls

[Seven hills](blackwood_snow/hills.csv) cover 26 OFEs. Locations are centroids
in degrees, elevation in m and aspect in degrees from the
`graceful-ratification/watershed/hillslopes.parquet` inventory, keyed by WEPP ID.
Keep H195 and H149 for the Ward comparison, H210 and H417 for higher terrain,
and H14/H16 and H417/H572 for the drainage contrasts.

- [Run files and inputs](blackwood_snow/runs/) come from
  `blackwood-three-TOsLHmyQ/P25/full/{distributed,standard}/runs`.
  The shared inputs are identical between modes. Distributed uses
  `pN.run.toml`. The standard copy has been renamed to `pN.standard.run.toml`.
  Both match the original [distributed](../../docs/work-packages/20261223_blackwood_diagnosis/calibrated/distributed-passes.csv)
  and [standard](../../docs/work-packages/20261223_blackwood_diagnosis/calibrated/standard-passes.csv)
  deck hashes. Both write the same pass name. Use separate scratch directories
  for any reruns. These CLIGEN files already include the ×1.20 adjustment.
- [Original weather](blackwood_snow/original-weather/) comes from
  `/wc1/runs/gr/graceful-ratification/wepp/runs`. Keep it separate for S15.
  Each of the seven hill files and the watershed climate (`pw0.cli`) has
  16,802 daily records. Comparing tokens with the corresponding S12 file in
  `runs/` confirms every positive depth was multiplied by exactly 1.20
  and all other fields are unchanged. Full watershed routing still requires
  the complete S12 project.
- [Distributed reference rows](blackwood_snow/reference/) retain all
  January 1980–December 2025 dates including spin-up. Each gzip CSV selects
  `year,julian,OFE,Area,P,RM,Snow-Water` in original row order from
  `distributed/hills/N/interchange/H.wat.parquet`, with 17 significant digits.
  The [source hashes](blackwood_snow/reference/sources.csv) identify the full
  Parquet files. Area is in m². P, rain plus melt and closing SWE are in mm.
  Difference SWE within each OFE. Use area weights to aggregate depths.
  See [S12 methods](../../docs/work-packages/20261223_blackwood_diagnosis/calibrated/methods.md)
  for model revisions, watershed inputs and scoring.
- [NRCS AWDB observations](blackwood_snow/observations/sources.csv) preserve
  the returned JSON including flags. The manifest gives uncompressed SHA-256
  and queries for the same series. Live records may change. See the [S8 site
  table](../../docs/work-packages/20261222_s8_blackwood/calibration/storm/sites.csv)
  for coordinates, elevations in feet and the UTC−8 station clock.

| Daily file | Site | First depth date | First temperature date |
|---|---|---|---|
| 848 | Ward Creek #3 | 2003-08-18 | 1989-09-30 |
| 809 | Tahoe City Cross | 2003-08-18 | 1988-11-02 |
| 724 | Rubicon #2 | 2003-08-18 | 1989-09-30 |
| 784 | Palisades Tahoe | 2002-08-19 | 1989-09-30 |

The four daily files include PREC and WTEQ for 1982–2025 plus January 1,
2026. Preserve gaps and flags. PREC is cumulative water-year precipitation,
WTEQ is SWE and SNWD is physical depth, all in inches. Multiply by 25.4 for mm.
Handle October 1 before differencing PREC. Daily endpoints correspond to the
following midnight in the S8 comparison. TMIN, TMAX and hourly TOBS use °F.
Dated Ward files cover parts of the 1996 and 2014 storms. Ward soil records
start in August 2003 and include STN (°F) and SMS (%) at 2, 8 and 20 inches
below the surface. Use both element and depth as keys.

## Independent field controls

Copied from [openWEPP at 9a640496](https://github.com/rogerlew/openWEPP/tree/9a640496cc37feec3a2f3ca8e6b50f9ef5c566cb/tests/fixtures).
The three directories below retain the original decks, sidecars, observations,
metadata and README files byte for byte. References to commands, specifications
and paths outside those directories in the donor notes refer to that revision.
The legacy `.run` and openWEPP `.native.run.toml` files retain their original
schemas. Build separate Rust controls before using them with this CLI.
Keep the Snowbird scaled climate separate from its original.

| Fixture | Hills | Observation inventory |
|---|---:|---|
| [SNOTEL](snotel_observed/README.md) | 5 | [SWE, depth, density and temperature where available](snotel_observed/observations/manifest.json), including CSS Lab |
| [Snow and frost](snowfreeze_observed/README.md) | 5 | [Frost tubes and soil temperatures](snowfreeze_observed/observations/manifest.json) with different observation methods |
| [Forest cover](cancov_forest/README.md) | 14 | [Site records, profiles and provenance](cancov_forest/observations/manifest.json) shared across cover classes |

Use the provider credits and units in each manifest. The donor
[license](../../third_party/openwepp/LICENSE) and [notice](../../third_party/openwepp/NOTICE)
are retained here. See [evidence and limits](../../docs/work-packages/20261223_blackwood_snow/evidence.md)
before pooling sites or interpreting historical model results.

## Precipitation phase

[The Tahoe extract](precip_phase_observed/tahoe.csv) contains the header and
15,782 unmodified KTRK and KTVL records in original order. Cite Jennings et al.,
[Dryad v1](https://doi.org/10.5061/dryad.c9h35) (CC0), and UCAR RDA ds464.0.
Check the station and time conventions before matching events. These are
regional phase observations, distinct from SNOTEL and Blackwood forcing.

The [archive notes](precip_phase_observed/jennings2018/VENDORED_ARCHIVE.md)
describe openWEPP's Git LFS setup. Here the 1,206,721,342-byte global file 2
is a local, ignored copy. The regional extract, remaining source files and
checksums are portable. To restore the full archive on another machine, copy
the hydrated file from the donor or download file 2 from Dryad. Verify and
compare the extract from the repository root.

```sh
cd tests/fixtures/precip_phase_observed/jennings2018
file=jennings_et_al_2018_file2_ppt_phase_met_observations.csv
cp "/workdir/openWEPP/tests/fixtures/precip_phase_observed/jennings2018/$file" .
sha256sum -c SHA256SUMS
LC_ALL=C grep -E '^(Station_ID,|KTRK,|KTVL,)' "$file" | cmp - ../tahoe.csv
```
