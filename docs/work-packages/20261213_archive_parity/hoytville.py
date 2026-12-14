"""Verify the single-OFE 1605 counterfactual and matched Forest samples."""
import csv
from datetime import date, timedelta
from pathlib import Path
from struct import pack, unpack
import sys


def single(value):
    return unpack("f", pack("f", float(value)))[0]


def read(mode, model):
    # V is INFPAR, X is balance entry and I is the daily DRAIN inlet.
    # Native I immediately follows the dated X for this OFE.
    rows = {tag: {} for tag in "VXIBCGNRDS"}
    path = Path(sys.argv[1], mode, "1605", model, "log")
    with path.open() as stream:
        for line in stream:
            fields = line.split()
            if not fields:
                continue
            tag = fields[0]
            if tag not in rows and tag not in ("J", "K"):
                continue
            values = list(map(single, fields[1:]))
            if tag in ("J", "X"):
                day = tuple(values[:2])
                cohort = 0
            if tag == "J":
                continue
            if tag == "K":
                water = values
                continue
            if tag == "S":
                if model == "forest":
                    key = int(values.pop(0))
                else:
                    key = 1 + len(rows["S"])
            elif tag == "I":
                key = day
                assert len(values) == 61
            elif tag == "B" and model == "rust":
                cohort += 1
                key = (*day, cohort)
                values = water + values
            else:
                n = {"N": 3, "G": 5, "R": 5, "C": 3}.get(tag, 2)
                key, values = tuple(values[:n]), values[n:]
            if tag in ("X", "I"):
                assert key not in rows[tag]
            rows[tag][key] = values
    first = date(2014, 1, 1)
    days = [first + timedelta(days=i) for i in range(1826)]
    for tag in ("X", "I", "D" if model == "forest" else "V"):
        assert list(rows[tag]) == [(d.year, d.timetuple().tm_yday) for d in days]
    return rows


def check_tile(mode, depths):
    # WAT loses precision. Use Forest DRAIN directly, then apply Rust's
    # conversion to mm and read the CSV back into single precision.
    path = Path(sys.argv[1], mode, "1605", "rust", "daily.csv")
    with path.open() as stream:
        rust = {(2013 + int(row["simulation_year"]), int(row["julian_day"])): single(row["tile_mm"])
                for row in csv.DictReader(stream) if row["ofe"] == "1"}
    forest = {key: single(row[0] * 1000) for key, row in depths.items()}
    assert rust.keys() == forest.keys() and len(rust) == 1826
    differences = [day for day in rust if rust[day] != forest[day]]
    print(mode, "tile totals (mm)", sum(forest.values()), sum(rust.values()), differences)
    expected = [] if mode in ("air", "revised") else [(2016, 134), (2016, 149), (2016, 172)]
    assert differences == expected


native = read("parent", "forest")
for event in [(2014, 3, 2, 1, 1), (2015, 333, 3, 1, 1)]:
    print("FRZNG", event, native["G"][event], native["R"][event])
print("TMPADJ", native["N"][2014, 11, 9])
for event in [(2014, 223, 1), (2018, 239, 1)]:
    row = native["C"][event]
    # Native B includes standing residue flattened after the decay step.
    print("DECOMP", event, row, "ridge before flattening", single(row[6] * row[7]))

jan = (2016, 14)
may = (2016, 134)
for mode in ("parent", "jan14", "air", "revised"):
    rust = read(mode, "rust")
    check_tile(mode, native["D"])
    assert native["S"].keys() == rust["S"].keys() == {1, 2}
    for layer, values in native["S"].items():
        assert values == rust["S"][layer][:3]
        assert values[2] != rust["S"][layer][3]
    print(mode, "initial layer and inverse", rust["S"][1])
    unequal_porosity = sum(v[0] != native["V"][k][0] for k, v in rust["V"].items())
    print(mode, "unequal AVPOR", unequal_porosity)
    assert unequal_porosity == (0 if mode in ("air", "revised") else 857)
    for tag, event in [("V", (2014, 1)), ("V", (2014, 222)), ("B", (2014, 223, 1))]:
        print(mode, tag, event, rust[tag][event])
    pairs = [(v, rust["I"][key]) for key, v in native["I"].items()]
    print(mode, "matched inlets", sum(a == b for a, b in pairs),
          "matched layer 3", sum(a[21] == b[21] for a, b in pairs))
    print(mode, "January stocks", rust["X"][jan][2:4],
          "May layer 3", rust["I"][may][21])
    assert (native["X"][jan] == rust["X"][jan]) == (mode in ("jan14", "revised"))
    unequal = [i for i, (a, b) in enumerate(zip(native["I"][may], rust["I"][may])) if a != b]
    assert unequal == ([21] if mode in ("parent", "jan14") else [])
    if mode == "revised":
        assert all(a[21] == b[21] for a, b in pairs)
