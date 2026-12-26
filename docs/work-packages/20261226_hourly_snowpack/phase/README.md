# Rain bias in legacy precipitation partitioning

26 December 2026 · Forest Rust `fcbacfc9` · cligen-rs `b63800b` · 2021–2025

[Interactive report](phase.html) · [Wet-hour evidence](wet.csv) · [Confusion matrices](counts.csv) · [Snowpack package](../package.md) · [Watershed comparison](../n5/README.md)

## What the observations show

Legacy RST called rain too often in this sample. At −1.5 °C it predicted snow in only 451 events when the airports reported snow in 845. It missed 396 snow events and called just two rain events snow. Hourly Harder–Pomeroy (H–P) increased the snow hit count by 291 at a cost of 42 additional false snow alarms. The rain-heavy sample at Medford makes the risk of judging by accuracy particularly clear. RST classified 336 of 356 events correctly there while missing all 20 snow events.

With Forest smoothed air and station daily mean dew point, the fully labeled event sample gives the following counts. Snow is the positive class.

| Rule | Snow hits | Missed snow | False snow | Rain hits | Snow recall | Snow precision | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| H–P, zero offset | 740 | 105 | 44 | 1,229 | 87.6% | 94.4% | 93.0% |
| RST 0 °C, default | 568 | 277 | 10 | 1,263 | 67.2% | 98.3% | 86.4% |
| RST −1.5 °C, Blackwood | 449 | 396 | 2 | 1,271 | 53.1% | 99.6% | 81.2% |
| RST −2 °C, Cedar | 409 | 436 | 1 | 1,272 | 48.4% | 99.8% | 79.4% |

The [earlier six-airport study](../../20261225_climate_v2/hourly/README.md) used H4 humidity. The report includes that comparison alongside the daily scalar dew point used here to approximate the **form** of the N5 daily climate inputs. Airport observations supply the daily means and extrema. No basin climate file enters this classification exercise.

## Where the rules disagree

Among 3,969 labeled wet hours with measured air from −3 through +5 °C, observers reported snow 2,173 times. Air exceeded freezing in 991 of those hours. With reconstructed air and daily dew point, H–P detected 1,551 snow hours overall, compared with 448 for RST at −1.5 °C. Of the 991 above freezing, RST detected 31 because the reconstructed air could be colder than the report. With measured air, RST at or below zero necessarily misses all 991.

H–P incorrectly called 237 of 1,796 reported rain hours snow. Substituting measured hourly air and dew point corrected 221, retained 16 and introduced eight new errors. That leaves 24 false alarms, a net decrease of 89.9%. Snow hits rose from 1,551 to 1,776. The substitution changes two inputs together. It cannot attribute the difference to humidity alone. Changing only the humidity reconstruction to H4 gave 1,562 snow hits and 258 false alarms.

## What this means at the outlet

