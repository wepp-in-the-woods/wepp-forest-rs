"""Embed selected C=0.375, one-panel observations for local viewing."""

import json

from check import HERE, read

data = {}
for name, fields in {
    "events": "end_s wet_m patches entry_m3 retained_m3 mobile_m3 out_m3 export_kg",
    "origins": "water_in_m3 entry_m3 retained_m3 mobile_m3 out_m3 input_kg det_kg dep_kg export_kg suspended_kg",
    "timing": "first_s p50_s last_s censored",
    "exposure": "still_m still_history_m3",
    "solids": "peak_exit_ratio dense_export_kg",
    "upwind": "first_s last_s out_m3 export_kg peak_exit_ratio dense_export_kg",
}.items():
    for row in read(HERE, name):
        if row["c"] != "0.375" or row["panels"] != "1":
            continue
        key = "-".join(row[k] for k in ("id", "n", "loss", "sequence"))
        subject = data.setdefault(key, {})
        if name == "timing":
            if row["section"] != "4":
                continue
            label = row["kind"] + row["origin"]
        else:
            phase = row["phase"]
            if (
                name in ("origins", "upwind")
                and phase != "tail"
                or name == "exposure"
                and phase != "gap"
            ):
                continue
            label = {
                "events": phase,
                "origins": "source" + row.get("origin", ""),
                "solids": "ratio" + phase,
            }.get(name, name)
        subject[label] = {k: float(row[k]) for k in fields.split()}

trace = {}
for strip, field in [("201", "stock_ratio"), ("256", "exit_ratio")]:
    records = [
        {k: float(v) for k, v in r.items() if k not in ("phase", "strip")}
        for r in read(HERE, "trace")
        if r["strip"] == strip
    ]
    i = max(range(len(records)), key=lambda j: records[j][field])
    start = max(0, i - 4)
    trace[strip] = records[start : start + 10]
source = (HERE / "view.in").read_text()
(HERE / "pulses.html").write_text(
    source.replace(
        "/*DATA*/", json.dumps([data, trace], separators=(",", ":"), allow_nan=False)
    )
)
