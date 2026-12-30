# R7 · From survey evidence to staged soil

**29 December 2026 · Local experimental producers · RS4 exception review**

[Campaign](../package.md) · [National explorer](../../20261229_rock_soil_builder/rs4/national.html) · [National results and costs](../../20261229_rock_soil_builder/rs4/README.md) · [R6 specification](../r6/soil.md) · [Parity receipt](verification.json) · [Controls](controls.json)

**Decision.** The service, builder and staging adapter agree. Four of Cedar's 14 map units and none of Blackwood's 34 qualify for automatic staging. Keep projects on their current paths. Review weathered contacts, other restrictions and rubble before project integration. A universal mineral fallback cannot resolve those materials. Retain the largest eligible soil and preserve the [selection audit](../../20261229_rock_soil_builder/rs4/results/alternatives.csv). Do not infer runoff or sediment effects from this build.

## Local sources

The sibling checkouts use isolated branches named `feat/r7-survey` based on the [R6 pins](../r6/manifest.json). These revisions are local. No shipped library, shared database, NoDb setting, preset or Forest physics changed.

| Owner | Revision | What the experimental path runs |
| --- | --- | --- |
| soil-data-access | bad1326 fixtures, 4d8f279 service, 1096176 evidence, 4691f88 documentation | A pinned nine-table projection, ordered donor index and separate read-only v2 API. The two endpoints advertise and serve `forest-survey-v1`. |
| wepppyo3 | 749f30b, corrected by 5cc9973 | `forest_soils.SURVEY_API_VERSION = 2`. A frozen donor pool, geological classification, completion, native Rosetta and hydraulic preparation. Existing `API_VERSION = 1` remains available. |
| WEPPpy | de5221cff, 81a42262d verification | `wepppy/soils/forest_rs/evidence.py` acquires, verifies, caches and stages the base. `wepppy/climates/observed_reconstruction.py` prepares offline daily and hourly tables. |
| Forest-RS | 4af937c4 reference | R7 adds offline qualification and evidence. The existing executable does not consume soil v2. |

### Source, transport and caching

The importer verifies SHA-256 of the 1 October 2026 SSURGO GeoPackage, then builds separate map-unit partitions. Component percentages remain on component rows. The HTTP path deduplicates shared legends and returns all children with their native identifiers. A transaction makes the loaded snapshot visible only after the release checks pass. The consumer pins metadata including release, projection, source digest, units and batch limit. Each cache key also includes service, sorted request, policy and catalog identity.

The reference endpoint reproduced [1,195 rows](../r6/survey.json) including the absent-key report in two orders. Ten invalid requests produced the expected errors. The wider [comparison](verify.py) independently queried the GeoPackage for 82 inventory and control keys and 100 additional keys selected by ordered survey ID. All 19,948 rows agreed field for field. Cold, warm, reversed-row and reversed-batch decisions agreed with direct derivation and the national build. Each of the 15 available R6 keys also agreed in isolation. This establishes transport and deterministic derivation for the sample. Both paths use the same native rules.

[Failure checks](cache.py) forced a 413 split, interrupted the second half and changed release and catalog identities. No incomplete request published cache entries. Four unresolved real footprints and one area deficit left the prior staged files intact. A cache hit still verifies metadata. Handle transient retries in the calling job. The adapter writes the receipt then the soil file, each by atomic replacement. Readers must check their hash agreement. A project-wide atomic generation and invalidation of downstream passes belong to R9.

### Mineral and spatial controls

The [control replay](controls.py) used the shipped API 1 extension from 9a3b669. For the leaders of 61824, 61825, 61857 and 61858 all ten retained mineral layers matched on texture, bulk density, organic matter, CEC, dry rock mass, anisotropy, vertical K and prepared FC and WP. Top-layer interrill and rill erodibility and critical shear also agreed. The check compares valid rows after removing leading organic rows. It does not claim complete project equivalence.

For 61829 the recipient retains 300 and 1,520 mm bottoms, upper CEC 22.5 and K 32.4 mm/h. COKEY 28066747 supplied only five missing fields per horizon to 28066775. Its organic cover did not transfer. For 61859 the 25% exposed fraction remains separate from the 6% rubble. A weathered contact or unconfirmed rock stays in the evidence. An isolated disagreement at depth excludes that mineral profile. With an eligible alternative the disagreement alone does not change surface exposure, as in the 61824 and 61825 controls.

A synthetic two-OFE footprint exercises the actual adapter. The first mixes 75 m² of 61857 with 25 m² of 61825, giving 5% rock. The second uses 20 m² of 61858, giving 6%. The staging receipt binds the raster identity, weights, policy, catalog, unit decisions and base checksum. The profile uses the largest contributing eligible mineral area. A conflicting tie blocks staging. Complete rock has a null mineral profile. Forest receipt, specialization, raster sampling, NoDb persistence, project rebuild and export remain downstream work.

### Audit a staged soil

**Operator decision, 29 December 2026.** Keep the largest eligible mineral component even when a larger one was excluded. Relative size alone never triggers a review or blocks staging. Record why each alternative was excluded so a future field discrepancy can be investigated.

The [staged example](example/selection.soil.yaml) and [build receipt](example/selection.soil.evidence.json) use actual AK645 survey unit 49524 and a synthetic 100 m² footprint. The example raster digest identifies that synthetic footprint. Its [audit CSV](example/selection.csv) shows the selected 5% COKEY 28434896 and all three excluded alternatives with original shares and reasons. [The regression](cache.py) stages it again, verifies both files byte for byte and rejects a changed base.

