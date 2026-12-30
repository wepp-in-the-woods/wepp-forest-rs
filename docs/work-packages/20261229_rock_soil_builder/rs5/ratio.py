"""Single sensitivity contrast at the archived Blackwood lateral ratio."""

import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from trials import run

root, archive, exe = (Path(s).resolve() for s in sys.argv[1:])
u = root / "ratio25"
(u / "BL").mkdir(parents=True)
(u / "flux").symlink_to(root / "flux")
sites = [
    r for r in csv.DictReader((root / "sites.csv").open()) if r["group"] == "enriched"
]
assert len(sites) == 6
with (u / "sites.csv").open("w") as f:
    writer = csv.DictWriter(f, sites[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(sites)
for r in sites:
    stem = "p" + r["hill"]
    data = json.loads((root / "BL" / (stem + ".soil.yaml")).read_bytes())
    assert {
        l["lateral_to_vertical_ratio"]
        for o in data["ofes"]
        for l in o["mineral"]["layers"]
    } == {10.0}
    lines = (archive / "Rule/hills" / (stem + ".sol")).read_text().splitlines()
    assert {
        float(v[3]) for s in lines if len(v := s.split()) == 11 and v[0][0].isdigit()
    } == {25.0}
    data["preparation"] = {
        "upper_lateral_to_vertical_ratio": 25.0,
        "lower_lateral_to_vertical_ratio": 25.0,
    }
    (u / "BL" / (stem + ".soil.yaml")).write_text(json.dumps(data))
tasks = [(r, arm) for r in sites for arm in ["mineral", "water", "candidate"]]
with ThreadPoolExecutor(18) as pool:
    assert not sum(pool.map(lambda t: run(u, archive, exe, *t), tasks))
