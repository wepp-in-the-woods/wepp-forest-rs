# Reproduce the groundwater location experiment

28 December 2026 · [Findings](README.md) · [Predeclared comparisons](plan.md) · [Controls and setup](controls.md)

Use Bash, GNU time, the [project environment](../../../python.md) and local archives. Start with the GW0 commands in the same shell. They create a disposable source tree, the baseline executable and complete annual HBP blocks for the 13-year pilots. The scripts use fresh destinations. None of the diagnostic inputs belong in a production run file.

## Change first admission once

[location.patch](location.patch) leaves upstream forwarding in place. The archived 1 ha rule assigns a volume A at its first eligible reach. The scratch executable multiplies both the water source and its weather signal by the local share p. It leaves the channel footer, soil, local forcing, class inputs, routing and sediment parameters intact. A fourth route holds the original weather signal at p = 0. The separate [dry test](dry.patch) fixes the intake decision on the same fresh state.

| Identifier | Local water | Signal to weather | Added at gauge |
|---|---:|---:|---:|
| local | A | A | 0 |
| half | A / 2 | A / 2 | A / 2 |
| zero | 0 | 0 | A |
| held | 0 | A | A |

One day has 144 accepted 600 s intervals. The direct gain has uniform support. [check.py](check.py) verifies every reach-day share using channel area and Base depth. It adds bypass to the terminal volume once, and adds bypass divided by 86,400 to the terminal peak in m³/s. The same gain carries no grains. The held-minus-local difference includes antecedent changes from water location. Zero minus held includes all consequences of losing the WSHIRS activation signal. This path decomposition depends on the order of the tests.

```sh
repo=$PWD
(cd "$X/code" && git apply "$E/location.patch" &&
 cargo build --release --locked --bin wepp-forest-rs)
cp "$X/code/target/release/wepp-forest-rs" "$X/diagnostic"
ln -s "$repo/tests" "$X/code/tests"
ln -s "$repo/docs" "$X/code/docs"
(cd "$X/code" && git apply "$E/dry.patch" &&
 cargo test --release --lib --locked gw1_dry_limit -- --nocapture > "$X/dry.log")
grep -E '^(probe,|dry,)' "$X/dry.log" > "$X/dry.csv"
cmp "$X/dry.csv" "$E/dry.csv"
"$py" -B "$E/run.py" "$A" "$B" "$X" 1 10 pilot-D10-clean
"$py" -B "$E/run.py" "$A" "$B" "$X" 4 6 pilot-D10-{local,half,held,zero}
"$py" -B "$E/run.py" "$A" "$B" "$X" 5 5 pilot-Rule-{clean,local,half,held,zero}
for key in D10 Rule; do
  "$py" -B "$E/check.py" "$A" "$B" "$X" pilot "$key"
done
"$py" -B "$E/run.py" "$A" "$B" "$X" 4 5 full-D10-{local,half,held,zero}
"$py" -B "$E/run.py" "$A" "$B" "$X" 6 4 full-{Rule,Map}-{local,half,held,zero}
"$py" -B "$E/run.py" "$A" "$B" "$X" 4 5 full-D25-{local,half,held,zero}
dest="$X/reduced"
mkdir -p "$dest"
for key in D10 Rule Map D25; do
  "$py" -B "$E/check.py" "$A" "$B" "$X" full "$key"
  "$py" -B "$E/reduce.py" "$X" "$dest" full "$key"
done
"$py" -B "$E/reduce.py" "$X" "$dest"
"$py" -B "$E/verify.py" "$X" "$dest"
```

The two integers in [run.py](run.py) are jobs and threads per job. The long batches overlapped during the study. The diagnostic SHA-256 was `a5503e2cafd64fb44c4c8fc5391339b9c0cbc4fadf45c42ba6a9dbb03b65c584`. Each case retains the unrounded daily route and gauge series in `checked.parquet` under `/workdir/scratch/forest-gw01.cguKnTJ9`. Use [checks.csv](results/checks.csv) for output digests, errors and run costs. Timing and memory columns vary with load.

### Balance and scoring

