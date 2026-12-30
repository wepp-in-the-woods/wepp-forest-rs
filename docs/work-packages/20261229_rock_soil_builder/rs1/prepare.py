"""Preserve the RS0 projection and add two native builder inputs."""

import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent


def prepare(source, work):
    d = duckdb.connect(config={"threads": 4, "memory_limit": "6GB"})
    for t in (
        "components",
        "units",
        "horizon_evidence",
        "raw/component",
        "raw/chorizon",
        "raw/corestrictions",
    ):
        d.read_parquet(str(source / (t + ".parquet"))).create_view(t.split("/")[-1])
    d.read_parquet(str(work / "chorizon.parquet")).create_view("supplement")
    d.execute((HERE / "material.sql").read_text())
    for t, key in [("assessed", "cokey"), ("mixtures", "mukey"), ("layers", "chkey")]:
        print(
            t,
            d.sql(f"select count(*),count(distinct {key}) from {t}").fetchone(),
            flush=True,
        )
        d.sql(f"select * from {t} order by {key}").write_parquet(
            str(work / (t + ".parquet")), compression="zstd"
        )
    print(
        d.sql(
            "select outcome,count(*) from assessed group by 1 order by 2 desc"
        ).fetchall()
    )


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
