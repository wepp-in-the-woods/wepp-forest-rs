# Private Forest refresh after Cedar

30 December 2026 · [Campaign](../package.md) · [Reproduction and rollback](methods.md) · [Pins](inventory.json) · [Installed files](runtime.json) · [Verification results](results.json)

**Use the corrected pair for private integration.** The [R11 installation](../r11/README.md) predated the [Cedar erosion corrections](../r12/numerics.md). This refresh puts the executable used to finish Cedar into both roles in WEPPpy. It leaves the soil policy, climate generator, groundwater exchange, HBP 3.0 and calibration unchanged.

The private web, RQ Engine, worker and Browse services on `forest` use Forest-RS `5c7f9717` and the `r12-local` sidecars. WEPPpy's `feat/r10-disturbed-oss` records the pin change at `d84c01172`. The application still uses the R11 qualification entry point. Both the packaged and mounted inventories have SHA-256 `7652694a76aa704d0c4ecf118faf07859c4188362bf8b27269efd69dd76ff4fe`. The Builder revision is `c0eb1f9c1ac2c76d1eb40d040ec575fed13aee483294906b76576a3274cf0348`.

## Cedar regression

The original executable stopped at a deposition limit on hill 741 in 1983 and on hill 822 in 1995. We reran each hill from 1980 through 2003 in the new image using the archived inputs. E exposes the surveyed bedrock fraction. C also exposes half the rubble fraction. The [Cedar comparison](../r12/README.md) explains the soil and management controls.

| Hill | Case | HBP and interchange files matching R12 | Largest absolute daily hill residual (m³) |
| ---: | :---: | ---: | ---: |
| 741 | C | 10/10 | 1.155 × 10⁻¹⁰ |
| 741 | E | 10/10 | 1.148 × 10⁻¹⁰ |
| 822 | C | 10/10 | 8.694 × 10⁻¹¹ |
| 822 | E | 10/10 | 1.049 × 10⁻¹⁰ |

All five water balance checks passed on each 8,766-day history. These are direct hill replays. The separate [hill 24 deposition limit](../r12a/methods.md#water-experiment) still matters for sediment calibration with the mapped lower boundary.

## Application controls

The paired jobs use the R11 synthetic gridMET fixture for one Grand Lake hill and one channel over 2019–2020. Both retain MELODIST H4 humidity. The hourly case adds prepared hourly air temperature. The installed pair advertised both choices for gridMET, Daymet and PRISM. We reran the two queued gridMET cases only.

| Climate | Gauge days | Routed water (m³) | Outlet sediment (kg) | Largest absolute daily basin residual (m³) |
| --- | ---: | ---: | ---: | ---: |
| Daily, Parquet v2 | 731 | 29,313.197 | 0.007802 | 0.0000453 |
| Hourly air, Parquet v3 | 731 | 28,484.971 | 0 | 0.0000462 |

The [audit](check.py) matched the R11 climate, soil, HBP, gauge and daily basin residuals. A whole-directory hash initially differed. The executable hash enters the hill recharge manifest and propagates into the watershed identity, both channel replay files, both groundwater restart files and the summary. Recomputing the identities from R11 accounted for every changed field. All 18 other files in each model output directory matched byte for byte. The water and sediment state was unchanged.

## Access and recovery

The operator drained the private queue between the refresh, rollback to R11 and restoration. Each group passed the installed-file audit. In two isolated negative checks the application rejected an old hillslope or watershed sidecar paired with the new binaries. Builder accepted the active recipe and rejected the other revision. Worker admission also rejected stale projects. The ordinary Builder project still used its original configuration. Repeated creation returned the same project. Each restored queue job produced a new generation with the same model outputs as its first run. The earlier receipts remained intact.

[Access checks](access.py) used two private test accounts and application-issued tokens. Anonymous Builder requests returned 401. Nonowner submission failed. Browse returned 200 to the owner and 403 to the other account for receipts from both versions throughout the exercise. HTTPS served the expected controller bundle and redirected an anonymous browser request to login. Interactive sign-in remains unverified because the prior attempt encountered CAPTCHA.

The private operator still supplies prepared sources and submits jobs. No public queue route, ordinary executable registry, shared service or production default changed. The next decision is the matched erosion control and protection margins for Blackwood. No Blackwood scoring was part of this refresh.
