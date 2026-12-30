# RS1 · When a soil survey has no horizons

**29 December 2026 · Offline study v1 · Stop for joint R5 and RS1 review**

[Interactive comparison](study.html) · [National soil builder](../package.md) · [Source inventory](../rs0/README.md) · [Cedar synthesis](../../20261229_rock_outcrop/r5/README.md)

## Decision for R6

I recommend **one fallback policy with a last resort for identifiable mineral soil**. Keep the recipient’s contact, component percentage, depth reference and valid reported properties. Fill only missing fields. If there is no profile, first look for a useful soil-bearing component in the map unit, then the same soil series locally, the same series elsewhere and finally an explicitly flagged representative soil from the survey. A single national profile can be an operational last resort if the operator accepts the uncertainty. It performed poorly enough that I would keep its identity and affected area visible in every project receipt.

Three decisions still need approval.

1. **What qualifies as rock?** Use agreement between outcrop identity, surface R and a surface lithic contact as the strongest evidence. An explicit surface lithic contact terminates mineral depth even when the component is named differently. A single indicator, a name alone or conflicting evidence warrants a distinct status. Prevent mineral defaults and Rosetta on these records pending resolution. Keep canopy independent. Fracture transmission remains unknown.
2. **Where can a fallback operate?** Permit same-series field completion on compatible mineral intervals. If no soil horizon exists, record the source of the borrowed profile and constrain its extent. Keep urban, water, organic, rubble, unknown material and unknown percentages separate. Require review of ambiguous ties and unresolved material before publishing a complete project. A fallback for the mineral portion cannot settle the fate of rubble.
3. **How much automation?** I would carry survey and national substitutes as identified, low-confidence results for review until independent basins establish their effects. Use a single documented order and publish the exceptions. Do not offer a set of alternative runoff calibration controls.

## Who needs a fallback?

[All 331,762 map units](results/decisions.csv) were screened. [10,327](results/no_profile_units.csv) have no horizon rows on any component. Many describe water or other special materials. Of 251,810 horizon-free components, 124,003 have a positive share and fall into the study’s soil category. [72,236](results/gaps.csv) have uncertain identities, including generic labels and missing component kinds. Others include named outcrop and rubble. These are counts of survey records. Only the Cedar calculation below has spatial weights.

| First opportunity | [Soil components](results/fallback.csv) | [Map units](results/fallback_units.csv) | Of which entirely without horizons |
| --- | ---: | ---: | ---: |
| Existing complete mineral candidate in the unit | — | 45,236 | 0 |
| Same series in the survey | 85,796 | 2,142 | 177 |
| Same series outside the survey | 14,547 | 269 | 5 |
| Other series in the survey | 23,533 | 1,899 | 1,245 |
| No such candidate | 127 | 1 | 1 |
| Total | 124,003 | 49,547 | 1,428 |

The component count treats every gap independently. The map-unit count asks whether **any** one candidate could represent the mineral remainder. It credits an existing complete profile first, regardless of share. This is an optimistic search bound. It does not require that the profile match all missing components, that shares be complete, or that the other materials be resolved. Of the 23,533 survey-only cases, just 832 have a reported hydrologic group. A group-based default would frequently have no input.

The [last map unit](results/residual.csv), Colorado 500960, contains 90% Dune land and 10% Entisols. Both lack horizons. Supplying a national soil for the latter leaves the dune material unresolved. A universal substitute at whole-unit scale would silently assign nine times that area again.

There is a separate [partial record problem](results/missing_fields.csv). Among positive-share components with incomplete texture or a disqualifying CEC, 14,708 of 38,142 have a potential same-survey series match. Another 4,146 have a match only elsewhere. For 12,204 incomplete hydraulic or volume records with usable texture, 6,839 have a local match. Texture supports testing pedotransfer for hydraulic fields. It does not supply missing fragment volumes or decide a geological contact.

