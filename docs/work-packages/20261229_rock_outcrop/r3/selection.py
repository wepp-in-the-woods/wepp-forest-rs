"""Check necessary selection conditions, using immutable archived NoDb records."""

import ast
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

HERE = Path(__file__).resolve().parent
REV = "0f916a89ad90ad584cde7f924b78c48a1e5c068f"


def verify_classifier(rule, disturbed, mapping, survey, lu, soils, positive):
    """Execute the pinned Python functions in isolation with fixed I/O fixtures."""
    # Take source only from the pinned local Git object. Replace the imports that
    # normally load the application, leaving the decision branches intact.
    namespace = {
        "Path": Path,
        "WEPPPY_MAN_DIR": "management",
        "CLASS": "armored bare",
        "unavailable": lambda *args: None,
        "_survey": lambda: {str(k): row for k, row in survey.to_dict("index").items()},
    }
    for source, methods in [
        (rule, ["_units", "_decisions"]),
        (disturbed, ["armored_bare_exclusion"]),
    ]:
        tree = ast.parse(source)
        tree.body = [
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in methods
        ]
        assert len(tree.body) == len(methods)
        for fn in tree.body:
            fn.returns = None
            fn.body = [node for node in fn.body if not isinstance(node, ast.ImportFrom)]
        exec(compile(tree, "pinned-classifier", "exec"), namespace)  # noqa: S102 - pinned revision, named functions only
    decisions = namespace["_decisions"]
    land = SimpleNamespace(
        multi_ofe=True,
        domlc_mofe_d=lu["domlc_mofe_d"],
        get_mapping_dict=lambda: mapping,
        managements={},
    )
    profile = SimpleNamespace(
        mode="gridded",
        raw_ssurgo_domsoil_d=soils["raw_ssurgo_domsoil_d"],
        ssurgo_substitution_d={},
    )
    records, origins = decisions(profile, land, True)
    assert len(records) == 1904 and not origins
    assert all(
        r["reason"] == "outside_screen" and r["effective"] == r["selected"]
        for r in records.values()
    )
    # Use published overlap counts after supplier and identity checks. Add
    # synthetic cases covering a tie, custom cover, a buffer and manual armor.
    namespace["_profile"] = lambda soils, key, row: ("matched", int(row["cokey"]))
    totals = {str(r[1]): (r[2], r[3], r[5]) for r in positive}
    totals.update(
        {"11": (50, 25, 25), "12": (50, 50, 50), "13": (50, 50, 50), "21": (50, 50, 50)}
    )

    def overlap(soils, management, candidates):
        result = {}
        for key in candidates:
            n, count, joint = totals[str(key[0])]
            result[key] = {"cells": n, "soil_cells": count, "mapped_joint": joint}
        return result

    namespace["_overlap"] = overlap
    land.domlc_mofe_d = {k: {"1": "31"} for k in totals}
    land.domlc_mofe_d["13"]["1"] = "998"
    land.domlc_mofe_d["21"]["1"] = "42"
    profile.watershed_instance = SimpleNamespace(mofe_buffer=False)
    profile.domsoil_d = profile.raw_ssurgo_domsoil_d = {k: "1652136" for k in totals}
    records, origins = decisions(profile, land, True)
    assert all(records[f"{r[1]}:1"]["effective"] == str(r[-1]) for r in positive)
    assert records["11:1"]["reason"] == "insufficient_overlap"
    assert records["13:1"]["effective"] == "998" and "13:1" not in origins
    assert records["21:1"]["reason"] == "selected_land_use"
    profile.watershed_instance = SimpleNamespace(
        mofe_buffer=True, mofe_nsegments={k: 1 for k in totals}
    )
    land.managements["31"] = SimpleNamespace(
        sol_path=None, disturbed_class="bare", cancov_override=0.1
    )
    records, origins = decisions(profile, land, True)
    assert not origins and records["12:1"]["reason"] == "buffer"
    assert records["11:1"]["reason"] == "management_override"


