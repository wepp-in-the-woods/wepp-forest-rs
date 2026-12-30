# RS0 · Where does SSURGO document exposed rock?

**29 December 2026 · Inventory complete · RS1 is next**

[Explore the national inventory](coverage.html) · [Soil builder package](../package.md) · [Cedar experiment](../../20261229_rock_outcrop/r5/README.md)

## Findings

Cedar's outcrop records give an unusually complete picture. Applying the Cedar evidence requirement nationwide would leave most named outcrop components unresolved. Of 38,391 components with names starting with Rock outcrop, 24,934 (64.9%) have no horizon rows. Even among the 15,318 marked major, 8,188 lack horizons. A missing row says nothing conclusive about mineral thickness.

The national source contains **38,279 distinct map units** with those names. A unit can contain more than one such component. Some shares are zero or unknown. The following [cross-tabulation](results/signals.csv) counts each component once, independent of its share.

| Evidence on one component | Rock outcrop prefix | Other or missing name |
| --- | ---: | ---: |
| Surface R and surface lithic | 9,645 | 990 |
| Surface lithic only | 5,130 | 344 |
| Surface R only | 346 | 117 |
| Neither recorded | 23,270 | 1,165,102 |

Surface R means a horizon whose trimmed master designation is R at a representative top of 0 cm. Surface lithic means an explicit Lithic bedrock restriction with a representative top of 0 cm. The case-insensitive name prefix is a discovery aid. [Other names](results/labels.csv) include lava flows, pits and regional descriptions that mention outcrop later in the name. Absence includes unreported attributes. No combination was converted to a material class or runoff fraction.

**Preserve evidence by component.** In Oregon map unit 1689919, Lava flows (45%) has both surface indicators. Rock outcrop (5%) has the restriction and no horizons. Lithic Haploxerolls (50%) has both contacts at 28 cm. Joining the evidence at map-unit level would make all three signals appear to agree on the named outcrop. This is the one national unit with an outcrop prefix and a pair of surface indicators exclusively on another component. Retain it as a join regression case.

**Keep conductivity separate from profile depth.** Of [11,098 surface R horizons](results/conductivity.csv), 5,679 report positive saturated conductivity, 537 report zero and 4,882 have no representative value. These are reported values. Their measurement provenance and suitability for fracture flow remain unknown. The screen includes 62 surface R entries of nonpositive thickness. Retain the records for review before deciding what the solver should receive.

### What changes across surveys?

| Survey | Map units | Outcrop name | All three on one component | Shares sum below 100 with none missing |
| --- | ---: | ---: | ---: | ---: |
| OR051 · Multnomah County | 119 | 8 | 8 | 0 |
| CA693 · Tahoe Basin | 132 | 67 | 15 | 0 |
| CA719 · Tahoe National Forest | 334 | 116 | 0 | 220 |

These [whole-survey counts](results/surveys.csv) include land outside the study watersheds. They do not estimate exposed area. In the explorer, survey filters preserve all units in the selected surveys. The component panel uses [separate counts](results/survey_signals.csv) so major status and the three signals always refer to the same component.

### Coverage and exceptions

- The [nine source tables](results/tables.csv) span 31,316,865 rows in 3,386 survey areas. All primary keys were present and unique. All eight parent relationships resolved. Horizon and restriction rows were reduced independently to COKEY before joining components. Fragment and texture-group evidence was reduced to CHKEY first. Groups, textures and modifiers retain independent source keys in the extraction.
- The [share audit](results/shares.csv) reproduced the [planning counts](../scope.csv). All shares were reported and summed to 100 for 283,263 of 331,762 units. Another 45,876 had a short sum and 2,623 had missing shares. SQL sums alone would conceal 2,077 of the latter. No shares were scaled. Of 1,204,944 components, 6,724 have missing shares and 487 report zero.
- Among 366,754 [restrictions](results/restrictions.csv), 1,030 lack kind and 1,274 lack top depth. There are 21,516 components with multiple records, including 42 with distinct lithic depths. For 1,918 components, the shallowest reported lithic and R tops differ. Keep all records and inspect the disagreement before resolving a contact.
- Among 3,855,789 horizons, 67 intervals have nonpositive thickness, 2,643 report greater water content at 1,500 kPa than at 33 kPa and 48 have reported fragment volumes summing above 100%. There are 2,321 horizons without texture groups, 26,942 with groups but no representative and 4,383 with multiple representatives. None of the [23 available range triplets examined](results/ranges.csv) has a reversed pair of reported endpoints. These checks can overlap.
- The [field inventory](results/fields.csv) gives null counts, units and source definitions from the GeoPackage dictionary for all 121 selected fields. Depth uses cm and saturated conductivity uses µm/s. The 33 and 1,500 kPa fields describe whole-soil water by volume. Bulk density at one-third bar describes the fraction below 2 mm. Fragment volume and coarse-fragment weight percentages have different bases. Preserve them separately, particularly when testing whether a storage calculation corrects twice for fragments.

