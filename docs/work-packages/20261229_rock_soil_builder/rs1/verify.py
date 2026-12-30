"""Independent record checks against the pinned national source and R0."""

import csv
import json
import math
import sqlite3
import sys
from pathlib import Path

import duckdb
import forest_soils
import numpy as np
import pandas as pd

dbpath, work, dest = map(Path, sys.argv[1:])


def table(name):
    return pd.read_csv(dest / (name + ".csv"))


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


d = duckdb.connect(config={"threads": 4})
for name in ("layers", "assessed", "mixtures", "donors", "availability"):
    d.read_parquet(str(work / (name + ".parquet"))).create_view(name)
expected = {"assessed": 1204944, "mixtures": 331762}
for name, key in [("assessed", "cokey"), ("mixtures", "mukey")]:
    counts = d.sql(f"select count(*),count(distinct {key}) from {name}").fetchone()
    check(counts == (expected[name],) * 2, counts)
for query in [
    "select * from mixtures where least(paired,single_signal,named,rubble,soil,other,unresolved)<0 or paired+single_signal+named+rubble+soil+other+unresolved<>100",
    "select * from layers join assessed using(cokey) where layers.dz<=0 or layers.base_cm>contact_cm or master='R' or material<>'soil candidate'",
    "select * from assessed where complete and (contact_cm<end_cm or depth_mm<>(end_cm-start_cm)*10 or paw_mm<0 or pore_mm<0)",
    "select * from mixtures where leader is not null and leaders<>1",
    "select * from availability where horizons is null and (material='rubble' or material='paired outcrop') and local_key is not null",
    "select * from donors join assessed a on a.cokey=recipient join assessed b on b.cokey=cascade_key where a.fingerprint=b.fingerprint or recipient=cascade_key",
]:
    first = d.sql(query + " limit 1").fetchone()
    check(first is None, (query, first))
check(table("gaps").components.sum() == 251810, "missing horizon partition")
check(table("decisions").units.sum() == 331762, "decision partition")
check(table("materials").components.sum() == 1204944, "component partition")
check(table("fallback_units").units.sum() == 49547, "soil gap coverage")
check(table("fallback").components.sum() == 124003, "eligible soil gaps")
check(table("residual").mukey.unique().tolist() == [500960], "residual")
for r in table("scores").itertuples():
    check(
        r.predicted + r.abstained == r.targets
        and (
            not r.predicted or (r.p99_abs >= r.p90_abs and abs(r.bias) <= r.mae + 1e-8)
        ),
        r,
    )

# The API 1 hydraulic restriction still triggers strictly below 2 µm/s,
# only after the first accepted horizon. Zero remains a value.
for k in (0, 1.999, 2, 2.001):
    layer = {
        "desgnmaster": "A",
        "hzdepb_r": 20,
        "ksat_r": k,
        "wthirdbar_r": 20,
        "wfifteenbar_r": 10,
    }
    request = [["boundary", [[layer, dict(layer, hzdepb_r=35)]]]]
    native = json.loads(forest_soils.derive(json.dumps(request)))[0][1]
    check(
        native["count"] == (1 if k < 2 else 2) and native["rows"][0]["ksat_r"] == k, k
    )
for group in table("boundaries").groupby("cokey"):
    key, frame = group
    check(frame.upper_mm.sum() == min(200, frame.dz.sum()), key)
for row in table("boundaries").itertuples():
    check(
        row.dz == 10 * (row.base_cm - row.top_cm) and row.dz >= row.upper_mm >= 0,
        row.chkey,
    )
    check(pd.isna(row.contact_cm) or row.base_cm <= row.contact_cm, row.chkey)

db = sqlite3.connect(dbpath.resolve().as_uri() + "?mode=ro", uri=True)
# Reassemble storage and layer limits without DuckDB for three tied local
# profiles, the fourth weathered profile, Aschoff, the national control and R0 cases.
stages = table("candidates").set_index("cokey")
for key in (28362189, 28362190, 28362191, 28362192, 28066755, 28066940, 29012380):
    geo = db.execute(
        """select min(resdept_r) from corestrictions where cokey=? and
              reskind in ('Lithic bedrock','Densic bedrock','Paralithic bedrock')""",
        (key,),
    ).fetchone()[0]
    depth = fc = wp = pore = 0
    for ch, master, top, bottom, bd, f, w in db.execute(
        """select chkey,desgnmaster,hzdept_r,hzdepb_r,
           dbthirdbar_r,wthirdbar_r,wfifteenbar_r from chorizon where cokey=? order by hzdept_r""",
        (key,),
    ):
        if master == "R" or geo is not None and geo <= top:
            break
        if master.startswith("O"):
            continue
        dz = (min(geo, bottom) if geo is not None else bottom) - top
        frag = (
            db.execute(
                "select sum(fragvol_r) from chfrags where chkey=?", (ch,)
            ).fetchone()[0]
            or 0
        )
        depth += dz * 10
        fc += dz * f / 10
        wp += dz * w / 10
        pore += dz * 10 * (1 - bd / 2.65) * (1 - frag / 100)
    for field, expected_value in [
        ("depth_mm", depth),
        ("fc_mm", fc),
        ("wp_mm", wp),
        ("paw_mm", fc - wp),
        ("pore_mm", pore),
    ]:
        check(
            math.isclose(stages.loc[key, field], expected_value, rel_tol=1e-8),
            (key, field),
        )
db.close()
cedar = table("cedar")
check(len(cedar) == 1904 and cedar.pixels.sum() == 192583, "R0 geometry")
check(
    np.allclose(
        cedar.filter(regex="_fraction$").drop(columns="R0_fraction").sum(axis=1),
        1,
        rtol=0,
        atol=1e-9,
    ),
    "area",
)
check(
    np.allclose(cedar.R0_fraction, cedar.paired_fraction, rtol=0, atol=1e-9),
    "R0 coverage",
)
cases = table("cases").set_index("mukey")
check(
    cases.loc[1652136, "choices"] == 4 and cases.loc[61829, "rubble"] == 30,
    "alternatives",
)
check(cases.loc[464804, "unresolved"] == 10, "short sum")
check(
    cases.loc[61829, "retained_r"] == 1 and cases.loc[1652136, "retained_r"] == 1,
    "API control",
)
for row in csv.DictReader(
    (Path(__file__).resolve().parents[1] / "rs0/results/checks.csv").open()
):
    if row["first_mukey"]:
        check(int(row["first_mukey"]) in cases.index, row)
# Cross-check the reported aggregate error without the scoring code.
for method in ("local", "external", "survey", "universal", "cascade"):
    error = d.sql(f"""select abs(a.paw_mm-b.paw_mm) as err from donors
      join assessed a on a.cokey=recipient join assessed b on b.cokey={method}_key""").fetchnumpy()[
        "err"
    ]
    sel = (
        table("scores")
        .query(
            "mask=='Whole profile' and group=='All' and metric=='paw_mm' and method==@method"
        )
        .iloc[0]
    )
    check(
        len(error) == sel.predicted
        and math.isclose(sum(error) / len(error), sel.mae, rel_tol=1e-8),
        method,
    )
print(
    "Verified all partitions, contact limits, 7 source profiles, 1,904 OFEs, RS0 keys and five error reductions."
)
