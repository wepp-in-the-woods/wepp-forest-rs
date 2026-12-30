"""Unchanged API 1 control and masked H2/H3 predictions from the installed Rust build."""

import csv
import json
import sys
from pathlib import Path

import duckdb
import forest_soils
import pandas as pd

HERE = Path(__file__).resolve().parent
R = HERE.parents[1] / "20261229_rock_outcrop"
FIELDS = [
    "desgnmaster",
    "hzdepb_r",
    "sandtotal_r",
    "claytotal_r",
    "om_r",
    "cec7_r",
    "sandvf_r",
    "sieveno10_r",
    "fraggt10_r",
    "frag3to10_r",
    "ksat_r",
    "dbthirdbar_r",
    "wthirdbar_r",
    "wfifteenbar_r",
]


def call(jobs):
    return json.loads(forest_soils.derive(json.dumps(jobs, allow_nan=False)))


def predict(texture, bd):
    values = []
    for i, (sand, clay, density) in enumerate(texture):
        row = {
            "desgnmaster": "A",
            "hzdepb_r": 1,
            "sandtotal_r": sand,
            "claytotal_r": clay,
        }
        if bd:
            row["dbthirdbar_r"] = density
        values.append((str(i), [[row]]))
    preds = []
    for i in range(0, len(values), 256):
        batch = values[i : i + 256]
        try:
            out = call(batch)
        except ValueError:
            out = []
            for item in batch:
                try:
                    out.extend(call([item]))
                except ValueError:
                    out.append((item[0], None))
        for key, result in out:
            assert int(key) == len(preds)
            if result is None:
                preds.append((None, None, None))
            else:
                a = result["rows"][0]
                preds.append(
                    (3.6 * a["ksat_r"], 100 * a["field_cap"], 100 * a["wilt_pt"])
                )
    return preds


def rosetta(d, work):
    for model in ("H2", "H3"):
        density = "top_bd" if model == "H3" else "0"
        texture = d.sql(f"""
            select distinct top_sand,top_clay,{density} from comparison
            join assessed on recipient=cokey order by all
        """).fetchall()
        predictions = predict(texture, model == "H3")
        data = pd.DataFrame(
            [a + b for a, b in zip(texture, predictions, strict=True)],
            columns=["sand", "clay", "density", "k", "fc", "wp"],
        )
        data.to_parquet(work / (model + ".parquet"), index=False)
        print(model, len(texture), data.k.isna().sum(), flush=True)


def controls(d, dest):
    cases = {500960: "Residual"}
    for basin in ("cedar", "blackwood"):
        for row in csv.DictReader((R / f"r1/results/{basin}_shares.csv").open()):
            cases[int(row["mukey"])] = basin
    for row in csv.DictReader((HERE.parent / "rs0/results/examples.csv").open()):
        cases.setdefault(int(row["mukey"]), "RS0")
    keys = ",".join(map(str, sorted(cases)))
    data = d.sql(f"""
        select mukey,cokey,compname,h.chkey,{",".join(FIELDS)}
        from assessed left join chorizon h using(cokey) left join supplement using(chkey)
        where mukey in ({keys}) order by mukey,comppct_r desc,cokey,hzdepb_r,h.chkey
    """).fetchall()
    ranked = {}
    for mu, co, name, ch, *vals in data:
        layers = ranked.setdefault(mu, {}).setdefault((co, name), [])
        if ch is not None:
            layers.append(dict(zip(FIELDS, vals, strict=True)))
    results = []
    for mu, components in ranked.items():
        layers = list(components.values())
        record = {"basin": cases[mu], "mukey": mu, "status": "no selection"}
        try:
            selected = call([(str(mu), layers)])[0][1]
        except ValueError as error:
            record.update(status="rejected", error=str(error))
        else:
            if selected:
                idx = selected["index"]
                co, name = list(components)[idx]
                rows = [
                    (s, a)
                    for s, a in zip(layers[idx], selected["rows"], strict=True)
                    if a["valid"]
                ][: selected["count"]]
                record.update(
                    status="selected",
                    cokey=co,
                    compname=name,
                    retained=len(rows),
                    last_cm=rows[-1][0]["hzdepb_r"],
                    top_k_mm_h=3.6 * rows[0][1]["ksat_r"],
                    top_ki=rows[0][1]["interrill"],
                    retained_r=sum(s["desgnmaster"] == "R" for s, a in rows),
                    estimated_k=sum(s["ksat_r"] is None for s, a in rows),
                )
        results.append(record)
    pd.DataFrame(results).convert_dtypes().to_csv(dest / "native.csv", index=False)


if __name__ == "__main__":
    assert forest_soils.API_VERSION == 1 and forest_soils.ROSETTA_PTF_VERSION == "0.1.0"
    source, work, dest = map(Path, sys.argv[1:])
    d = duckdb.connect(config={"threads": 4})
    for t in ("assessed", "comparison"):
        d.read_parquet(str(work / (t + ".parquet"))).create_view(t)
    d.read_parquet(str(work / "chorizon.parquet")).create_view("supplement")
    d.read_parquet(str(source / "raw/chorizon.parquet")).create_view("chorizon")
    controls(d, dest)
    rosetta(d, work)
