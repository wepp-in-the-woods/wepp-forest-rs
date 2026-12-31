# R6 · Climate selection and delivery

[Joint checkpoint](README.md) · [Climate work plan](../package.md#climate-delivery) · [Reference products](weather.json) · [Capability matrix](cases.json)

## Project selection

In the new `disturbed-oss` preset, use one project-owned `[climate].observed_reconstruction` setting. Record an explicit value at creation. The UI defaults to Daily. Retain the existing generator identity and observed Parquet setting. Resolve product versions through the inventory. Reject incompatible combinations before reserving a project. Existing projects without this setting keep their existing route, including text. No implicit conversion on resume, edit or fork.

| Selection | Generator profile | Effective climate for hills and channels |
| --- | --- | --- |
| Daily · `daily` | `observed_parquet_v1`, one prepared daily file | Standalone climate Parquet v2. Use smoothed air. |
| Hourly temperature with ERA5-Land · `hourly` | `observed_hourly_parquet_v1`, same daily file and one hourly file | Standalone v3. Require `hourly_air_c` from `bounded_smooth_v1`. Omit `inputs.hourly_temperature`. |

These are the campaign's v1 and v2 **choices** respectively. Raw Parquet schema 1, report files and text projections cannot satisfy either selection. Both require daily RH extrema and the same scalar dew point within each source pair. Forest uses the hourly air and humidity to partition precipitation. CLIGEN retains storm timing. The meteorological input to daily melt and ET stays fixed within each pair. Coupled results can change.

## C1 · Trust and identity

Follow the [WEPPpy selection contract](https://github.com/rogerlew/wepppy/blob/8ef9d509036927523a30d0d23fdbe23dd554459d/docs/schemas/cligen-executable-selection-contract.md). The [example generator sidecar](pins/generator-sidecar.json) adds a versioned digest binding to [capabilities](pins/cligen.json). Require a trusted release inventory binding each allowed role, canonical path, binary SHA-256, sidecar SHA-256, capability digest, revision and approved release. Validate the schema, release status and actual file identities against that inventory. Refuse fixture or candidate status outside qualification. Never accept a digest supplied solely by the adjacent file. Match both roles individually even where binary bytes match.

Intersect profile, input binding, clock, output schema and method with **both** [hill](pins/hill.json) and [watershed](pins/watershed.json) readers. Check HBP 3.0 by its explicit interval recharge profile. Require the direct v2 soil reader, API 2 builder, survey release, land-use mapping, source coverage and deployed weather preparation. A missing declaration makes the choice unavailable. Preserve the existing singular v1 soil declaration for old clients and require an explicit schema list for v2. Reject unknown settings and duplicate keys. Builder shows the failed prerequisite.

Freeze the effective selection, manifest digest, source cells and spans, masks, daily transformations, station, seed, run specification, input hashes and executable identities at submission. Recheck at worker start and before atomic publication. Keep the prior generation on stale or canceled jobs. Publish the effective staged hill and channel hashes alongside the raw climates and transformation receipts. Show the choice in NoDb, project exports and reports. A changed input identity requires a new generation, invalidating dependent passes, runs and reports. No automatic downgrade or in-place selection change.

## Prepared humidity and clock

Use declared units, a complete Gregorian series and a mapped daily Parquet. Preserve observed masks even on leap days. Let E(T) = 611 exp(17.3 T / (237.3 + T)) Pa for Celsius T. Require finite temperatures with Tmin ≤ Tmax and a valid daily pair 0 < RHmin ≤ RHmax ≤ 100 on every date, including padded dates.

- **gridMET** supplies both RH extrema in percent and binds `melodist_h4_v1`. Preserve the existing scalar dew point if supplied. Otherwise use the CLIGEN RH midpoint scalar consistently.
- **Daymet** binds positive `vp_pa` alone via `daily_vp_v1`. Derive RHmin and RHmax as 100 VP / E(Tmax) and 100 VP / E(Tmin), each capped at 100%. CLIGEN derives the scalar from VP. Log saturation capping.
- **Historic PRISM** converts VPD endpoints to Pa in WEPPpy. For ordered nonnegative deficits compute RHmin = 100 (1 − VPDmax / E(Tmax)) and RHmax = 100 (1 − VPDmin / E(Tmin)). Bind both as `melodist_h4_v1` with the measured scalar mean dew point. Carry the [D7a exception](../../20261227_subsurface_hydrology/d7a/prism/h4.py) into qualification for reversed nonnegative endpoints or a physically impossible computed pair. Recompute **both** using VP = E(Tdew) and the Daymet equations. Record date, original values, units, reason, replacement and frequency. Reject missing, negative or nonfinite source fields, reversed temperatures and invalid replacements. No dew-point-only source policy.

WEPPpy owns all ERA5-Land acquisition. Bind 2 m air in declared K or °C to UTC interval starts and a fixed standard offset. Require precisely 24 contiguous slots per local day, including padded endpoints. Reject duplicates, gaps, nonfinite values and time shifts. Record spatial sampling, source revision and retrieval identity. Qualify nearest and interpolated donors on terrain and edge cases before deployment. Keep humidity and precipitation on the daily supplier. Archive the actual artifacts so Forest runs offline.

## Independent witnesses

[Preparation and checks](weather.py) use CLIGEN's synthetic station handoff, 2019–2020, UTC−08, Fourier interpolation and RNG burn 17. Only humidity bindings and values are synthesized differently by source. The gridMET analogue preserves 731 supplied pairs. Daymet has 366 uncapped and 365 capped pairs. PRISM exercises 729 ordinary, one reversed and one impossible pair. The day after February 28, 2020 retains its weather and false observation mask. No real supplier series or ERA5 download was evaluated.

With air 1 °C, Tmin −1 °C, Tmax 3 °C and scalar dew point fixed at −3 °C, H4 interpolates halfway between the receiving day's endpoints. For a 1 mm wet hour, the 40–80% pair gives 394.204142 Pa and 0.989064 mm snow. After midnight the 80–100% pair gives 591.306213 Pa and 0.541549 mm snow. The scalar stays outside this calculation. The independent bisection and production hourly phase agree within 10⁻⁸ mm at zero offset. The separate winter tests verify which day supplies humidity.
