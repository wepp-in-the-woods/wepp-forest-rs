"""Rebuild the six changed assignments with the frozen R11 worker."""

import json
from pathlib import Path
from types import SimpleNamespace

from wepppy.soils.forest_rs import coverage

root = Path(__file__).resolve().parent


def load(path):
    return json.loads((root / path).read_bytes())


units = SimpleNamespace(**load("units.json"))
assert (
    units.identity
    == json.loads(Path("/opt/r11/r11-runtime.json").read_bytes())["inventory"][
        "catalog"
    ]
)
coverage.build(
    root / "alternative",
    load("labels.json"),
    units,
    Path("wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv"),
    load("CE.json")["raster"],
    saturation=0.75,
    frost=True,
)