- Compare local against archived budget bytes, terminal water, peaks, event output, reach sediment, channel soil balance and class arrays. Compare both pilots with clean release output. Require pilot daily series to equal full-history prefixes for all four routes.
- The routing balance in m³ is hill runoff plus subrunoff plus original groundwater plus local channel supply minus net channel loss, combined gauge volume and change in channel water. [verify.py](verify.py) uses independently reported annual hill totals. The paired daily check cancels common hill supply. Signed net loss can be negative. Unmet intake is a diagnostic, never a second loss. Report floating-point differences across the single-precision channel interfaces.
- In dry kg, hill delivery plus fresh detachment equals outlet export plus changes in loose bed and suspension. The [sediment audit](../../20261228_sediment/baseline.py) checks reach and network closure, compares all daily volumes, carries stock across midnight and reports maximum class errors. Gross release and deposition can recycle the same grains.
- [reduce.py](reduce.py) matches gauge days including estimates. Blackwood flow scoring covers 1982–2025 and Cedar covers 1982 through 29 September 2003. Annual rows use calendar years, including startup. Seven-day minima require seven consecutive daily values and are dated by the last day. Season rows group months across evaluation years. The post-storm subset comprises days outside events with an event in the preceding seven days. It overlaps the between-event group. Period stock changes sum daily changes. Last stocks refer to the final included day.
- Retain the original 36 Blackwood windows and wepp_260430. Event rank orders modeled tonnes from largest to smallest. Count crossings of the observed load and changes in membership in the descriptive 0.5–1.5 ratio band. Check results against the [original peak table](../../20261228_sediment/results/peaks.csv). The annual maximum bounds any same-water-year peak even when instantaneous event observations are unavailable.

## Inspect channel sources

Keep the earlier [K2power4](../../20261228_sediment/calibration/README.md) experiment separate. Its input is the D10 pass set with twice the erodibility and settling exponent four. Use its original calibration directory. The [observer](source.patch) reads the actual interval opening and calls R3 on a copy. It records both origins in all five classes, the finite substrate debit, settling of arrivals, fresh deposits, repeated settling after pickup, rejection and dry deposition. No shadow result enters the route.

```sh
W=/workdir/scratch/blackwood-delivery.hZij7crc
(cd "$X/code" && git apply "$E/source.patch" &&
 cargo build --release --locked --bin wepp-forest-rs)
cp "$X/code/target/release/wepp-forest-rs" "$X/observer"
uv run --no-project --offline --with google-crc32c python -B "$E/trace.py" "$A" "$B" "$X" "$W" 4
"$py" -B "$E/spatial.py" "$X/code"
(cd "$X/code" && cargo test --release --locked --bin wepp-forest-rs gw1_profile_response)
"$py" -B "$E/sources.py" "$X" "$W" "$dest"
```

[trace.py](trace.py) rebuilds 1980–1986 HBP directories and checks the original hashes. The observer SHA-256 was `964b3e3ce58e9a409f47e3f998e1685259149f09bce14c8f0939321b395fc553`. The [source reduction](sources.py) checks 33 days × 144 steps × 4 reaches × 5 classes for each history or shadow. It reconciles daily deposition, release, stock and export with ordinary reporting. For each zero route use its own local reference. For K2power4 use D10. Replace opening loose material, suspended grains and cumulative substrate use at each interval. Then replace incoming class loads too. These reset calculations need no assumption about a long-term alternative bed. Each interval closes separately. The sums of their artificial stock changes are not continuous event balances.

All five shortened budgets and relevant water, peak and sediment tables match their longer runs through **29 December 1986**. The final two days differ after changing the simulation end. For example D10 export on 30 December was 4.407959502900514 kg versus 4.407959719519374 kg. The last analyzed day was 5 June. Keep the two tail days outside the attribution and use the full histories for basin results. The end-of-calendar difference remains unexplained.

[spatial.py](spatial.py) reuses the [pulse study](../../20261228_sediment/spatial/probe.py) texture and grade integration and copies the production exchange with one 300 s update. The [test](spatial.rs) reconstructs the moving fraction from recorded supply and closing suspension, verifies one-section pickup, deposition, rejection, fresh erosion and export against R3, then partitions the opening bed, cumulative cut and side supply evenly into ten sections. It advances each section in order twice using the same discharge and the same head input. Compare equal grades first and mapped grades second. This isolates the local sensitivity of exchange. It omits feedback to water routing, travel through subreaches and accumulation of altered beds over time.

## Terrain and report

```sh
uv run --isolated --offline --locked --group geo --group analysis python -B "$S/spatial/terrain.py" /wc1/runs/gr/graceful-ratification "$X"
cmp "$X/terrain.csv" "$S/spatial/terrain.csv"
url=https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/n40w121/USGS_13_n40w121.tif
uv run --isolated --offline --locked --group geo --group analysis python -B "$E/terrain.py" "$url" "$dest/finer.csv"
for name in annual changes events periods rank water sources grains sections finer; do
  cmp "$dest/$name.csv" "$E/results/$name.csv"
done
"$py" -B "$E/report.py"
```

[terrain.py](terrain.py) samples the USGS one-third arc-second tile by nearest pixel at 10 m offsets in EPSG:32610. The local NED13 catalog points to a mutable URL. The response was dated 20 May 2026 with ETag `c4be10bf609b08bc568121636f74982f-82`. The [sampled elevations](results/finer.csv) preserve the comparison offline. A later tile may differ.