## How much accuracy is lost?

The [withholding experiment](results/scores.csv) used 86,310 distinct series and profile combinations within 800 test surveys. The values being reconstructed are survey records, which may include estimates. This tests consistency with the database. It cannot establish true basin storage or validate runoff. Every target has a known profile, so inference to components with no horizons, especially broadly named taxa, remains uncertain.

| Mean absolute error on the same 60,194 profiles | Local series | External series | National center |
| --- | ---: | ---: | ---: |
| Mineral depth, mm | 112.8 | 173.4 | 406.0 |
| Pore storage, mm | 59.9 | 88.0 | 214.9 |
| Plant-available water, mm | 22.1 | 31.3 | 67.9 |
| Thickness-weighted conductivity, mm/h | 22.4 | 35.4 | 82.7 |
| Surface fine-earth erodibility Kf, survey units | 0.036 | 0.052 | 0.090 |

Even the local series had a 90th percentile absolute plant-available water error of 64.1 mm. For all 86,310 targets the same-series sequence found 82,938 matches. Adding the survey center supplied the other 3,372. Mean absolute plant-available water error rose from 23.7 mm on matched series to 25.1 mm on the extended set. Those denominators differ.

**The hard cases matter most.** For the 3,372 without a test series match the survey center reduced mean absolute plant-available water error from 74.9 to 60.2 mm and pore storage error from 225.8 to 188.3 mm relative to one national profile. Its conductivity error increased from 90.3 to 94.3 mm/h. The 90th percentile plant-available water error remained 130.4 mm. Every test survey had a candidate in the opposite half of its profiles. The one genuinely unmatched unit has no known response, so the national profile is an evaluated comparator, not a validated rescue.

**Retain the restriction.** On the [19,199 paired targets with explicit buried contacts](results/contacts.csv), 6,477 donors in the full sequence extended below the contact. Clipping only the excess reduced depth MAE from 123.2 to 42.2 mm, pore storage MAE from 53.6 to 30.8 mm and plant-available water MAE from 16.7 to 11.5 mm. Another 6,040 donors ended above the restriction. Extending them would invent material. The national profile alone crossed 18,132 contacts. Its plant-available water error fell from 114.3 to 26.1 mm after clipping.

**Keep reported fields.** On the matched 60,194 hydraulic masks, local series transfer had top-interval K MAE of 18.4 mm/h versus 58.3 for Rosetta H2 and 55.3 for H3. Field capacity MAE was 2.06, 3.38 and 3.61 percentage points respectively. Local K still had 252 mm/h 99th percentile absolute error. Common survey templates and reported K classes favor copying. Do not replace measured K or infer that H2 should displace H3 generally. In the joint Cedar mask 449 local transfers failed texture closure and abstained. Mean absolute derived interrill coefficient error on the remaining 59,745 was about 340,000 kg s/m⁴. Its 99th percentile reached 4.07 million.

## Contacts, mixtures and controls

