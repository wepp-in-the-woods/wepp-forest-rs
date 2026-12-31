# R12 replay on private Forest

30 December 2026 · [Findings](README.md) · [Interactive comparison](cedar-replay.html) · [Numerical failure and correction](numerics.md) · [Campaign](../package.md)

## Comparison design

Run 1 January 1980 through 31 December 2003 in every project. Keep all initialization years when evaluating later events. Each project has 864 hills, 1,904 overland flow elements (OFEs), 371 reaches and 8,766 calendar days. Retain [Cedar Map](../r4/README.md) gridMET ×1.00, the management files, slopes, Kcb 0.80, distributed D6, frost, eight drainage intervals per hour, hourly Harder–Pomeroy with zero offset, the single-layer pack with albedo 0.50 and initial saturation 0.75. This fixes the initial fraction. Pore volume determines the corresponding absolute stock. Keep the archived channel, R3 and groundwater files, including 100 mm capacity, 30-day turnover, full local return, next-day overflow and no deep loss.

The [R11 installation](../r11/README.md) generates new climate in its queued recipe. To retain the exact historical climate, R12 uses fresh filesystem projects with that installation's worker, soil builder, binary admission and recharge interchange. The worker rebuilt from the archived spatial inputs. The CLI ran the histories outside the queue. This study does not exercise new climate, project creation in the browser or a public deployment. R11 remains the integration test for the application path. The original executable stopped on hills 741 and 822. Treat the separately identified correction as a candidate.

| Case | Change | Distinct hill runs | Other passes |
| --- | --- | ---: | --- |
| A | GW8 Map historical assignment | 864 | None |
| B | R1 leading survey unit per OFE | 227 | 637 identical A decks |
| M | R4 experimental Aschoff proxy for 61829 | 108 | 756 identical A or B decks |
| D0 | R4 outcrop on M, converted to v2 with the R8 loader | 864 | None |
| F | New mineral and hydraulic profile at outcrop-only exposure, with D0 erosion inputs | 864 | None |
| E | As F with the actual new erosion lookup | 711 | 153 C decks without rubble |
| C | Complete continental build including half the rubble | 864 | None |
| Z | C using the R0 hill-wide land-use key for the soil lookup | 6 | 858 identical C decks |

A, B, M and D0 use R11 Forest `0d130a8b`. The others use `5c7f9717`. Compare via the actual solver outputs. No reweighting of partial histories. Reuse only within this replay. Force fresh executions for all 102 R1 hills in both A and B. Rejected D1 diversion and wholly exposed test surfaces remain outside this matrix.

## What each check establishes

