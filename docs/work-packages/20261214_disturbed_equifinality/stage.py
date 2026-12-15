"""Generate unmodified canonical inputs with WEPPpy's own Disturbed harness."""

import csv
import itertools
import sys
from hashlib import sha256
from pathlib import Path

wp, work = (Path(s).resolve() for s in sys.argv[1:])
suite = wp / "tests/disturbed"
sys.path[:0] = [str(suite), str(wp)]
import test_disturbed_matrix as matrix
from generate_climate_fixture import validate_climate

runs = work / "canonical/runs"
runs.mkdir(parents=True)
matrix.stage_shared_inputs(runs)
lookup = matrix.read_disturbed_land_soil_lookup(
    wp / "wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv"
)
climate = suite / "data/mckenzie_2000_2099.cli"
validate_climate(climate)
groups = {}
with (work / "cases.csv").open("w") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(
        [
            "id",
            "texture",
            "vegetation",
            "severity",
            "representative",
            "ki",
            "kr",
            "shear_pa",
            "physical_sha256",
        ]
    )
    for soil, veg, sev in itertools.product(
        matrix.TEXTURES, matrix.VEG_TYPES, matrix.SEVERITIES
    ):
        i = matrix.generate_wepp_id(soil, sev, veg)
        matrix.prepare_slope(i, suite / "data/canonical_slope.slp", runs)
        matrix.prepare_climate(i, climate, runs)
        matrix.prepare_management(
            i, veg, sev, wp / "wepppy/wepp/management/data", runs, 100
        )
        matrix.prepare_soil_9002(
            i,
            soil,
            veg,
            sev,
            wp / "wepppy/wepp/soils/soilsdb/data/Forest",
            lookup,
            runs,
        )
        matrix.create_run_file(i, 100, runs)
        profile = (runs / f"p{i}.sol").read_text().splitlines()
        header = profile[profile.index("Any comments:") + 3]
        digest = sha256()
        for ext in ("cli", "man", "slp", "sol"):
            for line in (runs / f"p{i}.{ext}").read_bytes().splitlines(keepends=True):
                if b"Build Date:" not in line:
                    digest.update(line)
        key = digest.hexdigest()
        writer.writerow(
            [i, soil, veg, sev, groups.setdefault(key, i), *header.split()[-3:], key]
        )
print(len(groups), "unique inputs")