- [Material screens](results/materials.csv) and [survey counts](results/area.csv) keep components distinct. Restricting full zero-soil candidates to complete 100% mixtures with all three signals gives [68 units](results/limits.csv). Admitting single indicators alongside the label gives 104 and adding names alone gives 167. Among outcrop names with horizons but no surface lithic entry, only [346 of 1,079](results/hidden_contact.csv) have a surface R. Absence of evidence does not establish ordinary soil.
- The [native API 1 comparison](results/native.csv) uses 14 Cedar and 34 Blackwood units from R1, the remaining RS0 examples and 500960. It selected 68 of 80 units and retained R in six. It assigned 21.304 mm/h to Cedar 61829’s 152 cm rock interval, Blackwood 1652136’s 25 cm rock interval and Cedar 61718’s 152 cm rubble interval. The same defaults reach three materially different cases. [Compare the screens](results/cases.csv) and [individual components](results/candidates.csv). This is a direct native derivation, before file export and WEPPpy fallback.
- [Cedar 61829](results/aschoff.csv) contains 55% outcrop, 30% rubble and 15% soil. Local Aschoff 61824 and the R5 proxy 61825 share the same 300 and 1,220 mm mineral intervals below 100 mm of organic cover. They supply the same missing sand, very fine sand and retention values. Keep 61829’s own 0–300 and 300–1,520 mm geometry, K, density, fragment volume, organic matter, clay, CEC and Kf. Upper CEC is 22.5 versus 50 for both donors. The local and R5 profiles repeat the same template. This is one analogue. The R5 wholesale change reduced modeled hill supply by 11.90 t/year. RS1 does not rerun that history.
- [Rubble sensitivity](results/sensitivity.csv) using that profile on the 15% mineral share yields 22.05 mm of available water over 61829. Treating all rubble like soil yields 66.14 mm. These deliberately different assumptions illustrate why the rubble decision matters. For Blackwood 1652136 four tied soil series span 130 to 1,500 mm of mineral depth. On the 8% soil share their contribution spans 0.39 to 4.05 mm. In 464804 the two reported shares total 90%. Keep the remaining 10% unresolved.
- [All 1,904 Cedar OFEs](results/cedar.csv) use the original 192,583 pixel assignments. Multiplying component percentages by within-OFE pixel shares reproduces the R0 154.0125 ha rock footprint to CSV precision and identifies 64.6689 ha of rubble separately. The same canopy and routing geometry remain in place. No hydrology, sediment or project performance run was made.

## Methods and reproducibility

[Material rules](material.sql) work on COKEY. Flag interval and contact disagreements before assigning material. Keep weathered and densic bedrock separate from hard contacts. Use the shallowest applicable top for the screening thickness. Exclude O-prefixed, R, W, M and unknown master designations from the mineral proxy. Generic H remains eligible on soil-bearing components with usable data. Report unresolved cases. Screening is a hypothesis for R6 review.

For a complete candidate require continuous mineral thickness to the contact, positive sand and clay with a nonnegative silt remainder, no reported nonpositive CEC, K ≥ 0, 0 ≤ wilting ≤ field capacity ≤ 100%, positive density below 2.65 g/cm³ and compatible fragment volume. Use 2.65 g/cm³ as a common mineral particle-density assumption for this sensitivity. Sum thickness × (1 − density / 2.65) × (1 − volume fraction of fragments) for pore space. No fragment rows assume zero for this calculation. [239,291 screened candidates](results/contacts_summary.csv) use this assumption somewhere. The explorer offers a reported-fragments subset. Whole-soil retention percentages multiply thickness directly. K means the thickness-weighted reported value converted by 3.6 to mm/h, a descriptor rather than hydraulic conductance. These totals precede the native hydraulic truncation. Preserve its independent later-layer K < 2 µm/s diagnostic and 200 mm internal break without padding the profile. [Boundary records](results/boundaries.csv) include partial layers and zero and absent K.

[Matching](donors.sql) requires positive series share, available erosion inputs, valid top very fine sand and organic matter, and retention below estimated pore capacity in each interval. This left 746,516 records. Use one test template per survey and normalized series, keyed by ordered thickness, sand, clay, density, K, retention and fragments. Exclude copies of this template even if the IDs differ. The first hex digit of the survey symbol’s MD5 assigns 0–3 to testing. All outside-survey training excludes every test template, leaving 276,005 rows across 2,460 surveys. Hashes here are deterministic grouping labels.

Within a series select the most repeated eligible alternative template, breaking ties by lowest COKEY. Local donors may use different templates in the test survey. External donors never see it. For the survey center, split by first template digit 0–7 versus 8–f and use only the opposite half. Select the record closest to median ranks in depth, pore storage, field capacity, wilting point, mean K and top Kf. Sum absolute rank distances, then break ties by key. Use the same score on national training records for the national center and within each hydrologic group for the group comparator. Group selection minimizes the national rank distance within that group. The national center was Rothican, MUKEY 349503, COKEY 29012380, 1,520 mm deep. The [actual gap census](summary.py) uses the full release for lookup availability. It does not transfer any values.

