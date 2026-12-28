# Blackwood daily PRISM weather and Harder–Pomeroy

28 December 2026 UTC · [Study protocol](../plan.md) · [D7a replay](../methods.md) · [Work package](../../package.md)

## What changed

Blackwood's [archived weather](../../../20261222_s8_blackwood/package.md) starts with a Daymet watershed sequence and varies precipitation and temperature across hills using monthly PRISM adjustments. The current project directory also holds a later interpolated Daymet build. We use the frozen D7a weather for this comparison. Calling that deck raw Daymet would give a misleading picture of the precipitation correction.

The new series uses 45 complete years of daily [PRISM AN91d](https://prism.oregonstate.edu/documents/PRISM_datasets.pdf). We retrieved daily precipitation (mm), minimum and maximum air temperature and mean dew point (°C), minimum and maximum vapor pressure deficit (hPa) and total solar radiation (MJ m⁻² day⁻¹). Every hillslope and the watershed receive the archived common gridMET wind values by date. There is no 1980 padding. We retained the original daily labels and all 16,436 days through December 2025.

The 601 hill centroids and the watershed [centroid](raw-locations.csv) fall in 56 native US 800 m cells. We fetched those and 26 neighboring cells from PRISM with server interpolation off. The producer applies [bilinear weights](halo-weights.csv) to four surrounding cell centers for each target. This choice implements spatial interpolation. WEPPpy's PRISM MultipleInterpolated option selects a nearest native cell. We kept its nearest-cell precipitation calculation as a check. These are research inputs prepared outside WEPPpy. No shared data cache or active project was modified.

We retained the Tahoe ca048758 station and watershed MX.5 parameters, station geometry, Fourier interpolation and zero burn. Only the station file line endings changed to LF. One prepared daily Parquet per location supplies all mapped weather to CLIGEN-RS 6.0.1. We multiply precipitation by 1.20 once before storm generation. The previous deck applied the multiplier to generated text depths. The new generator retains nonzero trace inputs, uses continuous mapped daily variables and draws storm properties afresh. A change in storm size, wet-day sequence or duration can change runoff even if annual precipitation matches.

## Is the difference large enough to recalibrate precipitation?

| 1981–2025 | Archived deck | Daily PRISM | Nearest PRISM |
| --- | ---: | ---: | ---: |
| Unscaled precipitation (mm/year) | 1,529.77 | 1,515.16 | 1,515.69 |
| Input at ×1.20 (mm/year) | 1,835.73 | 1,818.19 | 1,818.83 |
| Positive days/year | 80.22 | 129.49 | 126.91 |
| Days ≥1 mm/year | 79.87 | 108.60 | 108.66 |
| Days ≥10 mm/year | 48.25 | 42.45 | 42.47 |
| Days ≥25 mm/year | 19.66 | 18.47 | 18.47 |
| Mean mm per positive day | 19.07 | 11.70 | 11.94 |

Counts weight each hill by modeled area. Daily thresholds refer to unscaled amounts. Mean wet-day depth divides the total by the weighted wet-day count. The archived depths are reconstructed by dividing the final files by 1.20. The [monthly comparison](precip.csv) and [annual totals](annual.csv) show the extent of compensation. PRISM supplies 0.96% less water. A factor of 1.212 would match the historical mean input, which by itself provides no evidence for a hydrologic optimum. Trace amounts below 0.1 mm account for just 0.074 mm/year. PRISM has more moderate wet days and fewer heavy days even before spatial interpolation.

**Check timing before scaling.** Basin daily precipitation correlation is 0.518 on matching dates and 0.985 with the next PRISM date. See [seven pairwise calendar offsets](lags.csv). January 1, 1997 in the original file has 176.59 mm before scaling. PRISM has 47.73 mm that day and 176.63 mm on January 2. The largest event moves from October 24 to 25, 2021. PRISM defines each day as the 24 hours ending at 12 UTC on the labeled date. The one-day association does not establish the correct local timestamp for every storm. Compare independent subdaily timing before changing that convention. Forest can also deliver part of a generated storm after midnight. The report separates file dates from receiving dates.

## What changed at the outlet?

We held the D6 parameters fixed at anisotropy 25 and Kcb 0.95. Daily NSE fell from 0.715 to 0.689. Monthly NSE improved from 0.813 to 0.869. The winter excess decreased while the April–July shortfall grew. A single correction to annual flow would combine those opposing seasonal errors.

| 1981–2025 average | Archived | PRISM | Gauge |
| --- | ---: | ---: | ---: |
| Annual outlet depth (mm) | 1,225.1 | 1,107.9 | 1,190.5 |
| November–March (mm) | 462.7 | 367.1 | 288.7 |
| April–July (mm) | 720.0 | 708.7 | 868.4 |
| August–October (mm) | 42.4 | 32.1 | 33.4 |
| Precipitation with multiplier (mm/year) | 1,835.7 | 1,818.2 | — |
| Snowfall (mm SWE/year) | 1,213.3 | 1,245.8 | — |
| ET (mm/year) | 606.4 | 705.2 | — |
| Plant and canopy ET (mm/year) | 582.3 | 675.7 | — |
| Soil and residue evaporation (mm/year) | 24.1 | 29.6 | — |
| Daily mean dew point (°C) | 1.21 | −2.90 | — |
| Mean daily deficit used in ET (kPa) | 0.436 | 0.653 | — |

The 117.2 mm/year outlet reduction is close to the 17.5 mm input decrease plus the 98.8 mm ET increase. The remaining difference includes storage and channel terms. ET responds directly to the scalar dew point through vapor pressure, longwave radiation and the adjusted crop coefficient. Soil moisture, interception, air temperature and sunlight also change. The [area-weighted reconstruction](components.csv) uses each OFE’s WAT Ep, Es and Er and checks their sum against the daily ledger. Ep includes intercepted water, so it cannot establish the change in root uptake alone. For each hillslope calculate the daily mean saturation pressure at Tmin and Tmax minus the pressure at mean dew point using [EVAPPM](../../../../../src/continuous/uptake.rs). Average those differences over area and time. This diagnostic describes one input to ET. It does not estimate potential ET or isolate H4.

[Comparing model offsets](timing.csv) against the same 16,434 interior gauge dates gives daily NSE 0.689 on matching dates and 0.753 using the following PRISM model day. The archived deck drops from 0.715 to 0.443 under the same test. The shifted result is a diagnostic only. First establish storm dates against subdaily records. Then isolate scalar dew point from storm generation and snow phase at fixed precipitation. A new multiplier can change runoff volume, but it cannot distinguish atmospheric demand from a precipitation bias.

## Humidity contract

Both sets are standalone CLIGEN-RS climate Parquet v2. Keep PRISM mean dew point for the scalar daily input, even when below Tmin. It falls below Tmin on 7,207,119 of 9,894,472 target-days including the channel climate. Harder–Pomeroy uses the hourly pressure reconstructed in Forest. Temperature is smoothed and the phase offset remains zero.

* **Direct VPD diagnostic.** Order [reversed deficits](reordered.csv) in a working copy, convert hPa to Pa and supply both extrema with linear_vpd_v1. At hill 1 on October 15, 1985, hour 12, the smoothed air temperature was 8.99362 °C with daily extrema −4.57168 and 13.86954 °C. Interpolating between 170.948 and 1,508.316 Pa gives a deficit greater than saturation pressure by 5.512 Pa. Forest rejected the history before publication. This can happen because saturation vapor pressure is convex in air temperature. The files remain useful for investigating that failure. They are unsuitable for the basin run.
* **Basin H4.** Let E(T) = 611 exp[17.3 T/(237.3 + T)] Pa. Compute cold RH as 100[1 − VPDmin/E(Tmin)] and warm RH as 100[1 − VPDmax/E(Tmax)]. Supply those as RHmax and RHmin. With reversed original deficits, nonpositive RH, or reversed RH endpoints, use min(100, 100 E(Tdmean)/E(T)) at both endpoints. Log every substitution. Forest interpolates RH between endpoints by the bounded hourly air temperature fraction. A flat range uses its midpoint. Hourly vapor pressure is RH times E(Tair) divided by 100. See the [six-site evaluation](../../../20261225_climate_v2/humidity/README.md) and [phase implementation](../../../../../src/continuous/phase.rs).
* **Exposure.** The [substitution ledger](h4-td.csv) records 6,376 location-days including two watershed days. It lists the ordered deficits and an indicator for reversed source values. [Daily affected area](affected.csv) excludes the watershed entry to avoid counting it twice. Substitutions cover 0.0704% of hillslope area-days but 0.4884% of precipitation. February 28, 2006 alone accounts for 59.63 unscaled basin mm on affected hills. The fallback matters for specific storms.

CLIGEN's random-deviate test emits parameter 5 diagnostics for 1989, 1990 and 2014–2025. The generator exits successfully. Parameter 5 is the generated precipitation amount. We compare every mapped daily amount to its source and every Forest read to the generator output. This verifies preservation of the supplied amounts. It does not validate within-day storm realism. Forest caps 614 duration records per set at 23.999 h. [Verification and ZIP digests](verified.json) · [H4 manifest](h4-manifest.csv) · [VPD manifest](manifest.csv) · [Raw batches](source.csv) · [Prepared weather](prepared.csv).

## Local handoff and reproduction

The portable files live in `/workdir/blackwood.d7a.1000/prism`. Use `h4/p1.cli.parquet` through `h4/p601.cli.parquet` and `h4/pw0.cli.parquet` for the watershed. The two ZIPs contain separate sets with identical names. Keep them in separate directories. The source archive, generator decks and logs live under `/workdir/scratch/forest-d7a.BW6097/weather`.

Run the [main preparation](../methods.md) first. From the Forest repository root, use a clean generator build from the local CLIGEN-RS repository. Set W to new scratch. For offline operation copy the retained raw and halo folders into W/weather and skip both network commands. A new provider export changes the generation stamp. Check the data hashes independently of the full CSV hashes before claiming a reproduction.

```sh
A=$D/prism
T=$W/weather
mkdir -p "$W/producer" "$T"
git -C /workdir/cligen-rs archive d2c8750 Cargo.toml Cargo.lock crates docs/specifications rust-toolchain.toml | tar xf - -C "$W/producer"
(cd "$W/producer" && cargo build --locked --release --bin cligen)
C=$W/producer/target/release/cligen
"$P" -B "$A/acquire.py" "$T"
"$P" -B "$A/halo.py" "$T"
"$P" -B "$A/prepare.py" "$T" archive
"$P" -B "$A/prepare.py" "$T" inputs
"$P" -B "$A/generate.py" "$T" "$C" "$W/d6"
"$P" -B "$A/h4.py" "$T" prepare
"$P" -B "$A/h4.py" "$T" "$C" "$W/d6"
"$P" -B "$A/verify.py" "$T" "$C" "$W/portable"
"$P" -B "$A/diagnose.py" "$T"
"$P" -B "$A/basin.py" "$W" stage
```

Use a fresh destination to avoid stale results. Reuse the raw files and lockfile for exact reproduction. The downloaded records and large model histories remain local.