To inspect any R7 pair, run this from the Forest root. The [reader](selection.py) needs only Python and the two adjacent artifacts. It verifies the staged base digest first. Preserving `footprints[].leader` and `units[MUKEY].leader` distinguishes selection across mapped areas from component selection within each map unit. Component shares describe the map unit. They are independent of the OFE footprint area and confirmed rock fraction.

```sh
r7=docs/work-packages/20261229_rock_outcrop/r7
python3 "$r7/selection.py" "$r7/example/selection.soil.yaml"
```

### Climate preparation

For each [R6 synthetic series](../r6/weather.json), 731 daily rows and 17,544 hourly temperatures matched the supplied CLIGEN inputs. The adapter preserved the observation mask. It selected a whole-hour UTC series for fixed local standard days. Daymet retained vapor pressure with 365 cap flags, gridMET retained its RH extrema, and PRISM converted declared hPa endpoints to RH. Two invalid PRISM pairs used the daily dew point. The flags refer to the constructed examples. This tests a prepared donor cell. Live ERA5-Land acquisition, geographic selection, sidecar negotiation and Climate NoDb remain open. No new weather or watershed runs were needed.

## Reproduce the checks

From the Forest root, use [project Python](../../../python.md), sibling revisions above and the pinned national file. Use an empty scratch directory on a filesystem with space for the projection, database and derived records. This example creates a private PostgreSQL cluster with only a local Unix socket. Run it as an unprivileged account with PostgreSQL 16 binaries on PATH and unused local ports. The service uses the serving role only. Keep the R6 generated products for the final climate comparison.

```sh
set -eu
root=$PWD
r=$root/docs/work-packages/20261229_rock_outcrop
s=$root/docs/work-packages/20261229_rock_soil_builder/rs4
p=$root/.venv/bin/python
a=/workdir/soil-data-access-r7
o=/workdir/wepppyo3-r7
w=/workdir/wepppy-r7
db=/workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg
x=$(mktemp -d /workdir/scratch/r7.XXXXXXXX)
export PGHOST=$x PGPORT=55387 PGDATABASE=postgres
initdb -D "$x/pg" --auth-local=trust --auth-host=reject --locale=C -E UTF8
pg_ctl -D "$x/pg" -l "$x/server.log" -o "-k $x -p $PGPORT -c listen_addresses=''" start
psql -X -v ON_ERROR_STOP=1 -c 'CREATE ROLE soil_serve LOGIN' \
  -f "$a/migrations/001_replay.sql" -f "$a/migrations/002_survey.sql"
"$p" -B "$a/scripts/import_survey.py" "$x/data" --source "$db" --workers 12 --load
(cd "$a" && cargo build --locked --release)
url=http://127.0.0.1:45827
DATABASE_URL="host=$x port=$PGPORT user=soil_serve dbname=postgres" \
  LISTEN_ADDR=127.0.0.1:45827 CODE_REVISION=$(git -C "$a" rev-parse HEAD) \
  "$a/target/release/soil-data-access" > "$x/api.log" 2>&1 &
server=$!
trap 'kill "$server" || true; pg_ctl -D "$x/pg" stop -m fast' EXIT
(cd "$o" && cargo build --release -p forest_soils --features extension-module)
mkdir "$x/native"
cp "$o/target/release/libforest_soils.so" "$x/native/forest_soils.so"
export PYTHONPATH=$x/native
"$p" -B "$a/scripts/verify_survey.py" "$url" "$r/r6/survey.json"
"$p" -B "$s/build.py" "$x/data" "$x/out"
"$p" -B "$s/summary.py" "$x/data" "$x/out" "$x/native/forest_soils.so"
"$p" -B "$s/audit.py" "$x/data" "$x/out"
"$p" -B "$r/r7/verify.py" "$w" "$x/data" "$db" "$x/out" "$x/check" "$url"
"$p" -B "$r/r7/cache.py" "$w" "$db"
"$p" -B "$s/build.py" "$x/data" "$x/reverse" --reverse
diff -qr "$x/out" "$x/reverse"
"$p" -B "$s/report.py"
```

After the [R6 replay](../r6/README.md#offline-replay) sets `out` to its scratch path, compare its products using the bundled, unchanged Python 3.12 module.

```sh
PYTHONPATH="$o/release/linux/py312/wepppyo3" "$p" -B "$r/r7/controls.py" "$w" "$out/products"
```

Use a disposable checkout to regenerate the checked-in summaries. Binary hashes depend on build location and toolchain. Compare the decision digest and canonical sample independently of the binary identity. Keep large inputs, database files, the donor pool and all per-unit NDJSON records outside Git.

## Verification record

- Service tests passed 5 Rust and 40 Python checks. The isolated legacy Compose replay at 4d8f279 passed five SSURGO and STATSGO2 cache fixtures, lifecycle and request controls. Its initial database checkpoint exceeded the startup timeout. Restarting the same private volume recovered the initialized database. The first national replay ran before the service commit and carried the fixture revision in its legacy metadata. A fresh service built at 1096176 passed the fixture tests and reproduced the 182-key receipt byte for byte with the committed identity.
- Native tests passed all 10 cases, formatting and strict Clippy. The producer is a scratch extension. The release package retains the API 1 library.
- WEPPpy focused validation passed 451 tests with 6 skips. The broad check with the qualified extension passed 14,916 tests with 585 skipped and 1,154 deselected in 2,413.29 s. Both isolated worktree validations passed. The WEPPpy tracker identifies both receipts.
- Standalone and site previews at 390 and 1,360 px passed keyboard, filter, selection and CSV export checks, including the excluded alternatives for 49524. The site verifier checked 89,260 internal links and all 86 report payloads.
