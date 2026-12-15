# Topanga fire study replay

**Both models completed the burned and undisturbed watersheds.** Each
scenario ran all 140 hillslopes independently in each model, routed all
61 channels and produced 16,437 daily outlet records from 1980 through
2024. No hillslope substitutions or model changes were needed.

## Outlet results

| Scenario | 2020 depth in both models (mm) | 45-year Forest volume (m³) | Rust volume (m³) | Forest sediment (kg) | Rust sediment (kg) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Burned | 246.25 | 92,443,180.00 | 92,443,175.21 | 54,215,732.14 | 54,215,781.67 |
| Undisturbed | 153.08 | 66,516,622.48 | 66,516,621.31 | 18,648,938.16 | 18,648,955.61 |

Both models reached their largest peaks on 3 January 1995. The burned
peak was 130.087 m³/s and the undisturbed peak was 84.829 m³/s.
[Totals](totals.csv) include annual 2020 results and full histories.
[Daily differences](outlet.csv) are Rust minus Forest. The largest
absolute differences across the independent runs were 1.20146 m³ in
daily volume, 0.00009 m³/s in peak flow and 1.94033 kg in sediment.
Forest EBE prints 0.01 m³, 0.00001 m³/s and 0.01 kg. All its daily
volumes matched the channel balance at outlet element 201, channel 61.

The August WEPPpy investigation reported 245.28 and 150.57 mm in 2020.
The archived daily outlet volumes sum to 1,282,826.48 and 787,484.45 m³.
Dividing by summed hillslope WAT area (5,230,081.71 m²) and converting
to mm reproduces those depths. The new runs use 5,230,081.68 m² from
the corresponding WAT files. Both current models exceed the archived
depths by about 0.97 and 2.52 mm respectively. This comparison tests
execution and agreement between current models. It does not establish
a cause for the change since the historical runs or validate against a gauge.

## Checks

- [Hillslope passes](boundary.csv) match 2,301,180 rows per scenario by
  hill, receiving element, calendar year and Julian day. HBP volumes
  use increments of 10⁻⁹ m³ with upstream single precision. Sediment
  uses the five particle concentrations and event volume. The largest
  daily surface runoff difference was 0.00928 m³ on P93, 2005 day 11.
- In the `shared` comparison Rust routed Forest passes. The largest
  daily volume gap persisted on 29 December 2003 in the undisturbed
  case. Both routers started the final reach with zero printed storage.
  Its inflow was 9.75 m³ in Forest and 8.51 m³ in Rust, its loss was
  6.23 m³ in both and its outflow was 3.31 versus 2.11 m³. If closer
  low-flow agreement is required, trace the upstream reaches feeding
  201 on this date using the shared inputs.
- Rust direct interchange wrote 20 nonempty Parquet tables per scenario.
  All 280 HBP files matched the individual Rust runs byte for byte.
  The outlet Parquet dates, IDs, volumes, peaks and sediment matched
  the Rust CSV after reading each quantity at its production precision.
## Hill 106 peak-flow anomaly on 15 February 1986

**The two extreme peaks in `wepp_260803` had disappeared by
`wepp_261010`.** Current Forest and Rust agree to three decimal places
on all three peaks. Each model ran the same three management cases from
January 1980 through December 2024 with the original climate. The October
seed ensemble was outside this replay.

| Hill 106 case | 260803 (mm/h) | 261010 (mm/h) | Current Forest (mm/h) | Rust (mm/h) |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 3.563 | 2.998 | 2.980 | 2.980 |
| Dense canopy | 294.416 | 3.172 | 3.126 | 3.126 |
| Lower ground cover | 312.292 | 2.440 | 2.422 | 2.422 |

In the [two archived releases](historical.csv), daily runoff was
43.466, 44.053 and 43.408 mm respectively at ELEMENT precision.
The largest difference in WAT was 0.00003 mm. Despite nearly identical
runoff depths, sediment delivery that day fell from 1.229 to 0.000 kg/m
under dense canopy and from 1.625 to 0.000 kg/m under lower ground
cover. Baseline delivery rose from 0.000 to 0.011 kg/m.