## RS1 handoff

1. Sample each evidence combination and split major from minor, zero and missing shares. Include units with no component horizons. Compare explicit restrictions, master designations and names before any defaults or pedotransfer. Investigate nonpositive thickness and ambiguous terminology separately.
2. Use the [45 screens](results/checks.csv) to select test cases. Each positive screen gives the first MUKEY and source key ordered numerically within it. The [37 example units](results/examples.csv) include all components, [horizons](results/example_horizons.csv) and [restrictions](results/example_restrictions.csv) in the displayed projection. Include Cedar 61829 and 61859, Blackwood 1652136 with four tied soil shares, 464804 with 90% total reported share and no horizons, and 1689919 above.
3. Compare local completion against withheld known properties and report how often each method abstains. Measure donor errors before proposing a substitute. Keep national buildability, geological precedence, rubble behavior, the revised API and project deployment open for their assigned stages. No model, climate or producer ran in RS0.

## Source and replay

The [checksums](source.sha256) were independently recomputed for the 31,549,528,132-byte archive and 117,836,186,624-byte extracted GeoPackage. Both match the local acquisition and import manifests for SSURGO release `2026-10-01`. The local soil-data-access checkout was [900a13a](https://github.com/rogerlew/soil-data-access/tree/900a13abced8ad1193a88aca4694f848286a2b94). At the archived preparation date the [import script](https://github.com/rogerlew/soil-data-access/blob/ade0193b646355e7977995b86b9ad7ce9acb0a2e/scripts/import_official.py) last changed at `ade0193` (SHA-256 `d954af18ddb1d22cbaffd98f8bf9b47d882d74616f6958c792240a6465316403`). That revision is inferred from source history. The activation receipt identifies service revision `9d09f7f` and combined release `forest-us-ssurgo-20261001-statsgo2-20161013-v1`. RS0 reads SSURGO directly, independently of that service and STATSGO2.

Run from the repository root with the [analysis environment](../../../python.md). The first replay used Python 3.12, SQLite 3.45.1, PyArrow 26.0.1 and DuckDB 1.5.6. The pinned national source directory must contain both files and its original `ssurgo-counts.json`. Use a fresh output directory for each release.

```sh
set -eu
V="$PWD/docs/work-packages/20261229_rock_soil_builder/rs0"
N=/workdir/soil-data-access/data/national
DB="$N/extracted/All_SSURGO_10_01_2026.gpkg"
OUT=$(mktemp -d /workdir/scratch/rs0.XXXXXXXX)
(cd "$N" && sha256sum -c "$V/source.sha256")
.venv/bin/python -B "$V/extract.py" "$DB" "$OUT/raw"
.venv/bin/python -B "$V/inventory.py" "$OUT" "$OUT/results" "$N/ssurgo-counts.json"
.venv/bin/python -B "$V/check.py" "$DB" "$OUT/results"
diff -qr "$V/results" "$OUT/results"
(cd "$V" && sha256sum -c published.sha256)
PYTHONPATH="$V" .venv/bin/python -B -c 'import report, sys, pathlib
sys.stdout.write(report.render(pathlib.Path(sys.argv[1])))' "$OUT/results" > "$OUT/coverage.html"
cmp "$OUT/coverage.html" "$V/coverage.html"
```

[Extraction](extract.py) streams a projection of each table in one read-only SQLite transaction. [Inventory](inventory.py) and [evidence reductions](evidence.sql) produce the survey tables and three keyed scratch files. The [independent check](check.py) reads SQLite again, verifies source counts and reconstructs component combinations by survey, planning totals and the example records. The [report generator](report.py) embeds data and shared styles. A fresh reduction reproduced all 14 CSV files byte for byte.

The original scratch directory is `/workdir/scratch/rs0.GKwkan4y`. Use `raw/`, `units.parquet`, `components.parquet` and `horizon_evidence.parquet` for RS1. Join on original keys. The scratch projection and reductions occupy approximately 367 MiB. Extraction took 155.0 s elapsed and 150.5 CPU s with 276 MiB peak RSS. The four-thread inventory took 16.6 s elapsed and 55.7 CPU s with 2.41 GiB peak RSS. These costs exclude source hashing, verification and presentation. They describe the inventory only.
