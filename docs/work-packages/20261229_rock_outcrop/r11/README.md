# R11 · Private Forest deployment and recovery

30 December 2026 · [Campaign](../package.md) · [Replay](methods.md) · [Runtime pins](inventory.json) · [Controls](controls.json)

**Use the restored Forest instance for project qualification.** This is a private deployment for the operator on the development host `forest`. It runs the full RQ Engine, WEPPcloud web, Browse and a dedicated WEPPpy worker with private PostgreSQL, Redis and project storage. The host's existing development services, Forest1 rehearsal host, public production services and ordinary executable registry remain unchanged.

## What changed

The paired job loads the continental soil policy at startup and carries the original survey rows into the evidence for each OFE. Its project recipe binds the frozen catalog, effective native extension, generator, Forest roles, reader and management map. It produces the same effective YAML as the RS5 study without the RS5 Python substitutions. Prepared inputs remain necessary. There is no public enqueue route. The operator submits the project to the existing default RQ queue in the private network. The application verifies ownership at submission and worker entry and checks the admitted project again before publication.

The release-profile CLIGEN build replaced the R10 debug fixture. The unchanged Forest binary is the verified R8 candidate. Both are development candidates. Daily produces climate Parquet v2 and hourly air produces v3. Each retains daily humidity information. ERA5-Land supplies air temperature timing only. The restored recipe revision is `65537ff4f59db10e3ec9096dad9e728ce8cdf32af8341bf02ac3780fcc52da5c`.

| Component | Identity |
| --- | --- |
| WEPPpy | [R11 implementation](https://github.com/rogerlew/wepppy/commit/5c60cd34e528bb6eeb3400fe67fd49f4c22a942f) on `feat/r10-disturbed-oss` |
| wepppyo3 | [7f48029](https://github.com/wepp-in-the-woods/wepppyo3/commit/7f48029ced19c36cf7dbfeb8bf30488945fc607d) with the [RS5 binary](../../20261229_rock_soil_builder/rs5/methods.md#boundaries-and-identities) |
| Soil data | October 2026 SSURGO, 331,762 map units, API 2 at `4691f888`, policy `rock-mineral-v2` |
| Forest-RS | `0d130a8b`, hill and watershed roles, HBP 3.0 interval recharge |
| CLIGEN-RS | `b63800b`, locked release build, 2015 stations |
| Previous set | WEPPpy `9e9c341e1`, [R10 image and inventory](../r10/handoff.md), earlier soil policy and generator |

## What ran

These are engineering comparisons over the 731 days of 2019–2020 on one Grand Lake example hill with one channel. The prepared weather is synthetic. The three additional air checks use retained ERA5-Land blocks with the corresponding daily provider inputs. No new field validation or watershed calibration is implied.

| Provider | Daily routed m³ | Hourly routed m³ | Retrieved air routed m³ |
| --- | ---: | ---: | ---: |
| gridMET | 29,313.20 | 28,484.97 | 30,175.56 |
| Daymet | 25,902.46 | 25,565.07 | 26,764.04 |
| PRISM | 29,109.52 | 28,498.32 | 30,128.10 |

The [independent audit](check.py) matched each effective climate, soil, hill pass, output set and gauge file to R10. It recomputed the outlet totals and checked the daily calendar and basin residuals. Both queued gridMET projects reproduced the corresponding prepared controls. The separate [R9 audit](../r9/audit.py) also reproduced all 12 combinations of provider, reconstruction and single versus distributed weather. The five-OFE comparison reproduced the R9 values. A passing deployment check establishes that the inputs and calculations survived the handoff.

## Deployment and withdrawal

The operator authorized Forest and owns the private rollback decision. The isolated slot ran on 30 December, Pacific time. No shared worker drained or restarted.

| Check | Evidence |
| --- | --- |
| Identity | Web, RQ Engine, worker and Browse reported identical hashes within each group. Compare the [initial](first-engine.json), [withdrawn](prev-engine.json) and [restored](restored-engine.json) receipts. Both packaged and effective extension paths, the mapping, role sidecars, catalog manifest and application files were checked. |
| Authenticated creation | Two private PostgreSQL accounts and application-issued user JWTs exercised the full Builder API. Unsigned discovery returned 401. The owner created an ordinary project and both reconstructions. Duplicate submissions returned the existing IDs. The second account could neither submit the owner's paired work nor read its receipts. |
| Worker | A real RQ worker built climate, staged continental soils, ran the hill and channel and published the report. Both gridMET generations had 731 outlet days. Browse returned 200 to the owner and 403 to the second account. |
| Withdrawal | With no pending, running or failed private jobs, the four roles returned to the R10 application and image. Ordinary validation returned 200 and both R11 payloads returned 400. Owner access to the previous receipts survived and unauthorized reads still returned 403. |
| Restoration | The candidate reopened the same projects, checked the earlier reports and issued fresh job IDs. Each new generation matched all preceding report fields except generation identity. Both preceding receipt directories survived. |
| Web | The HTTPS health and home pages and the generated Builder bundle returned 200. The anonymous Builder redirected to login. The local password form requires CAPTCHA. The separate browser sign-in could not be completed. The signed tests used the application API and Browse. |

A clean source snapshot omits the generated controller bundle. We installed the bundle built by the verified WEPPpy checkout and checked the served digest. Keep that step in recovery. The private engine and worker each used about 2.4 GiB resident memory after loading the national catalog. Allow roughly two minutes for cold readiness on this host. The dedicated worker loads it once before forking. These observations describe the smoke test only.

A separate [queued 61829 project](continental.json) used the former R10 hold under the same synthetic gridMET forcing. It completed both years, retained forest code 42 and recorded 70% effective exposure from 55% bedrock and half of 30% rubble. Its source tables matched the submitted survey exactly. This verifies the policy change without inferring a new field observation.

## Interpretation and next gate

R11 tests transport of prepared inputs through the application. Keep the physical questions separate.

- The [fully exposed R8 comparisons](../r8/README.md#why-the-fully-exposed-cases-differ) conserve water and mass. Removing the fictitious 1.52 m profile also changes texture-dependent transport and canopy evaporation. Interior case 793 exported 8.2% less sediment. Retain it as a separate sensitivity. Do not declare R2 C equivalent or infer an exposed fraction from that result. Neither regional project contained a fully exposed OFE.
- The [RS5 study](../../20261229_rock_soil_builder/rs5/README.md) found that additional runoff can offset surface protection. Keep original canopy, report raster and plane exposure, and review Blackwood 549. Keep the half-rubble assumption provisional. The two rejected Armored Bare diagnostics cannot isolate the fresh sediment response.
- R12 should begin with the existing Cedar cohort and archived forcing. Compare measured inputs, daily water and sediment balances, passes and routed totals before interpreting changed soil decisions. Keep the [Blackwood protocol](../../20261226_hourly_snowpack/qualification.md#shared-melt-physics-and-blackwood-protection) for R13. Agree on meaningful physical margins before scoring Blackwood. No deployment control supplies those scientific margins. The operating review still precedes wider availability.