This supports a defect in the historical peak calculation. The
[261010 release notes](https://github.com/wepp-in-the-woods/wepp-forest/blob/23918d27f54dde8e45ee55b244080f1091fec517/docs/release-notes/wepp_261010/overview.tex)
describe a change that computes a rainfall-only peak and adds the
maximum hourly return flow. The release comparison is consistent with
that mechanism. Several changes shipped together, so the replay cannot
attribute the reduction to one patch.

The [current event results](feb1986.csv) and [full histories](hill106.csv)
also cover two archived WEPPcloud decks. Across all five cases, the
largest daily peak difference between current Forest and Rust was
0.00051 mm/h. Forest ELEMENT prints peaks to 0.001 mm/h and sediment
delivery to 0.001 kg/m.

## Inputs and reproduction

The source is the corrected no-restriction comparison in WEPPpy
`docs/investigations/2026-08-07-topanga-2025-fire-peak-flow-analysis/README.md`
at `32d8efa320e54a017a879e7b6a1c09d670e8b478`. The project is
`hand-to-mouth-drought` and its Omni `undisturbed` scenario.
All 141 climate files match between scenarios. Each has 133 V9002
and seven V7778 hillslopes, one OFE per hill, restrictive layer off,
PMET Kcb 1.20 on 133 and 0.95 on seven, hourly balance, MC4 routing
at 600 seconds and no impoundments. Soil horizons, management, climate,
groundwater and snow controls were copied unchanged.

Rust `161b99d6aea6e416b67a214f373d138c37a0a8e3` and Forest
`23918d27f54dde8e45ee55b244080f1091fec517` used HBP 2.1.
The Forest build uses WEPP-WQ `f2a99bf7906db066763f27a8f0bbb65ce84750c3`
for HBP support with chemistry inactive. The [runner](replay.py)
converts legacy PASS paths and watershed prompts in scratch copies.
Each source checksum list covers 715 files excluding old error logs.
The SHA-256 digests of those lists are
`1902d77f96523f421e4b1461a212ae9d16a45747b47c6d3280a8179e71738671`
for burned and
`c62c1fb80b0f1d09e2285983dc859cfbb75ba1470a2333bc2551fd38d1c4ec06`
for undisturbed.

The [historical replay](historical.py) checks each archived executable
against its SHA-256 before running the three cases. WEPPpy's binary
sidecars identify Forest `f24c957e3633898e0fd4cbbea5ae08c781f29dba`
for 260803 and `7471bb5e981d14d0b8c1cdb88a16af305aed1b67` for 261010.

From the Rust checkout with sibling Forest and WEPP-WQ repositories,
use a fresh workspace and Python with NumPy, pandas and PyArrow.

```sh
set -eu
pkg=docs/work-packages/20261214_topanga
work=$(mktemp -d /home/workdir/topanga.XXXXXXXX)
export TMPDIR="$work"
project=/wc1/runs/ha/hand-to-mouth-drought
study=/workdir/wepppy/docs/investigations/2026-08-07-topanga-2025-fire-peak-flow-analysis
py=/workdir/wepppy/.venv/bin/python
cargo build --release --locked
git -C ../wepp-forest worktree add --detach "$work/forest" 23918d27f
bash "$work/forest/tools/build_wepp_wq_pair.sh" ../WEPP-WQ "$work/bin"
"$py" -B "$pkg/replay.py" "$project" "$work"
"$py" -B "$pkg/hill106.py" "$study" "$work"
"$py" -B "$pkg/historical.py" /workdir/wepppy/wepp_runner/bin "$work"
"$py" -B "$pkg/compare.py" "$work"
"$py" -B "$pkg/interchange.py" "$work"
```
