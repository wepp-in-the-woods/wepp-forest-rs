"""Stream a read-only projection of the national GeoPackage into scratch Parquet."""

import argparse
import sqlite3
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

# Retain source keys, representative values, ranges and evidence separately.
TABLES = {
    "legend": "lkey areasymbol areaname",
    "mapunit": "mukey lkey musym muname mukind mustatus",
    "component": """cokey mukey compname compkind majcompflag comppct* localphase otherph
        drainagecl hydgrp hydricrating taxorder taxsuborder taxclname albedodry*""",
    "corestrictions": "*",
    "chorizon": """chkey cokey hzname desgnmaster desgnmasterprime hzdept* hzdepb* hzthk*
        sandtotal* silttotal* claytotal* dbthirdbar* om* ksat* awc* wthirdbar* wfifteenbar*
        wsatiated* cec7* fraggt10* frag3to10* kwfact kffact""",
    "chfrags": "*",
    "chtexturegrp": "*",
    "chtexture": "*",
    "chtexturemod": "*",
    "mdstattabcols": "tabphyname colphyname collabel uom minimum maximum coldesc",
}
TYPES = {"INTEGER": pa.int64(), "REAL": pa.float64(), "TEXT": pa.string()}


def extract(db, folder, name, fields):
    columns = {r[1]: r[2] for r in db.execute(f"PRAGMA table_info({name})")}
    select = (
        list(columns)
        if fields == "*"
        else [
            col.replace("*", suffix)
            for col in fields.split()
            for suffix in (("_l", "_r", "_h") if col.endswith("*") else ("",))
        ]
    )
    schema = pa.schema([(col, TYPES[columns[col]]) for col in select])
    query = f"SELECT {','.join(select)} FROM {name}"
    cursor = db.execute(query)
    target = folder / f"{name}.parquet"
    temp = target.with_suffix(".partial")
    with pq.ParquetWriter(temp, schema, compression="zstd") as writer:
        count = 0
        while rows := cursor.fetchmany(32768):
            arrays = [
                pa.array(values, type=field.type)
                for values, field in zip(zip(*rows), schema)
            ]
            writer.write_batch(pa.RecordBatch.from_arrays(arrays, schema=schema))
            count += len(rows)
    temp.replace(target)
    print(name, count, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
    source.execute("PRAGMA query_only=ON")
    source.execute("BEGIN")
    for table, projection in TABLES.items():
        extract(source, args.scratch, table, projection)
    source.close()
