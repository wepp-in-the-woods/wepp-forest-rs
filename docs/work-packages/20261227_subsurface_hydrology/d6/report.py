"""Build the self-contained investigation from the archived scientific reductions."""

import csv
import json

from panel import HERE

C = HERE.parent
Z = C.parent / "20261226_hourly_snowpack"


def parse(value):
    if not value:
        return None
    try:
        x = float(value)
        return int(x) if x.is_integer() else x
    except ValueError:
        return value


def rows(f, where=lambda r: True):
    with f.open() as stream:
        return [
            {k: parse(v) for k, v in row.items()}
            for row in csv.DictReader(stream)
            if where(row)
        ]


def tables():
    d = {}
    d["uniform"] = rows(
        Z / "lateral/uniform.csv",
        lambda r: r["mode"] == "D" and r["period"] == "annual",
    )
    d["spacing"] = rows(Z / "spacing/annual.csv")
    d["gradient"] = rows(
        Z / "invariance/gradient.csv",
        lambda r: r["mode"] == "D" and r["n"] == "40" and r["band_m"] != "plane",
    )
    d["season"] = rows(
        Z / "spacing/months.csv",
        lambda r: r["mode"] == "D" and r["arm"] == "room" and r["n"] in ["1", "40"],
    )
    d["storage"] = rows(Z / "partial/account.csv", lambda r: r["mode"] == "D")
    d["kcb"] = rows(
        Z / "kcb/response.csv",
        lambda r: r["mode"] == "D" and r["unit"] == "panel" and r["soil"] == "source",
    )
    d["switches"] = rows(Z / "surface/switch.csv")
    d["references"] = rows(Z / "interflow/sources.csv")
    d["clock"] = rows(
        C / "d5_sync/planes.csv",
        lambda r: r["mode"] == "D" and r["arm"] == "integrated",
    )
    d["storm"] = rows(C / "d5_sync/storms.csv", lambda r: r["arm"] == "integrated")
    d["melt"] = rows(
        C / "d5_thaw/event.csv",
        lambda r: "0.5-8/cedar/D-room-80" in r["path"] and "1999-02" in r["date"],
    )
    for name in [
        "annual",
        "years",
        "events",
        "rates",
        "closure",
        "contacts",
        "selected",
        "timeline",
        "records",
    ]:
        d[name] = rows(HERE / (name + ".csv"))
    d["errors"] = rows(C / "d5_thaw/annual.csv")
    d["wave"] = rows(C / "d6_face/wave.csv")
    for key, stem in {
        "faceAnnual": "annual",
        "faceMeans": "means",
        "faceEvents": "windows",
        "changes": "changes",
        "refinement": "refinement",
        "faceClosure": "closure",
        "faceSpace": "selected",
        "faceTime": "timeline",
    }.items():
        d[key] = rows(C / "d6_coupled" / (stem + ".csv"))
    for key, stem in {
        "hydrograph": "hydrograph",
        "exchangeRuns": "event",
        "effects": "effects",
        "positionData": "position",
        "cedarBands": "cedar_bands",
        "cedarDeltas": "cedar_changes",
        "diagnosticGrids": "spacing",
    }.items():
        d[key] = rows(C / "d6_diagnostic" / (stem + ".csv"))
    for key, stem in {
        "divideTest": "divide",
        "surfaceLedger": "surface",
        "dividePairs": "pairs",
    }.items():
        d[key] = rows(C / "d6_boundary" / (stem + ".csv"))
    for key, stem in {
        "groupField": "field",
        "groupIter": "iteration",
        "groupHydro": "hourly",
        "groupLocal": "connection",
        "groupTerrain": "terrain",
        "groupContact": "interface",
        "groupChecks": "regroup",
        "groupPlanes": "plane",
    }.items():
        d[key] = rows(C / "d6_group" / (stem + ".csv"))
    for key, stem in {
        "uLedger": "ledger",
        "uDistributed": "distributed",
        "uHydro": "hydrograph",
        "uSwitchData": "switch",
        "uHistories": "runs",
        "uDiff": "differences",
        "uPulses": "pulses",
    }.items():
        d[key] = rows(C / "u12" / (stem + ".csv"))
    # Use the two uninterrupted source histories per hill for the hydrographs.
    # The attribution table separately summarizes the opening-state exchanges.
    flood = C / "d6_bw97"
    d["floodEvents"] = rows(flood / "event.csv", lambda r: r["trial"] == "nov")
    d["floodContacts"] = rows(flood / "contacts.csv", lambda r: r["trial"] == "nov")
    d["floodHours"] = rows(
        flood / "hourly.csv",
        lambda r: r["trial"] == "nov" and r["date"] == "1997-01-01",
    )
    d["floodEffects"] = rows(flood / "effects.csv")
    d["timings"] = rows(
        C / "d6_speed" / "summary.csv", lambda r: r["arm"] in ("base", "fast")
    )
    for name, data in d.items():
        assert data, name
    return d


def build():
    source = (HERE / "viewer.html").read_text()
    data = json.dumps(
        {
            key: [list(group[0]), *[list(r.values()) for r in group]]
            for key, group in tables().items()
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    assert "</script" not in data
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    for key, text in [
        ("THEME", theme),
        ("DATA", data),
        ("SCRIPT", (HERE / "charts.js").read_text()),
    ]:
        token = "__" + key + "__"
        assert source.count(token) == 1
        source = source.replace(token, text)
    (HERE / "lateral-flow.html").write_text(source)


if __name__ == "__main__":
    build()
