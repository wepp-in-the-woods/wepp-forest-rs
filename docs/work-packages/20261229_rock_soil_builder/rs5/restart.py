"""Reopen a copy of the restored R10 project with no previous Python or Redis state."""

import shutil
import sys
import time
from dataclasses import replace
from pathlib import Path

from tests.nodb.test_forest_inputs import PINS
from wepppy.nodb.core import Climate, Soils
from wepppy.nodb.core import forest_inputs as job
from wepppy.soils.forest_rs import coverage, evidence, kernel, project

u = Path("/probe")
units = coverage.Units(**job._read(u / "units.json"))
pins = replace(
    PINS, catalog=units.identity, builder_sha=job.digest(Path(kernel().__file__))
)
(wd,) = Path("/tmp").glob("wt-*/test_recipe0/r10-copy-0")
climate = Climate.getInstance(str(wd))
soils = Soils.getInstance(str(wd))
prior = job.report(climate, soils, pins)
assert climate.forest_input_receipt == soils.forest_input_receipt
print("reopened", prior["generation"], flush=True)
if sys.argv[1] == "check":
    assert prior == job._read(u / "regional-paired.json")[-1]
    sys.exit()
assert prior == job._read(u / "finalresults/cases-daily.json")[-1]
source = wd / "forest-source"
plan = job._read(source / "plan.json")
meta = job._read(source / "metadata.json")
frozen = coverage.catalog("/survey", kernel())
assert frozen.identity == pins.catalog


def build(directory, hills, records, inventory, *args, **kwargs):
    assert all(units.records[k] == v for k, v in records.items())
    subset = coverage.Units(
        inventory.catalog, records, {k: units.source[k] for k in records}
    )
    coverage.build(directory, hills, subset, *args, **kwargs)


project.build = build


def execute():
    job.run(
        climate,
        soils,
        pins,
        (frozen.pool, frozen.identity),
        job.admit(climate, soils, pins),
        threads=1,
        deadline=time.monotonic() + 180,
        cancelled=lambda: False,
    )
    return job.report(climate, soils, pins)


repeat = execute()
assert all(prior[k] == repeat[k] for k in prior if k != "generation")
results = []
for b, h in [("CE", "793"), ("BL", "434")]:
    data = job._read(u / f"{b}.json")
    planes = data["hills"][h]
    plan["hills"]["1"] = planes
    plan["raster_sha256"] = data["raster"]
    bodies = []
    for k in sorted({k for p in planes for k in p["weights_m2"]}):
        t = units.source[k]
        bodies.append(
            dict(
                {i: meta[i] for i in evidence.IDENTITY},
                missing=[],
                tables=t,
                counts={key: len(v) for key, v in t.items()},
            )
        )
    for suffix in ["man", "slp"]:
        shutil.copyfile(u / f"{b}{h}.{suffix}", source / f"p1.{suffix}")
    evidence.publish(source / "survey.json", bodies)
    evidence.publish(source / "plan.json", plan)
    report = execute()
    assert len(report["ofes"]) == len(planes)
    assert all(
        o["soil_sha256"] == job.digest(u / b / f"p{h}.soil.yaml")
        for o in report["ofes"]
    )
    results.append(report)
    evidence.publish(u / "regional-paired.json", results)
    print("verified", b, h, report["generation"], flush=True)