def check(project, wepppy, out):
    out.mkdir(parents=True, exist_ok=True)
    hashes = {}

    def remember(k, b):
        hashes[k] = hashlib.sha256(b).hexdigest()
        return b

    def file(k):
        return remember(
            k, subprocess.check_output(["git", "-C", wepppy, "show", REV + ":" + k])
        )

    def archive(k):
        data = json.loads(remember("project/" + k, (project / k).read_bytes()))
        return data.get("py/state", data)

    lu = archive("landuse.nodb")
    soils = archive("soils.nodb")
    assert lu["_mapping"] == "disturbed" and not lu.get("_custom_mapping_relpath")
    for k in ("_armored_bare_origins", "_armored_bare_selections"):
        assert not lu.get(k)
    m = "wepppy/wepp/management/data/"
    modes = [json.loads(file(m + x + ".json")) for x in ("disturbed", "disturbed-rs")]
    for v in modes:
        assert [
            key for key, r in v.items() if r.get("DisturbedClass") == "armored bare"
        ] == ["998"]
        assert v["31"]["DisturbedClass"] == "bare"
    data = "wepppy/nodb/mods/disturbed/data/"
    rule = file("wepppy/nodb/armored_bare.py")
    assert b'counts["soil_cells"] * 2 <= counts["cells"]' in rule
    disturbed = file("wepppy/nodb/mods/disturbed/disturbed.py")
    raw = file(data + "ssurgo_outcrop_20261001.csv")
    assert hashlib.sha256(raw).hexdigest().encode() in rule
    survey = pd.read_csv(io.BytesIO(raw)).set_index("mukey")
    pars = pd.read_csv(io.BytesIO(file(data + "disturbed_land_soil_lookup.csv")))
    b, a = [
        pars[pars.luse == key].set_index("stext").sort_index()
        for key in ["bare", "armored bare"]
    ]
    assert (
        (a.avke == 1).all()
        and (a.ki == b.ki).all()
        and ((a.kr / b.kr - 0.1).abs() < 1e-12).all()
    )
    assert file(m + "GIS/ArmoredBare.man").count(b"0.90000") >= 2
    cols = ["ki", "kr", "avke", "shcrit"]
    alt = "414a40c1bf706765b7b05f401ace33e1ba1c81aa"
    name = alt + ":" + data + "disturbed_land_soil_lookup.csv"
    previous = pd.read_csv(
        io.BytesIO(
            remember(name, subprocess.check_output(["git", "-C", wepppy, "show", name]))
        )
    )
    b[cols].add_suffix("_bare").join(a[cols].add_suffix("_998")).join(
        previous[previous.luse == "armored bare"]
        .set_index("stext")
        .avke.rename("avke_414a40c1b")
    ).to_csv(out / "lookup.csv")
    base = HERE.parent / "r0/results"
    geo = pd.read_csv(base / "ofes.csv")
    pix = pd.read_csv(base / "pixels.csv.gz")
    assert len(geo) == 1904 and geo.hill.nunique() == 864
    assert pix.nlcd.eq(31).sum() == 0
    assert not pix.mukey.isin(survey.index).any()
    table = []
    for r in geo.itertuples():
        key = lu["domlc_mofe_d"][str(r.topaz)][str(r.ofe)]
        uk = int(soils["raw_ssurgo_domsoil_d"][str(r.topaz)])
        vals = [v[key].get("DisturbedClass") for v in modes]
        assert vals == [r.specialization] * 2
        assert uk not in survey.index and "bare" not in vals and key != "998"
        table.append(
            [
                r.hill,
                r.ofe,
                r.topaz,
                r.landuse,
                key,
                *vals,
                r.specialization,
                uk,
                r.mode,
                r.mapped_rock,
                0,
                0,
            ]
        )
    t = pd.DataFrame(
        table,
        columns=[
            "hill",
            "ofe",
            "topaz",
            "hill_key",
            "selected",
            "disturbed",
            "disturbed_rs",
            "specialization",
            "raw_mukey",
            "spatial_mukey",
            "mapped_rock",
            "verified_pixels",
            "automatic",
        ],
    )
    t.to_csv(out / "decisions.csv", index=False)
    print(
        t.groupby(
            ["selected", "disturbed", "disturbed_rs", "specialization"], dropna=False
        ).size()
    )
    print("different", sum(t.hill_key.astype(str) != t.selected))
    # Known eligible and ineligible footprints at the strict majority gate.
    validation = file(
        "docs/work-packages/20261217_blackwood_outcrop/artifacts/validation.md"
    ).decode()
    samples = []
    assert survey.loc[1652136, "pct"] == 90
    for row in validation.splitlines():
        if not re.match(r"^\| \d+ \| \d+ \| \d+ \| \d+ \| \d+ \| \d+ \|", row):
            continue
        fields = [s.strip() for s in row.strip("|").split("|")]
        if "→" not in fields[-1]:
            continue
        hill, topaz, n, soil, bare, joint = map(int, fields[:6])
        target = 998 if soil * 2 > n else 31
        assert target == int(fields[-1].split("→")[-1])
        samples.append([hill, topaz, n, soil, bare, joint, target])
    assert len(samples) == 6 and sum(r[-1] == 998 for r in samples) == 4
    pd.DataFrame(
        samples,
        columns=["hill", "topaz", "cells", "soil", "bare", "joint", "effective"],
    ).to_csv(out / "positive.csv", index=False)
    for mapp in modes:
        verify_classifier(rule, disturbed, mapp, survey, lu, soils, samples)
    (out / "sources.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in hashes.items())
    )


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