- [Rebuild](rebuild.sh) uses the [RS5 footprint extraction](../../20261229_rock_soil_builder/rs5/footprints.py) and its authenticated cached survey body. The [worker](produce.py) verifies the survey metadata, resolves the full source, builds in both unit orders and compares to the independent RS5 artifact. [Audit](../../20261229_rock_soil_builder/rs5/audit.py) reconciles raster counts, component areas, catalog and evidence hashes, immutable base, specialization, YAML, Parquet and the compatibility export decision. The lookup Z uses [only six changed assignments](labels.py) in a [second worker call](alternative.py).
- [Mapping](mapping.py) distinguishes pixel area, plane area, old mode, mineral source and exposed fraction. In [profiles](results/profiles.csv), landuse is the R0 hill code, selected is the archived OFE code, chosen is the R4 spatial label and mukey identifies the new mineral source unit. Join [components](results/components.csv) on the survey keys, including every key in weights. The [reader probe](resolved.rs) records [resolved layers](results/layers.csv.gz) after the reader splits the surface and applies the lookup. The [trace](trace.py) checks the applied values and [deck digests](results/decks.csv.gz). The old_cells and new_cells fields describe source horizons. Use old_resolved_mm and new_resolved_mm for model boundaries.
- [Hill validation](validate.py) checks five signed water ledgers against the executable's precision bounds. Compare R1 A and B and R4 A, B and M by pass SHA-256. Compare D0 by [complete decoded day](../r8/verify.rs) because the old experiment carried its exposure outside the pass. Also test the R8 pass digests for its original D0 examples. [Repeat checks](compare.py) compare all output files under identical repeat and equivalent management references on fixed geometry. They also check every daily OFE WAT file and every water component for E and F. This tests shared scenario IDs on the existing physical routing mesh. [Cohort verification](cohort.py) checks each original R1 annual flux independently against the new published hill series. For the 68 candidate hills, average the majority and plurality rows of [cohort](results/cohort.csv) with area_m2 as weight. Autumn depths sum 23 full weeks over local hill area. Direct delivery here includes terminal lateral and surface water.
- [Publication](publish.py) checks both executable sidecars against the R11 WEPPpy and native reader, resolves inputs for every hill and uses Forest recharge publication and readback. The first publication attempt rejected scratch links before routing. The replay now passes resolved regular files to the unmodified reader. A uses serial decoding. The other cases use six independent instances of the same reader ahead of the publisher. Each returned table is matched to its hill and byte digest before WEPPpy writes the projection and receipt in order. The [router](route.py) checks each channel input digest and uses ten workers with 4,096 MiB of pass memory. Control comparisons exclude JSON receipts containing new identities. The C restart includes every output path and file in the comparison. It resumes on 1 January 1994 and switches on compressed read-ahead.
- [Scoring](score.py) compares projected dates, nonnegative class masses, daily inputs, 371 individual recharge histories, zero tile and deep loss, and [GW8](../../20261228_groundwater/gw8/evaluate.py) reach, aquifer, suspended, bed, class, source and gauge budgets. Sum terminal hill flux only. Multiply OFE depths by their modeled areas once. WAT soil water includes liquid and ice. ET sums Ep, Es and Er. Control ET, September and November soil stocks and mean snow come from R4 diagnostics after pass verification. The revised projects use their own WAT records.
- Use the original [observation mask and window code](../r4/observations.py). Reconstruct both sets of 50 largest nonoverlapping seven-day observations, centered on each observed peak. Count a miss if the highest simulated flow within one day is below half the observed peak. Prefer the same day on ties. Recession is the following three days. Shape is half the absolute distance between normalized daily shares. Daily flow compares 7,942 days from 1 January 1982 to 29 September 2003, including 304 estimated values. Alternative rows exclude flagged days or whole autumn weeks containing any estimate. Simulated annual totals use 22 complete calendar years. The sediment episode threshold is the 99th percentile of A over those years. Join consecutive days strictly above that threshold. The [contrast table](results/contrasts.csv) reports full-history totals and largest signed daily changes on the dates of maximum absolute differences. [Source accounting](results/audit.csv) includes initialization.
- [Winter arrivals](winter_arrivals.py) verifies every differing precipitation entry in C versus E. The [driver](../../../../src/continuous/driver.rs) records the input delivered today in WAT P. The [winter routine](../../../../src/continuous/winter.rs) can carry late hours to tomorrow. In the five cases the entering pack was empty and minimum air temperature exceeded freezing. Only one member had frozen water. For Julian days 340 and 365 the [start function](../../../../src/continuous/solar.rs) yields slot 14, leaving 11 hours. Reconstruct both days independently from the archived storm depth and duration, round to the same single precision as WAT and check exact equality. Area-weight those differences and check the basin reconstruction against a floating-point summation bound.
- [Report generation](report.py) embeds all 100 weeks. Week exports round to seven decimal places. Dates use the model calendar, discharge is in m³/s and columns ending in _t give tonnes/day. The [complete daily table](results/outlet.csv.gz) retains twelve significant digits. The comparison uses a common vertical scale for the selected lines within each panel.

## Reproduction

This is a manual replay. The archived spatial project, full GW8 and R4 data, R11 image, catalog and RS5 survey cache are local dependencies. Never stage into an archive. Use the repository [Python environment](../../../python.md) and run from its root. The private worker originally produced CE and its repeat in /state/r12. The script creates a fresh directory under the private worker’s state mount. The NoDb import requires its Redis service. Pass publication uses a separate offline container.

