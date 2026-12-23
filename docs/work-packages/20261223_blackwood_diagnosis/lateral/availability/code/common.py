"""Blackwood histories on the original weather. Run from a new study directory."""

import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
cal = Path(sys.argv[2]).resolve()
diag = repo / "docs/work-packages/20261223_blackwood_diagnosis"
lat = diag / "lateral"
sys.path.insert(0, str(lat))
from series import SPRING, DATES, SCORED, COLUMNS, FACT, PASS, SITES  # noqa: F401, I001
from extract import read  # noqa: F401
from standard import digest  # noqa: F401
from study import flow, center, DAY, S8  # noqa: F401

work = Path.cwd()
dest = work / "results"
dest.mkdir(exist_ok=True)
models = ["F", "S10", "S25", "D10", "D25", "C10", "C25"]


def run(m):
    d = {
        "S10": cal / "spring",
        "D10": cal / "spring",
        "D25": cal / "lateral/D25",
        "S25": cal / "lateral/K25",
    }
    return (
        d.get(m, work / m)
        / "full"
        / ("standard" if m.startswith("S") else "distributed")
    )


def save(df, name, index=False):
    df.to_csv(
        dest / (name + ".csv"),
        index=index,
        float_format="%.12g",
        date_format="%Y-%m-%d",
    )
