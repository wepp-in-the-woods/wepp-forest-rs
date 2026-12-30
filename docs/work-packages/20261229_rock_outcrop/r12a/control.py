"""Isolate the sediment failure without changing a hydraulic or class constraint."""

import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "r12"))
from hills import sha

x = Path(os.environ["X"])

prev = Path(os.environ["PREV"])
source = x / "failed" / "24"
target = x / "C" / "24"
alt = x / "shear" / "24"
name = "p24.soil.yaml"


def settings(all_fields):
    a = json.loads((source / name).read_text())
    b = json.loads((prev / "F" / "24" / name).read_text())
    for m, f in zip(a["ofes"], b["ofes"], strict=True):
        fields = ["critical_shear_pa"]
        if all_fields:
            fields.append("rill_erodibility_s_m")
        for key in fields:
            m["specialization"][key] = f["specialization"][key]
    return a


def check():
    record = {}
    for d in [target, alt]:
        assert json.loads((d / name).read_text()) == settings(d == target)
        assert (d / "ok").read_text().strip() == sha(d / "pass.hbp")
        record[d.parent.name] = sha(d / name)
    for f in ["H.wat.parquet", "H.peak.parquet", "H.soil.parquet"]:
        pair = [sha(d / "output/interchange" / f) for d in [target, alt]]
        assert pair[0] == pair[1], (f, pair)
        record[f] = pair[0]
    a, b = [
        pq.read_table(d / "output/interchange/H24.recharge.parquet")
        for d in [target, alt]
    ]
    assert len(a) == len(b) == 8766
    assert [k for k in a.column_names if not a[k].equals(b[k])] == [
        "sediment_kg",
        "class_kg",
    ]
    assert sha(target / "pass.hbp") != sha(alt / "pass.hbp")
    return record


if __name__ == "__main__":
    from paired import launch

    assert __debug__
    assert "ENRICH class supply deficit" in (target / "log").read_text()
    source.parent.mkdir()
    target.rename(source)
    for d in [target, alt]:
        shutil.copytree(
            source, d, ignore=shutil.ignore_patterns("output", "time", "log")
        )
        (d / name).write_text(json.dumps(settings(d == target), sort_keys=True))
    with ThreadPoolExecutor(2) as pool:
        assert not any(pool.map(launch, [("C", 24), ("shear", 24)]))
    print(check())
