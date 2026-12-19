"""Check draft examples only. No model execution or release publication."""
import csv
from decimal import Decimal
import json
from pathlib import Path
import re
import sys
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from release_sidecars import write_pair  # noqa: E402

SPEC = (ROOT / "docs/requirements/pollutants.md").read_text()


def examples(language):
    return re.findall(r"```" + language + r"\n(.*?)\n```", SPEC, re.DOTALL)


def sample(report):
    section = SPEC.split(f"### pollutant.{report}.parquet")[1].split("\n##")[0]
    columns = re.findall(r"^\| `(\w+)` \|", section, re.MULTILINE)
    with (HERE / f"{report}.csv").open(newline="") as source:
        reader = csv.DictReader(source)
        assert reader.fieldnames == columns
        rows = [{k: v if k == "constituent_id" else Decimal(v) if v else None
                 for k, v in row.items()} for row in reader]
    for row in rows:
        assert row["wepp_id"] == 2 and row["constituent_id"] == "TP"
        assert row["total_kg"] == row["dissolved_kg"] + row["particulate_kg"]
    return rows


def check_reports():
    run, panel = [tomllib.loads(block, parse_float=Decimal) for block in examples("toml")]
    assert run["inputs"]["pollutants"] == "forest.pollutants.toml"
    hills = {entry["id"]: entry for entry in panel["constituent"]}
    assert hills.keys() == {"TP", "NO3_N"}
    annual = sample("channel")
    daily = sample("outlet")
    assert [r["year"] for r in annual] == [2025, 2026]
    assert [(r["year"], r["julian"]) for r in daily] == [(2025, 364), (2025, 365), (2026, 1), (2026, 2)]
    for day in daily:
        assert day["water_year"] == 2026
        volume = day["discharge_m3"]
        for phase in ("dissolved", "total"):
            concentration = day[f"{phase}_mg_l"]
            if volume:
                assert float(concentration) == float(1000 * day[f"{phase}_kg"] / volume)
            else:
                assert concentration is None and day[f"{phase}_kg"] == 0
    for year in annual:
        days = [r for r in daily if r["year"] == year["year"]]
        for field in ("discharge_m3", "dissolved_kg", "particulate_kg", "total_kg"):
            assert year[field] == sum(r[field] for r in days)

    # Development checks keep the separate carrier and pollutant balances.
    tp = hills["TP"]
    dissolved = (1000 * tp["surface_mg_l"] + 500 * tp["lateral_mg_l"]
                 + 200 * tp["baseflow_mg_l"]) / 1000
    # 100 m³ of clean runoff brings the mixed volume to 1,800 m³.
    lost = stored = dissolved * 300 / 1800
    assert annual[0]["dissolved_kg"] + lost + stored == dissolved
    assert annual[1]["dissolved_kg"] == stored

    # Only hillslope sediment carries P, including after a bed visit.
    hill_c = tp["sediment_mg_kg"] / 1_000_000
    opening = 0
    for row, deposited, released in zip(annual, (350, 0), (100, 100), strict=True):
        ending = opening + deposited - released
        assert row["hillslope_sediment_end_kg"] == ending
        assert row["hillslope_sediment_change_kg"] == ending - opening
        opening = ending
    # Of 100 kg eroded from the channel, 40 kg remains in the bed both years.
    mixed_day = daily[1]
    assert mixed_day["sediment_kg"] == 450 + 60
    assert mixed_day["particulate_kg"] == 450 * hill_c
    assert annual[0]["particulate_kg"] == 750 * hill_c
    assert annual[1]["particulate_kg"] == 100 * hill_c
    assert sum(d["sediment_kg"] for d in daily) + opening + 40 == 1100
    retained = opening * hill_c
    supplied = dissolved + 1000 * hill_c
    assert sum(r["total_kg"] for r in annual) + lost + retained == supplied


def check_sidecars(directory):
    # A stub exercises the actual packaging path with the draft feature subset.
    # The HBP revision remains open, so this cannot qualify an executable.
    features = json.loads(examples("json")[0])
    assert features["pollutants_supported"] is True
    assert features["phosphorus_txt_supported"] is False
    assert type(features["pollutants_version"]) is int and features["pollutants_version"] == 1
    features.update(run_file_format="toml", run_file_version=1, run_file_schemas={
        role: f"wepp-forest-{role}-runfile-v1" for role in ("watershed", "hillslope")
    })
    for suffix in ("", "_hill"):
        stub = directory / ("wepp_forest_rs_261219" + suffix)
        stub.write_text('#!/bin/sh\ntest "$*" = "capabilities --json" || exit 1\n'
                        + "cat <<'JSON'\n" + json.dumps(features) + "\nJSON\n")
        stub.chmod(0o700)
    paths = write_pair(directory, "261219", "a" * 40, "fixture", "2026-12-19T00:00:00Z", candidate=True)
    pair = [json.loads(path.read_text()) for path in paths]
    assert {role["binary_role"] for role in pair} == {"hillslope", "watershed"}
    assert all(role["features"] == features for role in pair)


if __name__ == "__main__":
    check_reports()
    with tempfile.TemporaryDirectory() as directory:
        check_sidecars(Path(directory))
    print("Draft examples passed: annual sediment, daily outlet, mass balances and stub sidecars.")
