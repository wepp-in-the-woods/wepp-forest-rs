"""Build the self-contained investigation from the archived scientific reductions."""

import csv
import json
from html import escape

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


def bibliography(manifest):
    """Render APA references in reading order, using the archived DOI or chapter URL."""
    citations = {
        "brooks-2004": (
            "Brooks, E. S., Boll, J., & McDaniel, P. A. (2004). A hillslope-scale experiment "
            "to measure lateral saturated hydraulic conductivity. "
            "<i>Water Resources Research, 40</i>(4), Article W04208."
        ),
        "tahoe-2016": (
            "Brooks, E. S., Dobre, M., Elliot, W. J., Wu, J. Q., & Boll, J. (2016). "
            "Watershed-scale evaluation of the Water Erosion Prediction Project (WEPP) model "
            "in the Lake Tahoe basin. <i>Journal of Hydrology, 533</i>, 389–402."
        ),
        "dun-2009": (
            "Dun, S., Wu, J. Q., Elliot, W. J., Robichaud, P. R., Flanagan, D. C., "
            "Frankenberger, J. R., Brown, R. E., & Xu, A. C. (2009). Adapting the Water "
            "Erosion Prediction Project (WEPP) model for forest applications. "
            "<i>Journal of Hydrology, 366</i>(1–4), 46–54."
        ),
        "harr-1977": (
            "Harr, R. D. (1977). Water flux in soil and subsoil on a steep forested slope. "
            "<i>Journal of Hydrology, 33</i>(1–2), 37–58."
        ),
        "jackson-2014": (
            "Jackson, C. R., Bitew, M., & Du, E. (2014). When interflow also percolates: "
            "Downslope travel distances and hillslope process zones. "
            "<i>Hydrological Processes, 28</i>(7), 3195–3200."
        ),
        "kebebew-2026": (
            "Kebebew, A. S., Fowler, A. F., Moffatt, P. L., Padowski, J., Brooks, E. S., "
            "& Boll, J. (2026). Variable source area runoff representation in the Water "
            "Erosion Prediction Project (WEPP) model using multiple overland flow elements. "
            "<i>Hydrological Processes, 40</i>(10), Article e70720."
        ),
        "mcguire-2024": (
            "McGuire, K. J., Klaus, J., & Jackson, C. R. (2024). James Buttle review: "
            "Interflow, subsurface stormflow and throughflow: A synthesis of field work "
            "and modelling. <i>Hydrological Processes, 38</i>(9), Article e15263."
        ),
        "mcguire-2010": (
            "McGuire, K. J., & McDonnell, J. J. (2010). Hydrological connectivity of "
            "hillslopes and streams: Characteristic time scales and nonlinearities. "
            "<i>Water Resources Research, 46</i>(10), Article W10543."
        ),
        "meles-2020": (
            "Meles Bitew, M., Jackson, C. R., Goodrich, D. C., Younger, S. E., "
            "Griffiths, N. A., Vaché, K. B., & Rau, B. (2020). Dynamic domain kinematic "
            "modelling for predicting interflow over leaky impeding layers. "
            "<i>Hydrological Processes, 34</i>(13), 2895–2910."
        ),
        "pirastru-2017": (
            "Pirastru, M., Marrosu, R., Di Prima, S., Keesstra, S., Giadrossich, F., "
            "& Niedda, M. (2017). Lateral saturated hydraulic conductivity of soil horizons "
            "evaluated in large-volume soil monoliths. <i>Water, 9</i>(11), Article 862."
        ),
        "troch-2003": (
            "Troch, P. A., Paniconi, C., & van Loon, E. E. (2003). Hillslope-storage "
            "Boussinesq model for subsurface flow and variable source areas along complex "
            "hillslopes: 1. Formulation and characteristic response. "
            "<i>Water Resources Research, 39</i>(11), Article 1316."
        ),
        "tromp-van-meerveld-2006": (
            "Tromp-van Meerveld, H. J., & McDonnell, J. J. (2006). Threshold relations "
            "in subsurface stormflow: 2. The fill and spill hypothesis. "
            "<i>Water Resources Research, 42</i>(2), Article W02411."
        ),
        "wemple-2003": (
            "Wemple, B. C., & Jones, J. A. (2003). Runoff production on forest roads in "
            "a steep, mountain catchment. <i>Water Resources Research, 39</i>(8), Article 1220."
        ),
        "wigmosta-2002": (
            "Wigmosta, M. S., Nijssen, B., & Storck, P. (2002). The distributed hydrology "
            "soil vegetation model. In V. P. Singh & D. K. Frevert (Eds.), "
            "<i>Mathematical models of small watershed hydrology and applications</i> "
            "(pp. 7–42). Water Resources Publications."
        ),
    }
    records = {row["filename"].removesuffix(".pdf"): row for row in manifest}
    if records.keys() != citations.keys() or len(records) != len(manifest):
        raise ValueError("Each interflow source needs exactly one D6 reference")
    items = []
    for key, citation in citations.items():
        row = records[key]
        url = escape("https://doi.org/" + row["doi"] if row["doi"] else row["source_pdf"])
        citation = citation.replace("&", "&amp;")
        items.append(f'<li id="ref-{key}">{citation} <a href="{url}">{url}</a></li>')
    return "\n".join(items)


def build():
    source = (HERE / "viewer.html").read_text()
    datasets = tables()
    data = json.dumps(
        {
            key: [list(group[0]), *[list(r.values()) for r in group]]
            for key, group in datasets.items()
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    assert "</script" not in data
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    for key, text in [
        ("THEME", theme),
        ("PAPERS", bibliography(datasets["references"])),
        ("DATA", data),
        ("SCRIPT", (HERE / "charts.js").read_text()),
    ]:
        token = "__" + key + "__"
        assert source.count(token) == 1
        source = source.replace(token, text)
    (HERE / "lateral-flow.html").write_text(source)


if __name__ == "__main__":
    build()
