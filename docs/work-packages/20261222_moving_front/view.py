"""Pack plotted values into a file that works without a server."""

import json
from collections import defaultdict

from check import HERE, K, read


def pack():
    def key(r, fields):
        return ",".join(r[k] for k in fields.split())

    def values(r, fields):
        return [float(r[k]) for k in fields.split()]

    def common(r):
        return r["phase"] == "0" and r["c"] == "0.375" and r["forcing"] == "pulse"

    events = {}
    sections = defaultdict(list)
    data = "det_kg dep_kg mobile_kg potential_kg"
    clocks = {}
    tags = "id n route contact loaded"
    for r in read(HERE, "events"):
        if common(r):
            events[key(r, tags)] = values(r, data + " export_kg")
        if r["contact"] == "area":
            clocks[key(r, "id n loaded c phase")] = values(
                r, "det_kg dep_kg export_kg mobile_kg"
            )
    for r in read(K, "events"):
        if (
            r["route"] == "muscl"
            and r["c"] == "0.375"
            and r["method"] == "capacity"
            and r["panels"] == "1"
        ):
            events[key(r, "id n") + ",muscl,capacity," + r["loaded"]] = values(
                r, data + " export_kg"
            )
    for r in read(HERE, "sections"):
        if common(r):
            sections[key(r, tags)].append(values(r, data))
    water = {
        key(r, "id n"): values(r, "mean_L1 arrival_s ref_s max_lead_s")
        for r in read(HERE, "water")
        if common(r) and r["route"] == "tracked"
    }
    cycle = {}
    for r in read(HERE, "cycle"):
        cycle[key(r, "id path limit parts rewet phase")] = values(
            r,
            "retained_m mobile_m out_m initial_kg det_kg dep_kg export_kg suspended_kg",
        )
    history = defaultdict(list)
    for site in ["1641", "925"]:
        rows = [r for r in read(HERE, "history") if r["id"] == site]
        peak = max(
            (i for i, r in enumerate(rows) if float(r["mobile_m"]) == 0),
            key=lambda j: float(rows[j]["deposit_kg"]),
        )
        for r in rows[peak:]:
            history[site].append(
                values(
                    r,
                    "start_s start_m reinfiltration_m capture_m closing_retained_m out_m opening_kg deposit_kg",
                )
            )
            if float(r["out_m"]) > 0:
                break
    payload = json.dumps(
        [events, sections, water, clocks, cycle, history],
        allow_nan=False,
        separators=(",", ":"),
    )
    (HERE / "front.html").write_text(
        (HERE / "view.in").read_text().replace("/*DATA*/", payload)
    )


if __name__ == "__main__":
    pack()
