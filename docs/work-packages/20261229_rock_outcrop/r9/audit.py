"""Read only R9 committed fixture results and the isolated pytest workspace."""

from datetime import date, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import tomllib

import pyarrow.parquet as pq


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def check(work, results):
    assert len(results) == 12
    rows = []
    seen = set()
    days = [date(2019, 1, 1) + timedelta(days=i) for i in range(731)]
    for i, expected in enumerate(results):
        identity = tuple(expected[k] for k in ["provider", "distributed", "choice"])
        assert identity not in seen
        seen.add(identity)
        # Test 12 also publishes a later generation and damages a file on purpose.
        root = work / f"run_{i}" / "forest-inputs"
        candidates = []
        for path in root.glob("*/receipt.json"):
            info = json.loads(path.read_bytes())
            if info["admission"]["parent"] is None:
                candidates.append((path, info))
        ((path, info),) = candidates
        assert path.parent.name == sha(path)
        result = path.parent / "model" / info["model"]
        for directory, key in [
            ("runs", "staged"),
            ("passes", "passes"),
            ("output", "outputs"),
        ]:
            for name, digest in info[key].items():
                assert sha(result / directory / name) == digest
        assert sha(result / "passes/H1.hbp") == expected["hbp"]
        assert sha(result / "runs/p1.soil.yaml") == expected["soil"]
        assert sha(result / "runs/center.cli.parquet") == expected["climate"]
        raw = json.loads((path.parent / "soils/p1.base.yaml").read_bytes())
        effective = json.loads((result / "runs/p1.soil.yaml").read_bytes())
        spec = effective["ofes"][0].pop("specialization")
        assert spec["land_use"] == "forest" and spec["surface_ksat_mm_h"] == 50
        assert raw == effective and raw["ofes"][0]["rock_area_fraction"] == 0.05
        for stem in ("p1", "pw0"):
            deck = tomllib.loads((result / "runs" / f"{stem}.run.toml").read_text())
            name = "hill" if stem == "p1" and expected["distributed"] else "center"
            assert deck["inputs"]["climate"] == name + ".cli.parquet"
            if stem == "p1":
                assert deck["inputs"]["soil"] == "p1.soil.yaml"
        tab = pq.read_table(result / "output/interchange/gauge_groundwater.parquet")
        assert tab["date"].to_pylist() == days
        assert tab["gauge_m3"].equals(tab["routed_m3"])
        for key in ("gauge_m3", "sediment_kg"):
            assert math.isclose(
                math.fsum(tab[key].to_pylist()), expected[key], rel_tol=1e-12
            )
        residual = tab["basin_residual_m3"].to_pylist()
        rows.append(
            dict(
                **expected,
                max_abs_daily_basin_residual_m3=max(map(abs, residual)),
                total_basin_residual_m3=math.fsum(residual),
                wet_dates=sum(
                    v > 0
                    for v in pq.read_table(result / "runs/center.cli.parquet")[
                        "precip_mm"
                    ].to_pylist()
                ),
            )
        )
    assert len({r["soil"] for r in rows}) == 1
    return rows


if __name__ == "__main__":
    data = check(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()))
    print(json.dumps(data, indent=2, allow_nan=False))