The [frozen distributed runs](../n5/README.md#what-changed-at-the-gauge) show why phase, storage and flow need separate checks. At Cedar, legacy validation daily KGE was 0.771 versus 0.746 for the combined candidate. A rain bias could deliver water early enough to offset excessive retention or delayed runoff. The airport results establish a classification bias at those stations. Cedar lacks the local phase and snow storage observations needed to demonstrate that compensation.

At Blackwood, H–P alone came closest to the April ASO storage measurement but had the lowest daily KGE of the four treatments. With H–P fixed, changing packs reduced simulated SWE on the common April footprint from 270.8 to 59.9 mm against 291.1 mm observed. That is direct evidence that pack choice materially affects the apparent benefit of a phase change. See the [survey comparison](../n5/README.md#what-the-snow-observations-distinguish) and [legacy numerical sensitivity](../n5/precision.md).

**Hold for operator review.** Keep the production defaults, S12 controls and phase offset fixed. A separate melt investigation could distinguish the snow available before each storm from energy delivered during it, then check release timing and event volume. No new melt experiment, calibration, sediment evaluation or adoption is part of this study.

## Sample and scoring

- Use the archived [Iowa Environmental Mesonet routine ASOS observations](../../20261225_climate_v2/humidity/README.md#methods-and-limits) for Lake Tahoe, Reno, Medford, Bozeman, Salt Lake City and Burlington. The archive contains 2015–2025 reports. Use the [2021–2025 eligibility mask and daily climates](../../20261225_climate_v2/hourly/README.md#comparison-design). Select the last valid temperature and dew point pair in each UTC hour. Require complete local standard days, valid RH endpoints and complete neighboring temperatures. Score only positive measured hourly precipitation. Exclude traces.
- Use the shared [weather code classifier](../../20261225_climate_v2/humidity/evaluate.py). Accept one explicit rain or snow code, allowing intensity, showers and thunder. Keep mixed, missing and ambiguous hours as unknown to preserve spell membership. Of 11,654 eligible wet hours, 9,201 have labels. Each hour has equal weight, independent of water amount.
- An event is a maximal run of consecutive eligible wet UTC hours at a station. Gaps end runs, including gaps from exclusions. These are wet spells, which can split one meteorological storm. Score snow if any scored hour in the spell reports snow. Apply that test separately to each prediction. Timing may differ within a correct event.
- Of 4,216 spells, 2,118 have a label for every hour. Requiring full coverage can favor short or unambiguous events. A sensitivity includes 3,275 spells with at least one label, scoring only labeled hours. Snow recall then changes to 83.8% for H–P and 48.1% for −1.5 °C RST. The hourly samples use all labeled hours or the inclusive observed transition range, regardless of event eligibility.
- Use [Forest phase calculations](../../../../src/continuous/phase.rs) with zero offset. Mark H–P snow at a fraction ≥0.5 and RST snow at air temperature ≤ threshold. Fractional mass partitioning remains unchanged in Forest. Evaluate reported wet hours directly without storm timing generation or winter activation. RST uses the same air as H–P. H4 uses station-derived daily humidity endpoints. The measured case replaces both air and dew point.
- In the counts file, TP and FN partition observed snow, FP and TN partition observed rain. Recall is TP / (TP + FN), precision is TP / (TP + FP) and accuracy is (TP + TN) / total. The report uses a dash for an undefined ratio. Pool individual records across airports. Temperatures and phase reports can share instrument or reporting constraints. The stations informed previous reconstruction experiments. These descriptive results cannot establish independent predictive performance, snowfall mass or a watershed-specific optimal threshold.

## Reproduction

From the repository root, use the [project Python environment](../../../python.md). The checked-in CSV is sufficient to regenerate the figures and every matrix offline. [Report generation](report.py) checks all six daily H4 site counts and both earlier RST hit totals against the [independent archived table](../../20261225_climate_v2/hourly/airports.csv).

```sh
p=docs/work-packages/20261226_hourly_snowpack/phase
.venv/bin/python -B "$p/report.py"
git diff --exit-code -- "$p/counts.csv" "$p/phase.html"
```

For the optional source replay, follow the [original airport preparation](../../20261225_climate_v2/hourly/README.md) with the pinned producer. Set `cache` to the six-site observation cache with the shared preparation files and `paired` to the directory containing `TVL/daily.cli.parquet` and its peers. The loader checks the archived ASOS and hourly donor hashes. The donor and PRISM data are dependencies of the shared preparation only. Neither supplies the weather scored here. [Preparation](prepare.py) verifies the six daily climate SHA-256 values before reading them with the production adapter, and calls the [scalar probe](partition.rs) for the other two input combinations.

```sh
set -eu
v=docs/work-packages/20261225_climate_v2/hourly
work=$(mktemp -d)
bash "$v/build.sh" "$work"
cp "$p/partition.rs" "$work/"
rustc --edition=2024 -O "$work/partition.rs" -o "$work/partition"
.venv/bin/python -B "$p/prepare.py" "$cache" "$paired" "$work"
cmp "$p/wet.csv" "$work/wet.csv"
```

The [browser check](browser.py) compares the displayed matrices to the counts file and exercises filters, record inspection and CSV downloads. After serving the [Pages preview](../../20261223_pages_viewer/package.md#local-verification), run the following command.

```sh
uv run --offline --no-project --with playwright python -B "$p/browser.py" \
  "http://127.0.0.1:8000/wepp-forest-rs/${p#docs/}/phase.html"
```
