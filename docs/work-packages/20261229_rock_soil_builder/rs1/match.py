import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
work = Path(sys.argv[1])
d = duckdb.connect(config={"threads": 4, "memory_limit": "6GB"})
for t in ("assessed", "mixtures", "layers"):
    d.read_parquet(str(work / (t + ".parquet"))).create_view(t)
d.execute((HERE / "donors.sql").read_text())
for t in ("pool", "targets", "train", "comparison", "availability"):
    print(t, d.sql(f"select count(*) from {t}").fetchone(), flush=True)
for t in ("comparison", "availability"):
    d.sql(f"select * from {t} order by 1").write_parquet(
        str(work / (t + ".parquet")), compression="zstd"
    )
print(
    d.sql(
        "select count(distinct areasymbol),count(local_key),count(external_key),count(group_key),min(universal_key) from comparison"
    ).fetchall()
)
print(
    d.sql(
        "select count(*),count(local_key),countif(external_match),countif(hydgrp is not null),countif(taxorder is not null) from availability where material='no soil horizons'"
    ).fetchall()
)
print(d.sql("select count(*),count(distinct areasymbol) from train").fetchall())
