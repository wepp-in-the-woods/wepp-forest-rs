"""Independent SQLite and standard-library checks of published RS0 counts."""

import csv
import itertools
import sqlite3
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with name.open(newline="") as stream:
        return list(csv.DictReader(stream))


def equal(actual, expected, context):
    if actual != expected:
        raise ValueError((context, actual, expected))


def check(source, results):
    def rows(table):
        return read(results / (table + ".csv"))

    db = sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    for row in rows("tables"):
        name = row["table"]
        if not name.isidentifier():
            raise ValueError(name)
        n = db.execute(f"select count(*) from {name}").fetchone()[0]
        equal(n, int(row["rows"]), name)
        for field in ["orphans", "duplicates", "null_keys"]:
            equal(int(row[field] or 0), 0, (name, field))

    for previous, current in zip(
        read(HERE.parent / "scope.csv"), rows("shares"), strict=True
    ):
        equal(current, {key: previous[key] for key in current}, "planning scope")

    # Independent sets of keys from the source. No use of the Parquet reductions.
    lithic = {
        key
        for (key,) in db.execute("""
        select cokey from corestrictions where reskind='Lithic bedrock' and resdept_r=0
    """)
    }
    surface = {
        key
        for (key,) in db.execute("""
        select cokey from chorizon where hzdept_r=0 and upper(trim(desgnmaster))='R'
    """)
    }
    combos = {k: 0 for k in itertools.product([False, True], repeat=3)}
    survey_for = dict(
        db.execute("select mukey, areasymbol from mapunit join legend using(lkey)")
    )
    by_area = Counter()
    triple = set()
    for key, unit, name in db.execute("select cokey,mukey,compname from component"):
        k = (
            (name or "").strip().lower().startswith("rock outcrop"),
            key in surface,
            key in lithic,
        )
        combos[k] += 1
        by_area[survey_for[unit], k] += 1
        if all(k):
            triple.add(unit)
    for row in rows("signals"):
        key = tuple(
            row[col] == "true" for col in ["rock_label", "r_zero", "lithic_zero"]
        )
        equal(int(row["components"]), combos.pop(key), key)
    equal(combos, {}, "signal cells")
    for row in rows("survey_signals"):
        key = tuple(
            row[col] == "true" for col in ["rock_label", "r_zero", "lithic_zero"]
        )
        code = row["areasymbol"]
        equal(int(row["components"]), by_area.pop((code, key)), (code, key))
    equal(by_area, {}, "remaining survey combinations")
    surveys = rows("surveys")
    equal(sum(int(r["triple"]) for r in surveys), len(triple), "three indicators")
    expected = dict(
        db.execute("""
        select l.areasymbol,count(*) from mapunit m join legend l on m.lkey=l.lkey group by 1
    """)
    )
    for row in surveys:
        code = row["areasymbol"]
        equal(
            sum(int(row[f]) for f in ["complete", "short_sum", "missing"]),
            expected.pop(code),
            code,
        )
    equal(expected, {}, "remaining surveys")

    examples = rows("examples")
    for unit, group in itertools.groupby(examples, lambda r: int(r["mukey"])):
        actual = [
            (int(r["cokey"]), r["compname"], r["comppct_r"], r["r_cm"], r["lithic_cm"])
            for r in group
        ]
        expected = db.execute(
            """
          select c.cokey,coalesce(c.compname,''),coalesce(cast(comppct_r as text),''),
          coalesce(cast((select min(hzdept_r) from chorizon where cokey=c.cokey
                     and upper(trim(desgnmaster))='R') as text),''),
          coalesce(cast((select min(resdept_r) from corestrictions where cokey=c.cokey
                     and reskind='Lithic bedrock') as text),'')
          from component c where mukey=? order by comppct_r desc,cokey
        """,
            (unit,),
        ).fetchall()
        equal(actual, expected, unit)
    for source_table, output_table, pk in [
        ("chorizon", "example_horizons", "chkey"),
        ("corestrictions", "example_restrictions", "corestrictkey"),
    ]:
        data = rows(output_table)
        fields = list(data[0])
        if not all(x.isidentifier() for x in fields):
            raise ValueError(fields)
        units = sorted({int(row["mukey"]) for row in examples})
        query = (
            f"select {','.join(fields)} from {source_table} join component using(cokey) "
            f"where mukey in ({','.join('?' for _ in units)}) order by {pk}"
        )
        expected = [
            [str(v) if v is not None else "" for v in row]
            for row in db.execute(query, units)
        ]
        actual = [list(row.values()) for row in sorted(data, key=lambda r: int(r[pk]))]
        equal(len(actual), len(expected), source_table)
        for a, b in zip(actual, expected, strict=True):
            equal(a, b, source_table)
    db.close()
    print(
        f"Verified source tables, scope, surface signals, {len(surveys)} surveys and {len(examples)} example components."
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