[Scoring](score.py) gives each target equal weight. Bias is signed prediction minus reported reference. Absolute tails use linear quantiles. Single masks replace the indicated top field only, including very fine sand for derived Ki. Keep the other retention endpoint and abstain on inverted pairs. Joint masks hide K and both retention fields or the four Cedar fields above. [H2 and H3](native.py) take texture and, for H3, reported bulk density. Withhold all three hydraulic fields from inference, translate fine-earth retention to a whole-soil estimate using the observed fragment fraction, and score only the requested quantities. Kf is the source fine-earth factor. Ki uses the independent arithmetic of API 1’s interrill equation. [Contact replay](boundaries.py) uses restriction records only, with donor mineral top aligned to zero and no knowledge of the missing organic thickness. These are separate numerical diagnostics. They are not proposed YAML or API behavior.

### Replay

Use the [RS0 environment and raw extraction](../rs0/README.md#source-and-replay) at d018e614. Keep the source GeoPackage read-only. The [extra fields](../rs0/extract.py) are sieveno10_r and sandvf_r. The [pinned native library](https://github.com/wepp-in-the-woods/wepppyo3/tree/9a3b669cb6fda8afb36c900f1d3eba4262f4236c/forest_soils) uses rosetta-ptf 0.1.0. Its tested Linux binary SHA-256 was `3d247520242bdbdca732cf7631e16773d53b86d58b248ffcb9643ad7b9c8e1bc`. Use descending share and cumulative bottom order as in WEPPpy 74df7e3d8, adding COKEY and CHKEY only as deterministic replay tie breaks.

```sh
set -eu
P=docs/work-packages/20261229_rock_soil_builder
J="$P/rs1"
DB=/workdir/soil-data-access/data/national/extracted/All_SSURGO_10_01_2026.gpkg
RS0=/workdir/scratch/rs0.GKwkan4y
Y=$(mktemp -d /workdir/scratch/rs1.XXXXXXXX)
O=/workdir/wepppyo3-rosetta
test "$(git -C "$O" rev-parse HEAD)" = 9a3b669cb6fda8afb36c900f1d3eba4262f4236c
(cd "$O" && cargo build --locked -p forest_soils --release --features extension-module)
PYTHONPATH="$P/rs0" .venv/bin/python -B - "$DB" "$Y" <<'PY'
import extract, sqlite3, sys
from pathlib import Path
db = sqlite3.connect(Path(sys.argv[1]).as_uri() + '?mode=ro', uri=True)
extract.extract(db, Path(sys.argv[2]), 'chorizon', 'chkey sandvf_r sieveno10_r')
PY
bash "$J/run.sh" "$RS0" "$Y" "$Y/results" "$O/target/release/libforest_soils.so" "$DB"
diff -qr "$J/results" "$Y/results"
.venv/bin/python -B "$J/report.py" "$Y/results" "$Y/study.html"
cmp "$J/study.html" "$Y/study.html"
(cd "$J" && sha256sum -c published.sha256)
```

The [runner](run.sh) writes [keyed profiles](prepare.py), [donor identities](match.py) and intermediate predictions in scratch. Original scratch is `/workdir/scratch/rs1.gYTL9r1s`. [Independent checks](verify.py) reconstructed seven profiles from SQLite, reconciled all partitions and the R0 exposure, checked native hydraulic boundaries and five error aggregates. A fresh reduction including verification took 53.44 s elapsed, 155.74 CPU s and 4.14 GiB peak RSS, excluding extraction and presentation. All 21 CSV outputs and the [generated report](report.py) reproduced byte for byte. No API revision, scientific adoption or production change was made.
