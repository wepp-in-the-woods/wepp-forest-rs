import csv
import hashlib
import json
import os
import shutil
from pathlib import Path

src = Path(os.environ["CONTROL"])
out = Path(os.environ["X"])


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


assert (
    sha(src / "retry")
    == "a9e5ed647868f877718c19e492cdf8089488d4fc834abfe7d63c8bd1020883cc"
)
for nm in [
    "retry",
    "retry.sha",
    "retry.revision",
    "retry.json",
    "retry_hill",
    "retry_hill.json",
]:
    shutil.copy2(src / nm, out / nm)
assert out.name in ("30_1", "30_3")
records = []
for i in range(1, 865):
    old = src / "C" / str(i)
    new = out / "C" / str(i)
    new.mkdir(parents=True)
    for file in [
        "frost.txt",
        "pmetpara.txt",
        "run.toml",
        f"p{i}.cli",
        f"p{i}.slp",
        f"p{i}.man",
    ]:
        shutil.copyfile(old / file, new / file)
        assert sha(old / file) == sha(new / file)
    file = f"p{i}.soil.yaml"
    model = json.loads((old / file).read_text())
    assert "preparation" not in model
    for o in model["ofes"]:
        assert (
            o["mineral"]["bottom_boundary"]["conductivity_mm_h"] == 0.059167984260658064
        )
        for l in o["mineral"]["layers"]:
            k = "lateral_to_vertical_ratio"
            l[k] = {10: 30.0, 1: float(out.name[-1])}[l[k]]
    (new / file).write_text(json.dumps(model, sort_keys=True))

    verify = json.loads((new / file).read_text())
    for o in verify["ofes"]:
        for l in o["mineral"]["layers"]:
            l[k] = {30: 10.0, float(out.name[-1]): 1.0}[l[k]]
    assert verify == json.loads((old / file).read_text())
    records.append([i, len(verify["ofes"]), sha(old / file), sha(new / file)])
assert sum(x[1] for x in records) == 1904
with (out / "profiles.csv").open("w") as f:
    w = csv.writer(f)
    w.writerow(["hill", "ofes", "current", out.name])
    w.writerows(records)
