# Replaying the short Blackwood screens

31 December 2026 · [Findings and limits](README.md) · [Stage 4c](../../package.md)

## What the calculation changes

The shipped Green–Ampt solver in `src/infiltration.rs` brackets and bisects the inverse of the integrated infiltration law. For cumulative depth x and suction term s, the integral is x − s ln(1 + x/s). The production stopping test is a relative bracket width of 10⁻¹² with up to 80 bisections. The scratch [alternatives](candidate.py) keep the same onset, moving water, available pore space and depression storage in `src/event/ponding.rs`.

* The Newton trials start at y + √(2sy), where y is the cumulative driving integral. They divide the residual by x/(x+s). After eight unsuccessful iterations they return to the original bracketed solve.
* The [bounded update](increment.rs) solves directly for additional depth d after ponding. F is the front after any pre-ponding intake. Let g = K Δt for the remaining ponded time, t = F + s. All four lengths are in metres. The required root satisfies d − s ln(1 + d/t) = g. Entry is capped by remaining supply and soil room. With zero suction use gravity alone.
* Replace the logarithm with 2u where u = d/(2t+d). Solving the resulting quadratic gives the positive estimate d₀ = g + 4gs / (b + √(b² + 8gs)), where b = 2F + g. This form avoids subtracting two nearly equal depths. If g or d₀ already fills the available capacity the step can stop.
* Since ln(1+d/t) = 2 atanh(u), omitted positive terms sum to at most 2u³/[3(1−u²)]. The residual at d₀ is nonpositive and its derivative (F+d)/(t+d) increases with d. Dividing the residual bound by the derivative at d₀ gives

        0 ≤ (d − d₀)/d₀ ≤ s d₀² / [6t (2t + d₀) (F + d₀)].

  Accept the direct update when this upper bound is at most 10⁻⁴. Otherwise apply Newton to the incremental equation using log1p, with a relative correction test at 10⁻⁴ and the original inverse as fallback after eight iterations. The inequality controls the midpoint acceptance in real arithmetic. The Newton stopping test and floating-point implementation were checked separately. This is a local approximation to the existing infiltration law. It gives no guarantee about annual differences.
* The [additional rate test](rate.rs) brackets the change from its initial and final rates. The uncapped midpoint trial omits the correction and still applies the ordinary water and room limits at entry. The scratch incremental implementation bypasses the release's adjacent-strip cache of cumulative roots. A cap can differ between neighboring strips.

## Reference and design

The local archive contains the original Blackwood decks, progress file and completed hill outputs. [Deck hashes](decks.json) bind the inputs for both geometries. The original release executable SHA-256 is `b82d8958ee8d5e2d410df2310fa3c3d7aeb392b5c2e581097e184dd74515f5b5`. The scratch builds use Forest-RS 39382397689108e288342207c39ab581db890d2d. Use a fresh scratch root. These commands rely on the existing local archive and offline Cargo cache. They never start a watershed run.

```bash
set -eu
export F=/workdir/wepp-forest-rs X=/workdir/scratch/blackwood-stage4c-20261231
export Z=$(mktemp -d /workdir/scratch/blackwood-inverse.XXXXXXXX)
export R=$F/target/release/wepp-forest-rs PY=/workdir/wepppy/.venv/bin/python
export PYTHONPATH=/workdir/wepppyo3-topaz-order/release/linux/py312
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export V=$Z/replay/workpackage/stage4c/speed
mkdir -p "$V" "$Z/probe"
cd "$F"
cp docs/work-packages/20261231_wbt_variable_width_mofe/stage4c/speed/*.{py,rs,sh} "$V/"
ln -s "$F/docs/work-packages/20261228_groundwater" "$Z/replay/20261228_groundwater"
echo "b82d8958ee8d5e2d410df2310fa3c3d7aeb392b5c2e581097e184dd74515f5b5  $R" | sha256sum -c -
"$PY" "$V/inventory.py"
cmp "$V/decks.json" docs/work-packages/20261231_wbt_variable_width_mofe/stage4c/speed/decks.json
git archive 393823976 Cargo.toml Cargo.lock src third_party examples | tar xf - -C "$Z/probe"
"$PY" "$V/instrument.py" "$Z/probe"
(cd "$Z/probe" && cargo build --release --offline --locked -j 6)
cp "$Z/probe/target/release/wepp-forest-rs" "$Z/observed"
"$PY" "$V/short.py" ref observed
bash "$V/build.sh" fast coarse one new6 new4 new2 bis6 bis4 mid bound rate
"$PY" "$V/check_local.py"
"$PY" "$V/scalar.py"
"$PY" "$V/results.py"
"$PY" "$V/horizon.py" --run
"$PY" "$V/horizon.py"
"$PY" "$V/verify.py"
```

