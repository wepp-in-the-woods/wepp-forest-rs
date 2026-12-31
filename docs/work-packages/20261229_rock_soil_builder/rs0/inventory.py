"""Audit all RS0 relationships and summarize evidence without assigning materials."""

import argparse
import csv
import json
import os
from pathlib import Path

import duckdb
from extract import TABLES

HERE = Path(__file__).resolve().parent
# Parent edges suffice to trace each source child to exactly one legend.
KEYS = {
    "legend": ("lkey", None),
    "mapunit": ("mukey", "legend"),
    "component": ("cokey", "mapunit"),
    "corestrictions": ("corestrictkey", "component"),
    "chorizon": ("chkey", "component"),
    "chfrags": ("chfragskey", "chorizon"),
    "chtexturegrp": ("chtgkey", "chorizon"),
    "chtexture": ("chtkey", "chtexturegrp"),
    "chtexturemod": ("chtexmodkey", "chtexture"),
}
FLAGS = {
    "components": {
        "missing percentage": "comppct_r is null",
        "reported zero share": "comppct_r=0",
        "missing major status": "majcompflag is null",
        "no horizons": "horizons is null",
        "no horizons on major": "horizons is null and majcompflag='Yes'",
        "multiple restrictions": "restrictions>1",
        "multiple lithic depths": "deepest_lithic_cm>lithic_cm",
        "no lithic depth despite lithic row": "lithic_rows>0 and lithic_cm is null",
        "surface lithic without surface R": "lithic_zero and not r_zero",
        "surface R without surface lithic": "r_zero and not lithic_zero",
        "first R and lithic depths differ": "r_cm<>lithic_cm",
        "R name without master R": "r_name_only>0",
        "rock label without horizons": "rock_label and horizons is null",
        "rock label without either surface indicator": "rock_label and not (lithic_zero or r_zero)",
        "rock label with both surface indicators": "rock_label and lithic_zero and r_zero",
        "both surface indicators without label": "not rock_label and lithic_zero and r_zero",
        "buried lithic with no master R": "lithic_cm>0 and coalesce(r_rows,0)=0",
        "first top below surface": "top_cm>0",
    },
    "horizon_evidence": {
        "missing depth endpoint": "hzdept_r is null or hzdepb_r is null",
        "nonpositive interval": "hzdepb_r<=hzdept_r",
        "overlap": "previous_bottom>hzdept_r",
        "gap": "previous_bottom<hzdept_r",
        "missing K": "ksat_r is null",
        "zero K": "ksat_r=0",
        "negative K": "ksat_r<0",
        "R with reported K": "master_r and ksat_r is not null",
        "surface R with positive K": "master_r and hzdept_r=0 and ksat_r>0",
        "surface R with zero K": "master_r and hzdept_r=0 and ksat_r=0",
        "surface R with reported K": "master_r and hzdept_r=0 and ksat_r is not null",
        "missing retention endpoint": "wfifteenbar_r is null or wthirdbar_r is null",
        "retention inversion": "wfifteenbar_r>wthirdbar_r",
        "missing texture fraction": "sandtotal_r+silttotal_r+claytotal_r is null",
        "nonpositive density": "dbthirdbar_r<=0",
        "no fragment rows": "fragments is null",
        "fragment volume missing": "volumes<fragments",
        "fragment volumes exceed 100": "frag_pct>100",
        "no texture groups": "groups_n is null",
        "groups without representative": "representatives=0",
        "multiple representative groups": "representatives>1",
    },
    "units": {
        "missing share but sum 100": "status='missing_share' and total_pct=100",
        "missing share": "status='missing_share'",
        "sum below 100": "status='below_100'",
        "outcrop and rubble labels": "rock and rubble",
        "paired signals only on a different component": "rock and paired and not triple",
        "outcrop label only at zero known share": "rock and known_rock_pct=0 and known=components_n",
    },
}
STUDY = {61825, 61829, 61859, 61718, 1652136, 464804}


