"""Isolate the Cedar Map lower boundary in a separate R12 scratch project."""

import csv
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path

prev = Path(os.environ["PREV"])
out = Path(os.environ["X"])
results = Path(__file__).resolve().parent.parent / "r12/results"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def stage():
    pins = json.loads((results / "inputs.json").read_bytes())
    for name in [
        "retry",
        "retry_hill",
        "retry.json",
        "retry_hill.json",
        "retry.revision",
        "retry.sha",
    ]:
        dest = out / name
        shutil.copy2(prev / name, dest)
        assert sha(dest) == pins.get(name, sha(prev / name))
    with gzip.open(results / "decks.csv.gz", "rt") as stream:
        decks = list(csv.DictReader(stream))
    assert len(decks) == 864
    count = 0
    with (out / "changes.csv").open("x") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["hill", "ofe", "new_bottom_mm_h", "hydraulic_soil_sha256"])
        for row in decks:
            i = row["hill"]
            source = prev / "C" / i
            target = out / "C" / i
            target.mkdir(parents=True)
            for name in (
                "run.toml",
                "pmetpara.txt",
                "frost.txt",
                f"p{i}.cli",
                f"p{i}.man",
                f"p{i}.slp",
            ):
                path = target / name
                shutil.copy2(source / name, path)
                assert sha(path) == row.get(path.suffix[1:], sha(source / name))
            old = prev / "D0" / i / "D0.yaml"
            soil = f"p{i}.soil.yaml"
            assert sha(old) == row["D0"] and sha(source / soil) == row["C"]
            doc = json.loads((source / soil).read_bytes())
            values = []
            for ofe, prior in zip(
                doc["ofes"], json.loads(old.read_bytes())["ofes"], strict=True
            ):
                b = ofe["mineral"]["bottom_boundary"]
                assert b["enabled"] == 1 and b["conductivity_mm_h"] == 0.10
                k = prior["mineral"]["bottom_boundary"]["conductivity_mm_h"]
                assert k != 0.10 and k >= 0
                b["conductivity_mm_h"] = k
                values.append(k)
            path = target / soil
            path.write_text(json.dumps(doc, sort_keys=True))
            digest = sha(path)
            for j, k in enumerate(values, 1):
                writer.writerow([i, j, k, digest])
                count += 1
    assert count == 1904


if __name__ == "__main__":
    assert __debug__
    stage()
