"""Exercise the offline WEPPpy adapter on archived regional footprints."""

import json
import resource
import sys
import time
import zipfile
from pathlib import Path

from wepppy.soils.forest_rs import coverage

root = Path(sys.argv[1])
lookup = Path("wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv")
units = coverage.Units(**json.loads((root / "units.json").read_bytes()))
out = root / sys.argv[2]
out.mkdir(exist_ok=True)
metrics = {}
for basin in ["BL", "CE"]:
    job = json.loads((root / f"{basin}.json").read_bytes())
    hills = job["hills"]
    dest = out / basin
    before = resource.getrusage(resource.RUSAGE_SELF)
    start = time.monotonic()
    coverage.build(
        dest, hills, units, lookup, job["raster"], saturation=0.75, frost=True
    )
    wall = time.monotonic() - start
    after = resource.getrusage(resource.RUSAGE_SELF)
    cpu = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
    size = sum(f.stat().st_size for f in dest.iterdir())
    if root != out:
        assert {p.name for p in dest.iterdir()} == {
            p.name for p in (root / basin).iterdir()
        }
        for p in dest.iterdir():
            assert p.read_bytes() == (root / basin / p.name).read_bytes()
    archive = out / f"{basin}.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(dest.iterdir()):
            z.write(p, p.name)
    with zipfile.ZipFile(archive) as z:
        assert {p.name for p in dest.iterdir()} == set(z.namelist())
        for p in dest.iterdir():
            assert p.read_bytes() == z.read(p.name)
    metrics[basin] = {
        "hills": len(hills),
        "wall_s": wall,
        "cpu_s": cpu,
        "peak_kib": after.ru_maxrss,
        "ofes_s": sum(map(len, hills.values())) / wall,
        "bytes": size,
        "zip_bytes": archive.stat().st_size,
    }
    print(basin, metrics[basin], flush=True)
(out / "performance.json").write_text(json.dumps(metrics, indent=2) + "\n")