[The short runner](short.py) uses six workers per invocation and one model thread per deck on a Xeon E5-2697 v2 host. It changes only the requested history length in each run file. Each process has a 120 s guard. Timed release runs use GNU time user plus system seconds, elapsed seconds and peak KiB divided by 1,024. Builds and trials could overlap. Each model ran once per input. Use large differences to select candidates and repeat smaller contrasts on an idle machine before making performance claims.

The [first-year checks](results.py) read all 366 daily records, verify the five model balance bounds, sum class masses, cross-check the 144 ten-minute surface volumes against each daily total and compare diagnostic outputs byte for byte. The [longer comparison](horizon.py) uses the 1980–1983 prefix of original completed runs on 31, 350, 581, 199, 432 and 179 in both geometries plus rectangular 549 and G2 548. It excludes the failed G2 549 history. Daily export is volume divided by hill area. ET sums Ep, Es and Er weighted by OFE area. Closing soil water is the area-weighted last day of the year. Timing uses the first maximum HBP bin, with no physical timing inference for a dry year. The 5 mm annual application screen applies separately to each difference from the release. Existing balance bounds remain in force.

[The independent scalar check](scalar.py) compares the Rust increments to 120 bisections at 65 decimal digits across 2,793 combinations of front, suction, gravity and cap. The maximum relative discrepancy was 7.081 × 10⁻⁵ with the bound and 0.07158 without it. [The separate local test](check_local.py) covers 600 cumulative Newton inputs and reproduces the reported sediment guard failure independently of hydrology.

[CPU samples](profiles.csv) are leaf percentages from Linux perf on G2 549 in 1980, retaining symbols at or above 1%. The release used cpu-clock at 149 Hz, Newton and midpoint used cpu-clock:u at 349 Hz and the bounded run used cpu-clock:u at 401 Hz. Use a fresh output path under the same one-year deck for each sample, for example

```bash
cd "$Z/runs/bound/g2/549"
perf record -o "$Z/bound.perf" -q -e cpu-clock:u -F 401 -- "$Z/bound" hillslopes "$Z/bound-profile" run.toml --threads 1
perf report -i "$Z/bound.perf" --stdio --no-children --sort symbol --percent-limit 1
```

## Count repeated calls

The [probe](branches.py) resets the previous key each wave step. It counts exact consecutive repeats of F, s, g and the cap among calls. This tests reuse of the final bounded increment. It excludes opportunities to share an uncapped intermediate across different caps. The [report](branches_report.py) checks every output file against the bounded build before emitting counts. Timings from these extra twelve runs are excluded.

```bash
cp -r "$Z/src-bound" "$Z/src-branches"
"$PY" "$V/branches.py" "$Z/src-branches"
(cd "$Z/src-branches" && cargo build --release --offline --locked -j 6 --target-dir "$Z/probe/target")
cp "$Z/probe/target/release/wepp-forest-rs" "$Z/branches"
"$PY" "$V/short.py" branches
"$PY" "$V/branches_report.py"
```
