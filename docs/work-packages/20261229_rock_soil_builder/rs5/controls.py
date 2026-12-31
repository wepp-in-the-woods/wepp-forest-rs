"""Rehash paired jobs in the restored projects and check the previous release."""

import hashlib
import json
import subprocess
import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
from audit import digest, read

HERE = Path(__file__).resolve().parent
R10 = HERE.parents[1] / "20261229_rock_outcrop/r10/results.json"


def check(folder, summary, kind):
    directory = folder / "forest-inputs" / summary["generation"]
    assert digest(directory / "receipt.json") == summary["generation"]
    record = read(directory / "receipt.json")
    model = directory / "model" / record["model"]
    pins = record["admission"]["inventory"]
    assert pins["builder_sha"] == digest(root / "forest_soils.so")
    assert pins["catalog"] == read(root / "survey.json")["catalog"]
    for k, v in reference["inventory"].items():
        if k not in ("catalog", "builder_sha"):
            assert v == pins[k]
    for key, foldername in [
        ("outputs", "output"),
        ("passes", "passes"),
        ("staged", "runs"),
        ("soils", "soils"),
    ]:
        for name, sha in record[key].items():
            assert (
                digest((directory if key == "soils" else model) / foldername / name)
                == sha
            )
    rows = summary["ofes"]
    assert pd.read_parquet(directory / "soils/soils.parquet").to_dict("records") == rows
    gauge = pd.read_parquet(model / "output/interchange/gauge_groundwater.parquet")
    assert len(gauge) == summary["days"] == 731
    assert abs(gauge.sediment_kg.sum() - summary["sediment_kg"]) < 1e-9
    assert abs(gauge.gauge_m3.sum() - summary["gauge_m3"]) < 1e-8
    assert (
        gauge.basin_residual_m3.abs().max()
        == summary["max_abs_daily_basin_residual_m3"]
    )
    flux = pd.read_csv(
        BytesIO(subprocess.check_output([root / "flux", "1", model / "passes/H1.hbp"])),
        header=None,
    )
    if rows[0]["mukey"] == "69576":
        assert (flux[[4, 5, 6, 7, 8]] == 0).all().all()
    return dict(
        case=kind,
        choice=record["admission"]["selection"]["observed_reconstruction"],
        ofes=len(rows),
        landuse="/".join(x["landuse"] for x in rows),
        soil=record["soils"]["p1.soil.yaml"],
        hbp=record["passes"]["H1.hbp"],
        climate=record["weather"]["center"]["climate_sha256"],
        output=hashlib.sha256(
            json.dumps(
                record["outputs"], sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest(),
        gauge_sha256=digest(model / "output/interchange/gauge_groundwater.parquet"),
        hill_sediment_kg=flux[6].sum(),
        **{
            k: summary[k]
            for k in ["gauge_m3", "sediment_kg", "max_abs_daily_basin_residual_m3"]
        },
    )


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:])
    reference = read(R10)
    (jobs,) = (root / "finaltmp").glob("wt-*/test_recipe0")
    paired = root / "finalresults"
    rows = []
    air = iter(read(paired / "retrieved.json"))
    for i, (ref, summary) in enumerate(
        zip(reference["projects"], read(paired / "r10.json"), strict=True)
    ):
        cases = [(ref, summary, "fixture")]
        if ref["choice"] == "hourly":
            cases.append(
                (dict(ref["era5_land"], soil=ref["soil"]), next(air), "ERA5-Land")
            )
        for old, s, kind in cases:
            result = check(jobs / f"r10-forest-{i}", s, ref["provider"] + " " + kind)
            for k in ("climate", "soil", "hbp", "output", "gauge_sha256"):
                assert result[k] == old[k], (k, result[k], old[k])
            rows.append(result)
    for i, choice in enumerate(["daily", "hourly"]):
        for summary in read(paired / f"cases-{choice}.json"):
            rows.append(
                check(jobs / f"r10-copy-{i}", summary, summary["ofes"][0]["mukey"])
            )
    (wd,) = (root / "cold").glob("wt-*/test_recipe0/r10-copy-0")
    for s, name in zip(
        read(root / "regional-paired.json"), ["CE793", "BL434"], strict=True
    ):
        rows.append(check(wd, s, name))
    pd.DataFrame(rows).to_csv(out / "controls.csv", index=False)
