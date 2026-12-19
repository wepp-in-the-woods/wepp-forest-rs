"""Derive fixed hourly controls from the private inventory, preserving state."""

import datetime as dt
import json
import re
import sys
from pathlib import Path

from bench import copy, inventory, save


def climate(path, years):
    lines = path.read_text().splitlines(keepends=True)
    lines[4], n = re.subn(r"\b100\b", str(years), lines[4])
    assert n == 1
    days = {}
    for line in lines[15:]:
        if line.strip():
            d, m, y = map(int, line.split()[:3])
            assert dt.date(y, m, d).toordinal() == len(days) + 1
            days[y, m, d] = line[12:]
    assert len(days) == 36524
    result = lines[:15]
    for ordinal in range(1, dt.date(years, 12, 31).toordinal() + 1):
        date = dt.date.fromordinal(ordinal)
        y, m, d = date.year, date.month, date.day
        key = (1 + (y - 1) % 100, m, d)
        if key not in days:
            assert key == (100, 2, 29)
            key = (100, 2, 28)
        result.append(f"{d:3}{m:3}{y:6}" + days[key])
    return "".join(result)


def management(path, years):
    text = path.read_text()
    prefix, slots = text.split("100 # number of years in each rotation\n")
    assert "1 # number of times the rotation is repeated" in prefix
    assert "100 # sim_years" in prefix
    rows = slots.strip("\n").splitlines(keepends=True)
    assert len(rows) == 200
    result = prefix.replace("100 # sim_years", f"{years} # sim_years")
    result += f"{years} # number of years in each rotation\n"
    for i in range(years):
        slot, index = rows[2 * (i % 100) : 2 * (i % 100) + 2]
        assert slot.split()[0] == "1" and "yearly index" in index
        result += re.sub(r"<Year: \d+", f"<Year: {i + 1}", slot) + index.rstrip() + "\n"
    return result


def derive(w):
    src = w / "full"
    original = json.loads((w / "full.json").read_text())
    assert original == inventory(src)
    assert len({original[f"p{i}.cli"] for i in range(1, 18)}) == 1
    climates = {n: climate(src / "p1.cli", n) for n in (7, 1000)}
    for name, count in [("long", 17), ("short", 16), ("skew", 16)]:
        dest = w / name
        dest.mkdir()
        for f in ["gwcoeff.txt", "pmetpara.txt", "snow.txt", "wepp_ui.txt"]:
            copy(src / f, dest / f)
        for i in range(1, count + 1):
            p = f"p{i}"
            for ext in (".slp", ".sol"):
                copy(src / (p + ext), dest / (p + ext))
            if name == "skew" and i == 1:
                for ext in (".run.toml", ".man", ".cli"):
                    copy(src / (p + ext), dest / (p + ext))
                continue
            years = 1000 if name == "long" else 7
            ctl = p + ".run.toml"
            (dest / ctl).write_text(
                (src / ctl).read_text().replace("years = 100", f"years = {years}")
            )
            (dest / (p + ".cli")).write_text(climates[years])
            (dest / (p + ".man")).write_text(management(src / (p + ".man"), years))
        save(w / (name + ".json"), inventory(dest))


if __name__ == "__main__":
    derive(Path(sys.argv[1]))