```bash
set -eu
export K=docs/work-packages/20261229_rock_outcrop
export J=$K/r12 R=docs/work-packages/20261229_rock_soil_builder/rs5
export G=/workdir/scratch/forest-gw8.cUfVUdSA/formal/full
export D=/workdir/scratch/cedar-r4.VOLm1xJg U=/workdir/scratch/rs5.e7245846
export L=/workdir/scratch/r11.a33d709e LIB=/workdir/scratch/cedar-r0.sXcnIQKv/lib
export X=$(mktemp -d /workdir/scratch/cedar-r12.XXXXXXXX)
export PY=$PWD/.venv/bin/python OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for folder in r1 r4 r12; do (cd "$K/$folder" && sha256sum --quiet -c evidence.sha256); done
docker cp r11-private-worker:/opt/r9/forest "$X/forest"
export E=$X/forest
dep=$("$PY" -c 'import json,sys
(p,)=[f for line in sys.stdin for f in json.loads(line).get("filenames",[]) if "libwepp_forest_input_contract-" in f and f.endswith(".rlib")]
print(p)' < "$U/build.json")
rustc --edition=2024 -O -L dependency="$(dirname "$dep")" --extern openwepp_input_contract="$dep" "$K/r8/verify.rs" -o "$X/verify"
bash "$J/rebuild.sh"
"$PY" -Bu "$J/hills.py" stage 42 A D0 B M
bash "$J/next.sh"
"$PY" -B "$J/paired.py" stage
"$PY" -B "$J/pilots.py"
"$PY" -B "$J/contact.py"
```

Build from the corrected source in a separate target directory. The study used the executable identified in [inputs](results/inputs.json). A rebuild may have a different digest. Always use the digest and sidecars for the actual binary. The six paired pilots used a single worker per hill. Production worker counts and concurrent loads affect time. The commands below serialize groups for clarity.

```bash
cargo test --workspace --locked
"$PY" -B "$J/levels.py" "$X/levels" >"$X/refinement.csv"
cargo build --locked --release --target-dir "$X/target"
T=$X/target/release
cp "$T/wepp-forest-rs" "$X/retry"
sha256sum "$X/retry" | cut -d' ' -f1 >"$X/retry.sha"
"$PY" -B "$J/candidate.py" 5c7f9717
E=$X/retry "$PY" -B "$J/erosion_pair.py"
E=$X/retry "$PY" -B "$J/labels.py" replay
bash "$J/projects.sh"
"$PY" -B "$J/parent822.py"
"$PY" -B "$J/mapping.py"
"$PY" -B "$J/lookup.py"
rustc --edition=2024 -O -L dependency="$T/deps" --extern wepp_forest_rs="$T/libwepp_forest_rs.rlib" "$J/resolved.rs" -o "$X/resolved"
"$X/resolved" "$X" >"$X/layers.csv"
"$PY" -B "$J/trace.py"
"$PY" -B "$J/score.py" score
"$PY" -B "$J/cohort.py"
mkdir -p "$X/native-full"/{runs,output}
src=/wc1/runs/wa/warming-championship/wepp/runs
cp "$src"/p741.{run,man,sol,cli,slp} "$src"/*.txt "$X/native-full/runs/"
(cd "$X/native-full/runs" && /workdir/wepppy/wepp_runner/bin/wepp_260430_hill < p741.run > ../log)
mkdir -p "$X/native822"/{runs,output}
cp "$src"/p822.{run,man,sol,cli,slp} "$src"/*.txt "$X/native822/runs/"
(cd "$X/native822/runs" && /workdir/wepppy/wepp_runner/bin/wepp_260430_hill < p822.run > ../log)
"$PY" -B "$J/native.py"
"$PY" -B "$J/evidence.py" "$X/results"
```

Compare the new tables to results here. Generation identities and machine-dependent timing can vary. To regenerate only the interactive from the committed data, run `.venv/bin/python -B docs/work-packages/20261229_rock_outcrop/r12/report.py`. Use the [site preview](../../20261223_pages_viewer/package.md#local-verification) and pass a Chromium executable, the standalone file and the served URL to [browser.py](browser.py). It checks both widths, all contrasts, event filters, keyboard controls, a chart click and the exported data.
