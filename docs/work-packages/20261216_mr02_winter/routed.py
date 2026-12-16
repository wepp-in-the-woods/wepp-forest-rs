"""Run from the repository root with PyArrow and the saved parent binary."""

import csv
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq
from replay import examples, generate


def history(folder, binary):
    folder.mkdir(parents=True)
    hill = generate(folder, (-0.5, -2), storm=(90, 3))
    # A final 12-hour snow starting in slot 14 leaves one hour pending.
    climate = folder / "p1.cli"
    rows = climate.read_text().splitlines()
    rows[-1] = "31 12 1 12 12 0.5 1 -2 -2 0 0 0 -2"
    climate.write_text("\n".join(rows) + "\n")
    deck = (examples / "pw0.run.toml").read_text()
    deck = deck.replace("../delicate-game", str(examples.parent / "delicate-game"))
    deck = deck.replace("../../tests", str(Path("tests").resolve()))
    deck += "\n[inputs.snow]\nrst=-1\nnewsnw=100\nssd=250\n"
    for name in ("pw0.str", "pw0.chn", "pw0.slp", "chan.inp"):
        (folder / name).write_bytes((examples / name).read_bytes())
    watershed = folder / "pw0.run.toml"
    watershed.write_text(deck)
    out = folder / "output"
    with (folder / "log").open("w") as log:
        for args in [("hillslopes", out, hill), ("watershed", watershed, out)]:
            subprocess.run([binary, *args], stderr=log, check=True)
    return out


root = Path(sys.argv[1]).resolve()
parent = history(root / "parent", sys.argv[2])
revised = history(root / "revised", "target/release/wepp-forest-rs")
assert (revised.parent / "log").read_text().count("pending_winter_m=0.001 ") == 2


def read(folder, table):
    rows = pq.read_table(folder / "interchange" / f"{table}.parquet").to_pylist()
    assert [(r["year"], r["julian"]) for r in rows] == [(1, j) for j in range(1, 366)]
    return [{k.replace(" (mm)", "").replace("-", " "): v for k, v in r.items()} for r in rows]


for table, fields in [
    ("H.wat", ["P", "RM", "Snow Water", "QOFE", "frozwt"]),
    ("chnwb", ["P", "RM", "Snow Water", "QOFE", "frozwt"]),
    ("chanwb", ["Inflow (m^3)", "Outflow (m^3)", "Balance (m^3)"]),
]:
    a, b = read(parent, table), read(revised, table)
    for field in fields:
        first = next((j for j in range(365) if a[j][field] != b[j][field]), None)
        j = max(range(365), key=lambda i: abs(b[i][field] - a[i][field]))
        print(table, field, "first", first + 1 if first is not None else None,
              "max on", j + 1, a[j][field], b[j][field],
              "totals" if field not in {"Snow Water", "frozwt"} else "closing",
              *[sum(r[field] for r in rows) if field not in {"Snow Water", "frozwt"}
                else rows[-1][field] for rows in (a, b)])
    if table == "chanwb":
        continue
    assert [b[i]["P"] for i in (23, 24, 364)] == [60, 30, 11]
    assert b[23]["QOFE"] > 0
    if table == "chnwb":
        assert b[24]["frozwt"] > 0
    stock = lambda r: sum(r.get(k, 0) for k in
                          ["Total Soil Water", "frozwt", "Snow Water", "InterceptionStorage"])
    errors = []
    for last, r in zip(b, b[1:]):
        phase = last["Snow Water"] + r["P"] - r["RM"] - r["Snow Water"]
        assert abs(phase) <= 4 * 24 * 2**-23 * (last["Snow Water"] + r["P"])
        supply = stock(last) + r["P"] + r["UpStrmQ"] + r["SubRIn"]
        losses = sum(r[k] for k in ["QOFE", "Ep", "Es", "Er", "Dp", "latqcc"])
        errors.append(supply - stock(r) - losses)
        assert abs(errors[-1]) <= 24 * 4 * 2**-23 * supply
    print(table, "maximum local residual mm", max(map(abs, errors)))

with (revised / "sediment_budget.csv").open() as stream:
    budget = list(csv.DictReader(stream))
    assert len(budget) == 365
    print("revised outlet kg", sum(float(r["outlet_kg"]) for r in budget))
