"""Compare the private application responses to the previous installed pair."""

import json
import sys
from pathlib import Path

if not __debug__:
    raise SystemExit("Run with assertions enabled")

old, active = map(Path, sys.argv[1:])
assert "complete active" in (active / "active.log").read_text().splitlines()
results = {}
for mode in ("daily", "hourly"):
    archived = json.loads((old / f"restored-{mode}.json").read_text())
    current = json.loads((active / "state" / f"r13-{mode}.json").read_text())
    assert archived["runid"] != current["runid"]
    before, after = archived["report"], current["report"]
    assert after["days"] == 731
    assert before.pop("generation") != after.pop("generation")
    # The recharge manifest includes the executable fingerprint.
    assert before["hbp"].pop("H.recharge.json") != after["hbp"].pop("H.recharge.json")
    assert before == after
    results[mode] = {
        key: after[key]
        for key in (
            "days",
            "gauge_m3",
            "sediment_kg",
            "max_abs_daily_basin_residual_m3",
        )
    }
print(json.dumps(results, indent=2))
