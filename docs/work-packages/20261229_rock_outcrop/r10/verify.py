"""Independently compare projects initialized by Builder to the R9 controls."""

import json
import math
import sys
import tomllib
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

import pyarrow.parquet as pq


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check_model(root, summary, climate, soil, inventory):
    token = summary["generation"]
    job = root / token
    assert token == digest(job / "receipt.json")
    receipt = read(job / "receipt.json")
    assert inventory == receipt["admission"]["inventory"]
    model = job / "model" / receipt["model"]
    assert climate == summary["series"]["center"]["climate_sha256"]
    assert pq.read_table(job / "soils/soils.parquet").to_pylist() == summary["ofes"]
    (ofe,) = summary["ofes"]
    assert str(ofe["mukey"]) == "61857" and ofe["rock_area_fraction"] == 0.05
    assert str(ofe["landuse"]) == "42" and ofe["authority"] == "landcover"
    assert ofe["mapping_sha256"] == inventory["mapping_sha"]
    assert ofe["soil_sha256"] == soil
    assert ofe["evidence_sha256"] == digest(job / "soils/p1.base.evidence.json")
    assert ofe["base_sha256"] == digest(job / "soils/p1.base.yaml")
    for name in ["p1", "pw0"]:
        deck = tomllib.loads((model / f"runs/{name}.run.toml").read_text())["inputs"]
        assert digest(model / "runs" / deck["climate"]) == climate
        if name == "p1":
            assert digest(model / "runs" / deck["soil"]) == soil
    outputs = {name: digest(model / "output" / name) for name in receipt["outputs"]}
    canonical = json.dumps(outputs, sort_keys=True, separators=(",", ":")).encode()
    path = model / "output/interchange/gauge_groundwater.parquet"
    gauge = pq.read_table(path)
    assert len(gauge) == summary["days"] == 731
    assert gauge["date"].to_pylist() == [
        date(2019, 1, 1) + timedelta(days=i) for i in range(731)
    ]
    assert gauge["gauge_m3"].equals(gauge["routed_m3"])
    result = {
        "climate": climate,
        "hbp": digest(model / "passes/H1.hbp"),
        "output": sha256(canonical).hexdigest(),
        "gauge_sha256": digest(path),
    }
    for key in ["gauge_m3", "sediment_kg"]:
        result[key] = math.fsum(gauge[key].to_pylist())
        assert math.isclose(result[key], summary[key], rel_tol=1e-12)
    result["max_abs_daily_basin_residual_m3"] = summary[
        "max_abs_daily_basin_residual_m3"
    ]
    assert result["max_abs_daily_basin_residual_m3"] == max(
        map(abs, gauge["basin_residual_m3"].to_pylist())
    )
    return result


def compare(base, exported, retrieved, archive):
    controls = {
        (r["provider"], r["choice"]): r
        for r in read(Path(__file__).resolve().parents[1] / "r9/results.json")
        if not r["distributed"]
    }
    donors = read(Path(__file__).resolve().parents[1] / "r9/full_air.json")
    air = dict(zip(("gridMET", "Daymet", "PRISM"), retrieved, strict=True))
    rows = []
    inventory = revision = None
    assert len(exported) == len(controls) == 6
    for i, summary in enumerate(exported):
        wd = base / f"r10-forest-{i}"
        cfg = wd / "config.cfg"
        manifest = read(wd / "config-manifest.json")
        assert manifest["config"]["sha256"] == digest(cfg)
        sel = manifest["selections"]
        assert sel["preset"] == "disturbed-oss"
        provider, choice = sel["provider"], sel["observed_reconstruction"]
        ref = controls.pop((provider, choice))
        root = wd / "forest-inputs"
        token = summary["generation"]
        if inventory is None:
            inventory = read(root / token / "receipt.json")["admission"]["inventory"]
            revision = sel["revision"]
        assert revision == sel["revision"]
        assert summary["selection"]["observed_reconstruction"] == choice
        assert summary["series"]["center"]["schema"] == (2 if choice == "daily" else 3)
        row = {
            "provider": provider,
            "choice": choice,
            "config_sha256": digest(cfg),
            "soil": ref["soil"],
        }
        original = check_model(root, summary, ref["climate"], ref["soil"], inventory)
        row.update(original)
        for key in ["gauge_m3", "sediment_kg"]:
            assert math.isclose(row[key], ref[key], rel_tol=1e-12)
        assert row["hbp"] == ref["hbp"] and row["output"] == ref["output"]
        if provider == "gridMET":
            fork = base / f"r10-copy-{i}"
            copy_root = fork / "forest-inputs"
            assert digest(fork / "config.cfg") == digest(cfg)
            copy_id = read(copy_root / "current")
            assert token != copy_id
            assert (
                check_model(
                    copy_root,
                    dict(summary, generation=copy_id),
                    ref["climate"],
                    ref["soil"],
                    inventory,
                )
                == original
            )
        if choice == "hourly":
            extra = air.pop(provider)
            token = extra["generation"]
            key = "prism800m" if provider == "PRISM" else provider.lower()
            donor = donors[key]
            baseline = archive / key / "hourly/job"
            trial = root / token / "weather/center"
            assert digest(baseline / "site.cli.parquet") == donor["hourly_sha256"]
            for name in ["inp.yaml", "station.par"]:
                assert digest(trial / name) == digest(baseline / name)
            for name in ["daily.prn.parquet", "hourly.parquet", "site.cli.parquet"]:
                a, b = [pq.read_table(p / name) for p in [trial, baseline]]
                if name == "site.cli.parquet":
                    # The run identity records byte-level hashes of the inputs.
                    a, b = a.drop(["run_id"]), b.drop(["run_id"])
                assert a.equals(b), (provider, name)
            assert donor["hours"] == 17544
            assert len(pq.read_table(trial / "hourly.parquet")) == donor["hours"]
            assert read(root / token / "source/donors.json")["requests"] == 0
            row["era5_land"] = check_model(
                root, extra, digest(trial / "site.cli.parquet"), ref["soil"], inventory
            )
        assert read(root / "current") == token
        rows.append(row)
    assert not air and not controls
    return {"recipe_revision": revision, "inventory": inventory, "projects": rows}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to check the output")
    print(
        json.dumps(
            compare(
                Path(sys.argv[1]),
                read(Path(sys.argv[2])),
                read(Path(sys.argv[3])),
                Path(sys.argv[4]),
            ),
            indent=2,
        )
    )
