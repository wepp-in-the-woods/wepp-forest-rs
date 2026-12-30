"""Run inside the isolated R11 worker with the frozen survey response."""

import json
from pathlib import Path

from wepppy.soils.forest_rs import coverage, evidence, kernel

root = Path(__file__).resolve().parent


def load(path):
    return json.loads(path.read_bytes())


assert __debug__
job = load(root / "CE.json")
keys = set(load(root / "CE.keys"))
body = load(root / "batch.json")["body"]
meta = load(Path("/opt/catalog/manifest.json"))["metadata"]
tables = evidence.verify(meta, {r["mukey"] for r in body["tables"]["mapunit"]}, body)
frozen = coverage.catalog("/opt/catalog", kernel())
assert (
    frozen.identity == load(Path("/opt/r11/r11-runtime.json"))["inventory"]["catalog"]
)
source = coverage._sources(tables)
lookup = Path("wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv")
for name, order in [("CE", sorted(keys)), ("repeat", sorted(keys, reverse=True))]:
    units = coverage.resolve(
        [source[k] for k in order], (frozen.pool, frozen.identity), keys
    )
    coverage.build(
        root / name,
        job["hills"],
        units,
        lookup,
        job["raster"],
        saturation=0.75,
        frost=True,
    )
    if name == "CE":
        (root / "units.json").write_text(json.dumps(vars(units), sort_keys=True))
    else:
        assert vars(units) == load(root / "units.json")
    print(name, len(keys), len(job["hills"]), frozen.identity, flush=True)
