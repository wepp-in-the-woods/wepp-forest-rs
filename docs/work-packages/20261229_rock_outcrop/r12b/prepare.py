"""Use the exact area-weighted mean of the mapped lower boundary on every OFE."""

import csv
import json
import math
import os
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "r12a"))
import stage

mapped = Path(os.environ["MAP"])


def prepare():
    stage.stage()
    with (here.parent / "r12a/results/hills.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 864
    areas = {r["hill"]: float(r["area_m2"]) for r in rows}
    ks = {}
    for i in areas:
        path = stage.out / "C" / i / f"p{i}.soil.yaml"
        doc = json.loads(path.read_bytes())
        values = {
            o["mineral"]["bottom_boundary"]["conductivity_mm_h"] for o in doc["ofes"]
        }
        assert len(values) == 1
        ks[i] = values.pop()
    area = math.fsum(areas.values())
    mean = math.fsum(ks[i] * size for i, size in areas.items()) / area
    print("total m2, uniform mm/h", area, mean, flush=True)
    exceptional = json.loads((here.parent / "r12a/results/hill24.json").read_bytes())[
        "C"
    ]
    with (stage.out / "decks.csv").open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["hill", "area_m2", "H_mm_h", "U_mm_h", "ofes", "H_sha256", "U_sha256"]
        )
        for i, size in areas.items():
            base = mapped / "C" / i
            dest = stage.out / "C" / i
            soil = f"p{i}.soil.yaml"
            for file in dest.iterdir():
                if file.name != soil:
                    assert stage.sha(file) == stage.sha(base / file.name)
            inputs = base / soil
            before = stage.sha(inputs)
            assert before == (exceptional if i == "24" else stage.sha(dest / soil))
            doc = json.loads(inputs.read_bytes())
            for ofe in doc["ofes"]:
                boundary = ofe["mineral"]["bottom_boundary"]
                assert boundary["conductivity_mm_h"] == ks[i]
                boundary["conductivity_mm_h"] = mean
            (dest / soil).write_text(json.dumps(doc, sort_keys=True))
            writer.writerow(
                [
                    i,
                    size,
                    ks[i],
                    mean,
                    len(doc["ofes"]),
                    before,
                    stage.sha(dest / soil),
                ]
            )


if __name__ == "__main__":
    assert __debug__
    prepare()
