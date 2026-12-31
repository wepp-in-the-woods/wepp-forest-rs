# D7a methods and replay

28 December 2026 UTC · [Protocol](plan.md) · [PRISM](prism/README.md) · [Parent package](../package.md)

## Run design

D and P identify distributed D6 at `ae3db413` and the previous distributed implementation at `dc39d2d6` with the shared refreezing repair from `ae3db413`. S is explicit standard hydrology on the D6 revision. The numeric suffix gives the anisotropic conductivity ratio. L denotes Kcb 0.80. Other runs use 0.95. Q25 is D25 with daily PRISM and H4. N5 is the archived distributed combined phase and pack run at `69ba651b`. F denotes the archived S12 wepp_260430 at ratio 25. N5 and F retain their respective historical decks.

The [case builder](cases.py) verifies the N5 input directory hash, maps profiles to 28 source soils and checks layer texture before restoring original conductivity and anisotropy across the prepared 200 mm boundary. Keep the boundary. Replace each rounded terminal depth with the last unmasked SSURGO horizon bottom recorded in the original soil header. Leave the basal restriction in place. The 25 treatment revises only originally anisotropic horizons. The low Kcb case changes all 40 records of pmetpara.txt on the hills and channel planes. Hills receive the D6 frost file and active soil flag. The snow settings on both hills and channels come from N5 combined, including zero phase offset, albedo 0.50, fresh density 100 kg/m³ and unit compaction rate. Preserve archived watershed widths, plane geometry, management, groundwater recession 0.04/day and precipitation ×1.20. Use the distributed production surface target of 2 m with the existing OFE domains. The [integration decision](../integration/README.md) describes the drainage update.

All treatments attempt 601 hills from initial conditions. Only complete sets of 601 passes proceed to routing. Channel routing reads those same files and follows 315 reaches to element 916. Use no substitutions between treatments. The 1980–2025 scores include initialization and all gauge flags. Run each selection on the full period. PRISM uses its complete 1981–2025 sequence, sharing 16,436 calendar days with the original histories. The baseline carries the previous year into that window. Inspect 1982–2025 to reduce sensitivity to opening conditions. All comparisons use the same gauge on matching dates.

## Reproduction

The one-off studies require local archives and both revisions. From the repository root, use an empty destination and the [project Python environment](../../../python.md). The corrected replay is in `/workdir/scratch/forest-d7a.ice44`. The pre-repair directory `/workdir/scratch/forest-d7a.BW6097` retains the original failure, CLIGEN-RS build and identical weather files. The N5 baseline and native archive are under `/workdir/blackwood.snowpack.1000/n5/blackwood` and `/workdir/blackwood-three-TOsLHmyQ/260430`. See the [N5 methods](../../20261226_hourly_snowpack/n5/methods.md) and [S13 spatial study](../../20261223_blackwood_snow/spatial/README.md) for observation dependencies. Soil and terrain come from `/wc1/runs/gr/graceful-ratification`. The 31-hill D6 controls used by cases.py and the S13 SNODAS cache used by snow.py are additional local dependencies. Relocate those paths explicitly for a different machine.

```sh
uv sync --locked --group analysis
P=$PWD/.venv/bin/python
D=docs/work-packages/20261227_subsurface_hydrology/d7a
W=$(mktemp -d /workdir/scratch/d7a.XXXXXXXX)
"$P" -B "$D/build.py" "$W"
"$P" -B "$D/cases.py" "$W"
```

