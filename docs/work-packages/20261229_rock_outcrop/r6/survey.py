"""Derive the reference HTTP bodies from the pinned read-only GeoPackage."""

import argparse
import json
import runpy
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
RS0 = HERE.parents[1] / "20261229_rock_soil_builder/rs0"
TABLES = runpy.run_path(str(RS0 / "extract.py"))["TABLES"].copy()
TABLES.pop("mdstattabcols")
TABLES["chorizon"] += " sandvf* sieveno10*"
# primary key, lookup key, source of values for that lookup
LOOKUPS = {
    "mapunit": ("mukey", "mukey", None),
    "legend": ("lkey", "lkey", "mapunit"),
    "component": ("cokey", "mukey", "mapunit"),
    "corestrictions": ("corestrictkey", "cokey", "component"),
    "chorizon": ("chkey", "cokey", "component"),
    "chfrags": ("chfragskey", "chkey", "chorizon"),
    "chtexturegrp": ("chtgkey", "chkey", "chorizon"),
    "chtexture": ("chtkey", "chtgkey", "chtexturegrp"),
    "chtexturemod": ("chtexmodkey", "chtkey", "chtexture"),
}


def project(db, req):
    data, spec = {}, {}
    for table, (pk, fk, parent) in LOOKUPS.items():
        columns = {r[1]: r[2] for r in db.execute(f"pragma table_info({table})")}
        fields = (
            list(columns)
            if TABLES[table] == "*"
            else [
                col.replace("*", suffix)
                for col in TABLES[table].split()
                for suffix in (("_l", "_r", "_h") if col.endswith("*") else ("",))
            ]
        )
        uom = dict(
            db.execute(
                "select colphyname,uom from mdstattabcols where tabphyname=?", (table,)
            )
        )
        spec[table] = {
            "key": pk,
            "fields": {
                col: ["id" if col.endswith("key") else columns[col], uom[col]]
                for col in fields
            },
        }
        keys = sorted({r[fk] for r in data[parent]}) if parent else req["mukeys"]
        cursor = db.execute(
            f"select {','.join(fields)} from {table} where {fk} in ({','.join('?' for _ in keys)}) order by {pk}",
            keys,
        )
        data[table] = [
            {
                f: str(v) if f.endswith("key") and v is not None else v
                for f, v in zip(fields, row)
            }
            for row in cursor
        ]
        print(table, len(data[table]), flush=True)
    meta = {k: req[k] for k in ("dataset", "release", "profile")}
    return (
        {
            **meta,
            "source_sha256": (RS0 / "source.sha256")
            .read_text()
            .splitlines()[1]
            .split()[0],
            "max_mukeys": 64,
            "tables": spec,
        },
        {
            **meta,
            "missing": sorted(
                set(req["mukeys"]) - {r["mukey"] for r in data["mapunit"]}
            ),
            "counts": {k: len(v) for k, v in data.items()},
            "tables": data,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
    con.execute("BEGIN")
    meta, body = project(con, json.loads((HERE / "request.json").read_text()))
    (args.out / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
    with (args.out / "survey.json").open("w") as out:
        tables = body.pop("tables")
        out.write(json.dumps(body)[:-1] + ', "tables": {\n')
        for i, (table, rows) in enumerate(tables.items()):
            if i:
                out.write(",\n")
            out.write(
                json.dumps(table)
                + ": [\n"
                + ",\n".join(json.dumps(r, allow_nan=False) for r in rows)
                + "\n]"
            )
        out.write("\n}}\n")
