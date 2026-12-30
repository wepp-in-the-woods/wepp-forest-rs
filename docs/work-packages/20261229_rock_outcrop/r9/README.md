# R9 · Paired survey and weather inputs

29 December 2026 · Local WEPPpy qualification · [Campaign](../package.md) · [Results](results.json) · [Five OFEs](multi.json) · [Replay](#reproduce-the-checks)

**The isolated project job delivered typed soil and weather inputs to both Forest roles.** Each of 12 synthetic projects ran 731 days through the outlet. The identical daily forcing comparison isolates the effect of switching to hourly air in this fixture. It does not estimate performance on measured Cedar or Blackwood weather.

The job uses WEPPpy revision `e9c771ecc` on `feat/r9-forest-inputs`, combining [R7](../r7/README.md) with the GW8 runner at 8b20cc79f. Forest-RS 0d130a8b uses [soil v2](../../../run-files/v1/soil.md#soil-v2), distributed drainage, Harder–Pomeroy and the hourly pack. The writer emits interval recharge HBP 3.0. The reader uses watershed v3 and the GW8 channel and groundwater defaults. CLIGEN-RS b63800b produced all climates. The survey catalog and wepppyo3 5cc9973 use the October 2026 R7 projection. The installed WEPPpy pair and existing presets remain unchanged.

## What reached the outlet

Total routed water in m³ over 2019–2020. The single hill and channel share the center series in the first pair of columns. The second pair keeps the center series on the channel and uses an independent hill series with both daily extrema 0.5 °C warmer. The day-by-day donor, station, burn 17, mask, precipitation and management stay fixed between reconstruction choices.

| Synthetic humidity source | Shared daily | Shared hourly | Separate daily | Separate hourly |
| --- | ---: | ---: | ---: | ---: |
| gridMET RH extrema | 29,313.2 | 28,485.0 | 26,804.4 | 26,502.3 |
| Daymet vapor pressure | 25,902.5 | 25,565.1 | 24,540.0 | 24,401.7 |
| PRISM VPD extrema | 29,109.5 | 28,498.3 | 26,728.5 | 26,500.9 |

Hourly air reduced total delivery by 0.56–2.83% in these six pairs. All had 438 wet dates. The largest absolute daily basin residual was 0.0000515 m³. The largest absolute signed residual accumulated over a run was 0.000918 m³ or less. The [independent audit](audit.py) reads both effective controls, checks staged inputs, passes and output digests, reconciles daily gauge volume and sediment from the Parquet records with the reported totals, and verifies all dates. Sediment totals were below 0.016 kg per run. These small loads provide an identity check only.

CLIGEN's daily v2 and hourly v3 products agreed exactly on their shared data columns except the run ID and generation profile. The center series also matched the independently prepared [R6 reference products](../r6/weather.json) except for run ID. The comparison includes storm duration, intensity, peak fraction, daily air and humidity, scalar dew point, solar radiation, wind, mask and leap day. Each v3 record carries 24 temperatures. Daily extrema were recovered within the test tolerance of 0.00001 °C. The [R6 receiving-day phase check](../r6/climate.md#independent-witnesses) remains the cross-midnight witness.

## Soil and management

The core fixture uses the Grand Lake example geometry and existing management. The synthetic survey sample weights 75 m² of 61857 and 25 m² of 61825. The weights define proportions on the example hill. They do not replace its modeled area. All 12 runs used one identical Zygore base with 5% rock and the Disturbed forest loam specialization, including 50 mm/h surface conductivity. Removing specialization from the effective YAML reproduced the immutable base. The new mapping version retains all 70 historical entries. Only the existing natural Bare screen can remap 31 to 998. Land cover and explicit choices remain independent of the rock fraction.

The soil database keeps the original component records, candidate ranking, donor evidence, mapping and lookup hashes. The per-OFE index links the base, evidence and actual input digests. Inspect excluded components before interpreting the selected mineral profile. No new minimum representative share applies.

A supplementary run combined the five management and slope segments of Cedar hill 793 with deliberately assigned resolved units 61857, 61825, 61858, 61857 and 61825, the R8 frost file and the synthetic distributed PRISM hourly pair. Forest retained the 6%, 2%, 6%, 6% and 2% rock fractions in order. The outlet received 8,826.4 m³ and zero sediment. Replacing the first unit with 61829 stopped preparation before publication. The earlier generation remained available. This test uses Cedar geometry with example channel inputs. It is not a Cedar hydrologic result.

## What can still fail

- The first channel pilot used the historical restrictive footer. GW8 correctly required the generated unrestricted channel bed. Only the channel bed uses that compatibility file. Hills receive soil YAML directly.
- Raising only the synthetic hill maximum made the donor flat on a day with a nonzero daily range, 3 January 2019. CLIGEN stopped. The completed distributed contrast translates both extrema together. Keep the flat-donor failure visible on real projects.
- One canceled build, a changed management authority, a stale sidecar pin and a damaged staged climate were rejected. A copied project retained access to its prior receipt. A repeated distributed PRISM hourly build produced identical staged, soil, pass and watershed-output hashes. The generation identifiers differ. A copied generation alone does not qualify the production fork API.

## ERA5-Land sampling

The [donor probe](donors.py) requested native-elevation 2 m air from the [Open-Meteo archive](https://open-meteo.com/en/docs/historical-weather-api) for 28 February through 1 March 2020 UTC, using the ERA5-Land product. The [receipt](donors.json) records the cells, parameters, hashes and cold retrieval cost. Two serial latitude batches returned 7,899 response bytes in 1.66 seconds. Replaying the fixed cells for nearest sampling used zero requests. Native elevation here means the provider's downscaling was disabled. The remote archive does not offer a content pin through this query. Keep the retrieved blocks with the project.

| Location | Mean absolute nearest vs bilinear difference, °C | Maximum, °C |
| --- | ---: | ---: |
| Tahoe airport coordinates | 0.027 | 0.115 |
| Midpoint of the four grid cells | 1.115 | 3.175 |
| Grid node | 0 | 0 |

At the midpoint the nearest rule resolves ties toward increasing coordinates. This is a sampling sensitivity check over 72 hours, separate from the synthetic model runs. It does not select a donor rule. Check terrain, coverage edges and longer histories before freezing the choice. Measure request counts, storage and NFS reads at project scale.

### Two years of retrieved air

The [longer check](full_air.py) ran the mapped-frame adapter and CLIGEN for each synthetic humidity source with real hourly temperature at the nearest ERA5-Land grid point to Tahoe airport. The [retrieval record and output hashes](full_air.json) identify the inputs. Three serial requests took 3.14 s, transferred 416,899 bytes and produced 452,629 bytes of cache files. The three blocks include 1 January 2021 UTC to complete the last local day of 2020 at UTC−8.

Each output covered 17,544 hours. The hourly minimum and maximum equaled both supplied extrema on all 731 days for all three sources. The daily and hourly products agreed on every shared column except the run ID and generation profile. A fresh workspace with just the saved blocks made zero requests and reproduced all three hourly climate files byte for byte. This additional comparison stops at CLIGEN. The outlet totals above use the original synthetic donors.

## Reproduce the checks

Use [Forest Python](../../../python.md) and the isolated WEPPpy worktree. Preserve existing projects and archives. Use the [R6 instructions](../r6/README.md#offline-replay) to generate the six reference products and the [R7 instructions](../r7/README.md#reproduce-the-checks) for the native catalog and four single-key survey responses. Use an empty scratch destination. Compare the [fixture inventory](fixtures.sha256) before use. A different binary digest requires an independently reviewed pin set.

```sh
r=docs/work-packages/20261229_rock_outcrop/r9
p=$PWD/.venv/bin/python
"$p" -B "$r/fixtures.py" target/release/wepp-forest-rs "$out/producer/debug/cligen" "$x/check/single" "$scratch/fixture"
(cd "$scratch/fixture" && sha256sum -c "$OLDPWD/$r/fixtures.sha256")
"$p" -B "$r/donors.py" "$w" "$scratch/blocks"
```

Use the R7 isolated runtime and a private Redis. Retain the scratch pytest temporary directory on the host. Bind the following paths read-only except for the results directory. Use actual files for the supplementary case, since the R8 preparation linked its inputs outside the mounted tree.

| Container path | Source |
| --- | --- |
| `/opt/r9`, `/opt/survey`, `/opt/receipt` | Fixture bin, survey and writable results directories respectively |
| `/opt/r6`, `/opt/catalog` | R6 products directory and R7 national projection directory with manifest |
| `/opt/examples`, `/opt/channel` | Forest examples and tests/fixtures/channel-runon |
| `/opt/r8-793` | [R8 hill 793](../r8/README.md) p793.man, p793.slp and frost.txt copied with links dereferenced |

In WEPPpy, run the manual test with the fixture mount present. Require both result files and a passing receipt. Without the mount the manual test skips. The Python profile still requires the pinned extension and interchange library.

```sh
wctl run-pytest --profile python -- tests/climates/test_forest_weather.py tests/nodb/test_forest_inputs.py -xqs
```

From Forest, set `work` to the retained pytest basetemp's `test_qualification0` directory. The audit selects the initial publication in each project so the deliberate damage test on a later generation cannot contaminate the comparison.

```sh
"$p" -B "$r/audit.py" "$work" "$scratch/fixture/results/results.json" > "$scratch/audit.json"
cmp "$scratch/audit.json" "$r/results.json"
```

For the optional two-year retrieval, set `w` to the WEPPpy checkout and use a Python environment with its dependencies. The first call contacts Open-Meteo unless `air/blocks` already contains the snapshot. Use a new output directory with a copy of those three blocks to repeat offline. Compare the block hashes and climate hashes. Timing, request counts and transfer bytes depend on cache state.

```sh
"$wpython" -B "$r/full_air.py" "$w" "$scratch/fixture/bin/cligen" "$work" "$scratch/air" > "$scratch/air.json"
```

The manual suite passed six tests in 211.39 s with the native library and frozen donor catalog mounted read-only. WEPPpy receipt `42a3bffbc649481f899cafd1c5f42fe6` covers the climate and project checks. The affected domain run passed 1,691 tests with 52 skipped in 347.15 s, receipt `cd7b640ff0bd498cb790ce391df7417c`. Both isolated source checks passed. The stub checks covered the two modified controllers.

On 30 December 2026, the WEPPpy broad run at `17ba3f4c3` passed 14,935 tests with 577 skipped and 1,154 deselected in 2,324.08 seconds. Receipt `b0344c3ecd394c908e85167d4838e58e` verifies unchanged source and runtime files. This revision only removed an unused import after the manual gate. Run `wctl run-pytest tests --maxfail=1` separately from other broad preflights in the same checkout. An overlapping bundle rebuild invalidated an earlier receipt.

## Before promotion

R9 qualifies a prepared-input job with a private receipt shared by Climate and Soils. Keep the installed release, standard reports and old projects on their current paths. R10 still owns the actual Builder and supported API workflow, full project creation, ordinary database and report integration, UI availability, source coverage, fork and rollback checks. Retain [RS4 review](../../20261229_rock_soil_builder/rs4/README.md) for unresolved materials and the [R8 full-rock sediment decision](../r8/README.md#why-the-fully-exposed-cases-differ). This test supplies no basis for adopting a mineral proxy on those areas.