Follow the [PRISM recipe](prism/README.md#local-handoff-and-reproduction) to stage Q25. To check the original VPD failure and uninstrumented H4 result, copy Q25's p1 run file and its named inputs to two clean directories under W named smoke/runs and h4smoke/runs. Replace only the former's p1.cli.parquet with the direct VPD version. Use the unmodified executable on each, writing to the sibling out folder. Expect a rejected VPD run and a complete H4 history.

```sh
for name in smoke h4smoke; do
    R=$W/$name
    mkdir -p "$R/runs"
    for input in p1.run.toml p1.sol p1.slp p1.man pmetpara.txt gwcoeff.txt frost.txt p1.cli.parquet; do
        cp "$W/Q25/blackwood/D-both/runs/$input" "$R/runs/"
    done
    if test "$name" = smoke; then
        cp "$W/weather/climate/p1.cli.parquet" "$R/runs/"
        ! "$W/d6" hillslopes "$R/out" "$R/runs/p1.run.toml" --threads 1
    else
        "$W/d6" hillslopes "$R/out" "$R/runs/p1.run.toml" --threads 1
    fi
done
"$W/patched-previous" hillslopes "$W/prev44" "$W/P25/blackwood/D-both/runs/p44.run.toml" --threads 1
"$W/d6" hillslopes "$W/d644" "$W/D25/blackwood/D-both/runs/p44.run.toml" --threads 1
"$P" -B "$D/audit.py" "$W" inputs
for case in base previous standard D25 P25 S25 D25L P25L D10L P10L Q25; do
    "$P" -B "$D/run.py" "$W" "$case" 23 >"$W/$case.log" 2>&1 || exit 1
done
"$P" -B "$D/extract.py" "$W"
"$P" -B "$D/prism/basin.py" "$W" account
"$P" -B "$D/layers.py" "$W" run
"$P" -B "$D/layers.py" "$W" check
"$P" -B "$D/prism/attribution.py" "$W"
"$P" -B "$D/scores.py" "$W"
uv run --isolated --locked --group geo --group analysis python -B "$D/snow.py" "$W"
"$P" -B "$D/screens.py"
"$P" -B "$D/audit.py" "$W" outputs
"$P" -B "$D/prism/response.py" "$W"
"$P" -B "$D/report.py" "$W"
uv run --no-project --with playwright python -B "$D/browser.py" "$W" "$D/blackwood.html"
```

Scratch labels base, previous and standard map to D10, P10 and S10. The published run used overlapping queues with 23 single-thread hillslope workers per treatment, longest historical runs first. The serial case order above reduces peak resource demands. Each route uses ten threads and a 4 GiB pass budget. Use a fresh destination for whole repeats. Cost entries include observer work and shared-host contention. Binary hashes depend on toolchain and build location. All 11 treatments restarted in fresh directories after the frost correction. [Input fingerprints](inputs.json) match the original run directories. The CLIGEN-RS files were reused without regeneration. Costs exclude discarded pre-repair work.

## Refreezing failure and correction

Before correction P25 completed 600 of 601 hills. The original distributed executable at dc39d2d6, the snow observer and the separate [winter observer](rejected.py) each stopped on hill 44 on January 12, 1994. The reported 32.64042520892657 m³ residual exceeded 2.698049344048447 × 10⁻¹⁰ m³. The failed history has no outlet score.

The [winter ledger](winter44.csv) samples stocks before frost ingress and after frost finish in driver.rs. In OFE 11 the soil lost 14.755699 m³ and thaw storage lost 17.884726 m³. Precipitation, natural release and the change in pack plus pending water were zero. The loss matches the daily residual within 10⁻¹⁰ m³.

In the sixth hour, refreezing closed the surface cell. Its 9.074650 mm of open depth still contained 5.542245 mm of liquid. The next cell was entirely frozen. Adding liquid concentration over its full thickness credited no liquid volume because the water inventory uses open thickness. Multiplying displaced depth by 5,889.386719 m² accounts for the loss. This shared Rust routine is independent of the choice of lateral drainage. The original D6 run completed with a different antecedent state.

The correction reuses the downward thaw-water transfer. It fills available pore volume in successive open cells, retaining any excess in the existing bottom store. This follows a numerical redistribution convention. It cannot establish physical flow through an ice barrier. No additional heat is spent on this liquid and the ice increment stays fixed. The paired sixth-hour traces show the receiver had zero open thickness. Credited downstream water rose from zero to 5.542245 mm. The bottom store received none of this transfer on hill 44. Across the eleven OFEs the [corrected winter residual](corrected44.csv) was −3.57 × 10⁻¹⁵ m³. The instrumented previous run and clean repaired executable wrote identical H44 pass bytes. A separate rebuild of the repaired previous solver matched all eleven hill 44 output files. The remaining 600 P25 pass files matched the original run byte for byte. The regression in [frost.rs](../../../../src/continuous/frost.rs) uses the measured donor and three synthetic receiving states. It failed in both modules before repair and passed in both afterward. The full workspace passed 736 tests with five ignored. The corrected previous solver finished all 16,802 days with a maximum absolute daily hill residual of 1.01 × 10⁻¹⁰ m³.

For provenance compare [native FRZNG](https://github.com/wepp-in-the-woods/wepp-forest/blob/86924d1f7728f2d5676e8e0584d0e38326ce1508/src/frzng.for#L614-L634) at the campaign reference. It also divides displaced water by the next cell’s nominal thickness. The openWEPP ce22bcd coupling/frost.rs freeze_fine_front_step instead routes excess downward. These are source comparisons. We have no native end-to-end reproduction of the Rust failure. The historical native reference remains unchanged.

To reproduce the two winter traces after the corrected build and staging, run

```sh
cargo test --locked --lib blackwood_44_refreeze
cargo test --workspace --locked
"$P" -B "$D/rejected.py" "$W" original
"$P" -B "$D/rejected.py" "$W" patched
```

Each observer compiles a separate archive of dc39d2d6 and runs the same full p44 deck. The second imports only the corrected previous frost module from build.py. Both check the sixth-hour recipient and the change in all downstream liquid and bottom storage.

For the [before and after comparison](impact.csv), run the following with the archived pre-repair runs still present. The [comparison script](impact.py) checks completed histories and the 600 passes that existed before P25 stopped. The original profiles, forcing, observations and parameter choices were identical.

```sh
"$P" -B "$D/impact.py" /workdir/scratch/forest-d7a.BW6097 "$W"
```

## Independent checks and interpretation

[build.py](build.py) builds separate scratch observers for hill snow and ten outlet dates. The [layer observer](layers.py) samples the actual D6 hourly sweep on hills 101, 561 and 581 from December 26, 1996 through January 5, 1997 after simulating all preceding days. Check each cell's opening water plus local, upslope and vertical supply against its close plus both withdrawals. Horizontal transfer depth is converted to volume using the donor area. Verify summed receiver volumes, the last OFE's lateral output against PASS, and all bottom drainage against WAT. Check all eleven published files per hill against each corresponding unmodified sweep. Check all outputs from clean binaries against the snow observer on Q25 hill 1 and both P25 and D25 hill 44. No instrumentation enters the production source.

Use [N5 hills.py](../../20261226_hourly_snowpack/n5/hills.py) and [account.py](../../20261226_hourly_snowpack/n5/account.py) to reconstruct the daily receiving ledger. Q25 moves the start date and flight indices by the omitted leap year. Track precipitation after scheduling, omitted traces, snowpack release, SWE change and pending arrivals separately. WAT soil stock includes ice. Subtract ET, deep drainage and terminal surface and lateral export from liquid input net of interception and soil storage. The remaining daily amount includes mobile, retained, thaw and transfer stocks absent from WAT. Groundwater closes at baseflow multiplied by (1/0.04 − 1). Compare terminal WAT against PASS. Compare PASS delivery plus net channel-plane exchange against reach storage change and outlet volume. Initial SWE and groundwater are zero. Opening soil, channel-plane and reach stocks are unavailable, so difference those from day two. Check the five internal distributed conservation audits separately. The ledger retains the routing solver's own residual and unmet withdrawals. The snow observer cannot reconstruct an energy budget.

[Scores](scores.py) use the archived [daily gauge](../../20261222_s8_blackwood/daily.csv) with no area correction. Convert volumes to mean m³/s by dividing by 86,400. Depth comparisons use 26.5791 km² of modeled hillslopes. Retain 2,021 estimated days, report a second comparison without them and a third excluding the eight native flags too. Original KGE uses Pearson correlation, standard deviation ratio and mean ratio. NSE uses the ratio of squared error to observed variance about the observed mean. Weight daily means equally and monthly means equally within their respective metrics. Calendar-year resampling keeps the selected settings fixed. [audit.py](audit.py) recomputes the period scores from the rounded daily CSV using standard-library statistics. All 528 NSE, KGE and objective checks agree within 6.1 × 10⁻¹¹. Monthly aggregation includes only eligible models in each window. The check caught and corrected an initial omission of 1980 months when PRISM was absent. The complete windows have 552, 540 and 528 months, respectively. Masked windows skip months without retained gauge observations.

Use the N5 [50-event pools](../../20261226_hourly_snowpack/n5/centers.csv), both 20- and 50-event summaries, five 48-hour records and [half-hour observations](../../20261226_hourly_snowpack/n5/blocks.csv). Average each pair of successive ten-minute endpoint rates, then three intervals per half hour. Verify the mean against the elapsed daily outlet volume. [Snow](snow.py) replays the S13 common-pixel grid sampler on ASO and SNODAS, checks coverage and reproduces the N5 reference. Freeze the original S13 station proxies and complete observed years. Use first maximum dates and first zero after the last positive SWE. Missing melt dates are excluded jointly. [Screens](screens.py) compare changes in absolute errors and separately flag changes to unobserved modeled terms. They are diagnostic thresholds for this study.

## Storm intensity and flood sensitivity

Run `"$P" -B "$D/prism/response.py"` without a scratch path to regenerate the [outlet comparison](prism/response.csv) and [score curves](prism/leverage.csv) from the committed [daily flow](daily.csv) and [flood records](floods.csv). Supplying the completed D7a directory as shown above also rebuilds the [generated rates](prism/intensity.csv). Neither operation runs Forest.

For every positive precipitation record, divide the scaled depth in mm by the duration in hours, then multiply that mean rate by the climate file’s peak ratio to get the generated peak. Average each quantity over wet hillslope-days using [hillslope areas](passes.csv) as weights. Count days exceeding 25 mm/h as a descriptive comparison of the upper tail. Rates precede phase partitioning, duration limits and routing. D25 used CLIGEN 5.32300 and scaled the generated depths. Q25 used CLIGEN-RS 6.0.1 and scaled precipitation before generation. Check dates, areas, annual depth and positive-day counts against the [weather inventory](prism/precip.csv).

Correlate daily changes in simulated and observed discharge over 16,435 consecutive pairs. For each of 50 gauge peaks compare daily mean flow on the observed date, maximum daily mean within one day of it, and total volume over seven days centered on that date. Five peak dates have estimated gauge values. Compare [half-hour peaks](storms.csv) separately. The largest value within a fixed 48-hour record can miss a delayed peak.

Rank the nonoverlapping weeks by the observed daily peak. Recompute NSE and original KGE on retained dates after excluding zero through 50 weeks. Independently omit just the peak dates or the 165 highest daily means. To attribute the original NSE difference, sum the squared errors of Q25 minus those of D25 over omitted dates and divide by the full-record sum of squared deviations from mean gauge flow. This contribution is additive across dates. The scores recomputed on each subset have their own denominators. The [paired interval](headroom.csv) reverses sign and endpoint order for D25 minus Q25. All exclusions are retrospective and leave the calibration unchanged.
