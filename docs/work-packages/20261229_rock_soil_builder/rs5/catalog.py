"""Extract a release-bound project subset without changing the R10 installation."""

import hashlib
import json
import re
import sys
from pathlib import Path

import forest_soils
from wepppy.soils.forest_rs import coverage, evidence

work = Path(sys.argv[1])
keys = {k for b in ("CE", "BL") for k in json.loads((work / f"{b}.keys").read_bytes())}
assert len(keys) == 48
keys.add("69576")  # additional fully exposed control
catalog = coverage.catalog("/survey", forest_soils)
print("frozen", catalog.identity, flush=True)
records = {}
source = {}
for name in catalog.parts:
    # Header search only. Verify exact key membership and the full partition digest.
    text = catalog.partition(name)

    selected = keys.intersection(
        re.findall(r'^\{"mapunit":\[\{"mukey":"(\d+)"', text, re.MULTILINE)
    )
    if selected:
        u = catalog.resolve(name)
        for k in sorted(selected):
            assert k not in records
            records[k] = u.records[k]
            source[k] = u.source[k]
assert records.keys() == keys
combined = {
    k: json.loads(catalog.pool.derive(evidence.encoded(source[k]).decode()))[k]
    for k in sorted(keys, reverse=True)
}
assert combined == records
records[coverage.GAP] = json.loads(catalog.pool.unmapped())
evidence.publish(
    work / "units.json",
    {"identity": catalog.identity, "records": records, "source": source},
)
print(len(keys), hashlib.sha256((work / "units.json").read_bytes()).hexdigest())