def write(name, header, rows):
    with open(name + ".csv", "w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def audit(db, totals):
    rows, fields, ranges = [], [], []
    for table, (key, parent) in KEYS.items():
        fk = KEYS[parent][0] if parent else None
        orphans = empty = None
        if parent:
            orphans = db.sql(
                f"select count(*) from {table} anti join {parent} using({fk})"
            ).fetchone()[0]
            empty = db.sql(
                f"select count(*) from {parent} anti join {table} using({fk})"
            ).fetchone()[0]
        n, present, unique = db.sql(
            f"select count(*), count({key}), count(distinct {key}) from {table}"
        ).fetchone()
        if orphans or n != unique or totals.get(table, n) != n:
            raise ValueError((table, n, unique, orphans, totals.get(table)))
        rows.append(
            (
                table,
                key,
                parent,
                n,
                n - present,
                present - unique,
                orphans,
                empty,
                totals.get(table),
            )
        )
        columns = db.sql(f"select * from {table}").columns
        metadata = {
            r[0]: r[1:]
            for r in db.sql(f"""
            select colphyname,uom,coldesc from mdstattabcols where tabphyname='{table}'
        """).fetchall()
        }
        counts = db.sql(
            f"select {','.join('count(' + col + ')' for col in columns)} from {table}"
        ).fetchone()
        for col, known in zip(columns, counts):
            fields.append((table, col, n, n - known, *metadata[col]))
        for col in columns:
            if col.endswith("_r") and col[:-1] + "l" in columns:
                low, high = col[:-1] + "l", col[:-1] + "h"
                checks = [f"{low}>{col}", f"{col}>{high}", f"{low}>{high}"]
                counts = db.sql(
                    "select "
                    + ",".join(f"count(*) filter ({q})" for q in checks)
                    + f" from {table}"
                ).fetchone()
                ranges.append((table, col, *counts))
    write(
        "tables",
        [
            "table",
            "key",
            "parent",
            "rows",
            "null_keys",
            "duplicates",
            "orphans",
            "parents_without_children",
            "prior_count",
        ],
        rows,
    )
    write("fields", ["table", "field", "rows", "nulls", "unit", "definition"], fields)
    write(
        "ranges",
        ["table", "field", "low_above_rep", "rep_above_high", "low_above_high"],
        ranges,
    )
    return {row[0]: row[3] for row in rows}


def summarize(db):
    def export(name, sql):
        db.sql(sql).write_csv(name + ".csv", header=True)

    export(
        "surveys",
        """
        select areasymbol, areaname, count(mukey) as units, sum(components_n) as components,
               count(*) filter(status='sum_100') as complete, count(*) filter(status='below_100') as short_sum,
               count(*) filter(status='missing_share') as missing,
               count(*) filter(rock) as rock, count(*) filter(rubble) as rubble,
               count(*) filter(surface_lithic) as lithic, count(*) filter(surface_r) as master_r,
               count(*) filter(paired) as paired, count(*) filter(triple) as triple,
               count(*) filter(label_review) as label_review, count(*) filter(other_surface) as other_surface,
               count(*) filter(buried) as buried, count(*) filter(missing_horizon) as missing_horizon
        from legend left join units using(areasymbol) group by all order by areasymbol
    """,
    )
    export(
        "survey_signals",
        """
        select areasymbol, rock_label, r_zero, lithic_zero, count(*) as components,
               count(*) filter(majcompflag='Yes') as major,
               count(*) filter(horizons is null) as no_horizons,
               count(*) filter(majcompflag='Yes' and horizons is null) as major_no_horizons
        from components group by all order by 1,2,3,4
    """,
    )
    export(
        "conductivity",
        """
        select case when master_r then 'R' when master_r is null then 'Missing' else 'Other' end as master,
               case when hzdept_r=0 then 'Surface' else 'Below' end as position_cm,
               count(*) as horizons,count(*) filter(ksat_r is null) as missing,
               count(*) filter(ksat_r=0) as zero_k,count(*) filter(ksat_r>0) as positive,
               count(*) filter(hzdepb_r<=hzdept_r) as nonpositive_thickness
        from horizon_evidence group by all order by 1,2
    """,
    )
    export(
        "shares",
        """
        select status,count(*) as units,sum(components_n) as components,count(*) filter(rock) as rock_named,
               count(*) filter(rubble) as rubble_named,count(*) filter(total_pct=100) as sql_sum_100,
               count(*) filter(total_pct=100 and known_rock_pct>0) as positive_rock_sum_100
        from units group by status order by status
    """,
    )
    export(
        "signals",
        """
        select rock_label,r_zero,lithic_zero,count(*) as components,count(distinct mukey) as units,
               count(*) filter(majcompflag='Yes') as major,count(*) filter(comppct_r>0) as positive,
               count(*) filter(horizons is null) as no_horizons,min(mukey) as example
        from components group by all order by 1,2,3
    """,
    )
    export(
        "restrictions",
        """
        select reskind,count(*) as records,count(distinct cokey) as components,
               count(*) filter(resdept_r=0) as surface,count(*) filter(resdept_r>0) as buried,
               count(*) filter(resdept_r<0) as negative,count(*) filter(resdept_r is null) as unknown_depth,
               min(corestrictkey) as example from corestrictions group by reskind order by records desc,reskind
    """,
    )
    export(
        "labels",
        """
        select compname, count(*) as components,count(*) filter(rock_label) as named,
               count(*) filter(r_zero) as surface_r,count(*) filter(lithic_zero) as surface_lithic,
               count(*) filter(r_zero and lithic_zero) as paired,min(mukey) as example
        from components where rock_label or r_zero or lithic_zero or rubble_label
        group by compname order by components desc,compname
    """,
    )
    reviews = []
    keys = set(STUDY)
    keys.update(
        r[0]
        for r in db.sql(
            "select min(mukey) from components group by rock_label,r_zero,lithic_zero"
        ).fetchall()
    )
    for table, tests in FLAGS.items():
        source = (
            table
            if table != "horizon_evidence"
            else "horizon_evidence join component using(cokey)"
        )
        key = {"units": "mukey", "components": "cokey", "horizon_evidence": "chkey"}[
            table
        ]
        for label, expr in tests.items():
            count, units, mu, first = db.sql(f"""
                select count(*),count(distinct mukey),min(mukey),first({key} order by mukey,{key})
                from {source} where {expr}
            """).fetchone()
            reviews.append((table, label, count, units, mu, first))
            if mu is not None:
                keys.add(mu)
    write(
        "checks",
        ["level", "screen", "rows", "map_units", "first_mukey", "first_key"],
        reviews,
    )
    group = ",".join(map(str, sorted(keys)))
    export(
        "example_horizons",
        f"""
        select mukey,cokey,chkey,hzname,desgnmaster,hzdept_r,hzdepb_r,ksat_r,wthirdbar_r,wfifteenbar_r
        from chorizon join component using(cokey) where mukey in ({group})
        order by mukey,cokey,hzdept_r,chkey
    """,
    )
    export(
        "example_restrictions",
        f"""
        select mukey,cokey,corestrictkey,reskind,resdept_r,reshard
        from corestrictions join component using(cokey) where mukey in ({group})
        order by mukey,cokey,resdept_r,corestrictkey
    """,
    )
    export(
        "examples",
        f"""
        select areasymbol,mukey,muname,cokey,compname,compkind,comppct_r,majcompflag,
               rock_label,rubble_label,horizons,r_cm,restrictions,lithic_cm,r_k,missing_k
        from components join mapunit using(mukey)
        where mukey in ({group}) order by mukey,comppct_r desc,cokey
    """,
    )


def run(scratch, results, totals):
    db = duckdb.connect(config={"threads": 4, "memory_limit": "5GB"})
    for name in TABLES:
        db.read_parquet(str(scratch / "raw" / (name + ".parquet"))).create_view(name)
    results.mkdir(parents=True, exist_ok=True)
    os.chdir(results)
    counts = audit(db, totals)
    if (
        db.sql("select count(distinct areasymbol) from legend").fetchone()[0]
        != counts["legend"]
    ):
        raise ValueError("survey symbol missing or repeated")
    db.execute((HERE / "evidence.sql").read_text())
    for table, source, key in [
        ("units", "mapunit", "mukey"),
        ("components", "component", "cokey"),
        ("horizon_evidence", "chorizon", "chkey"),
    ]:
        expected = counts[source]
        if db.sql(f"select count(*),count(distinct {key}) from {table}").fetchone() != (
            expected,
            expected,
        ):
            raise ValueError(f"join changed {source} keys")
        db.sql(f"select * from {table} order by {key}").write_parquet(
            str(scratch / (table + ".parquet")), compression="zstd"
        )
    summarize(db)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("counts", type=Path)
    args = parser.parse_args()
    run(
        args.scratch.resolve(),
        args.results.resolve(),
        json.loads(args.counts.read_text()),
    )
