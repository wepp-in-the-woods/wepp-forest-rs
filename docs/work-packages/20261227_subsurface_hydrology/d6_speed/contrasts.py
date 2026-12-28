"""Re-read pinned D6 output and measure the scientific consequence of coarsening."""

import csv
import sys
from pathlib import Path

import pandas as pd
from build_speed import D6, HERE, digest
from run_speed import TABLE

# isort: split
from results import load, save

COUPLED = Path("/workdir/scratch/forest-coupled.JQmX9iGq")
FIELDS = ["surface", "lateral", "base", "delivery", "et", "basal"]


def inventory():
    for directory, table, grids in [
        (D6, TABLE, {"source"}),
        (COUPLED, HERE.parent / "d6_coupled", {"equal", "flux"}),
    ]:
        with (table / "records.csv").open() as stream:
            for row in csv.DictReader(stream):
                if row["grid"] not in grids or row.get("opening_only") == "True":
                    continue
                b, h, m = row["basin"], row["hill"], row["mode"]
                home = directory / row["grid"] / b / h / m / row["arm"]
                if (home / "exit").read_text().strip() != "0":
                    assert (row["grid"], b, h, m, row["arm"]) == (
                        "source",
                        "blackwood",
                        "21",
                        "S",
                        "candidate",
                    )
                    home = D6 / "retry" / b / h / m / row["arm"]
                assert (home / "exit").read_text().strip() == "0"
                dst = home / "hills" / h
                for field, f in [
                    ("wat", "interchange/H.wat.parquet"),
                    ("pass", "interchange/H.pass.parquet"),
                    ("hbp", f"H{h}.hbp"),
                ]:
                    assert digest(dst / f) == row[field], (home, field)
                yield row, home


def reduce(root):
    tables = {}
    entries = list(inventory())
    assert len(entries) == 310
    for row, home in entries:
        if row["mode"] != "D" or row["arm"] != "candidate":
            continue
        b, h = row["basin"], int(row["hill"])
        if (b, h) not in [
            ("cedar", 381),
            ("cedar", 681),
            ("blackwood", 101),
            ("blackwood", 161),
            ("blackwood", 561),
        ]:
            continue
        work = root / "audit" / Path(*home.parts[-5:])
        work.mkdir(parents=True, exist_ok=True)
        for name in ["err", "hills"]:
            if not (work / name).exists():
                (work / name).symlink_to(home / name)
        load(work)
        daily = pd.read_parquet(work / "daily.parquet")
        tables[b, h, row["grid"]] = daily.loc[
            "1982" : "2002" if b == "cedar" else "2025"
        ]
    assert len(tables) == 15
    rows, events = [], []
    for (b, h, g), x in sorted(tables.items()):
        ref = tables[b, h, "equal"]
        assert x.index.equals(ref.index)
        meta = {"basin": b, "hill": h, "grid": g}
        last = "1997-01-01" if b == "blackwood" else "1999-11-25"
        delta = x - ref
        row = {**meta, **x[FIELDS].groupby(x.index.year).sum().mean().to_dict()}
        row["summer_et"] = (
            x.et[x.index.month.isin([7, 8, 9])].sum() / x.index.year.nunique()
        )
        row["sept30_stock"] = x.stock[(x.index.month == 9) & (x.index.day == 30)].mean()
        for key in ["surface", "peak", "delivery", "stock"]:
            idx = delta[key].abs().idxmax()
            row["max_delta_" + key] = delta[key][idx]
            row["date_" + key] = idx.date() if delta[key][idx] != 0 else ""
        rows.append(row)
        events.append(
            {
                **meta,
                "date": last,
                "opening_stock": x.stock.shift()[last],
                **x.loc[
                    last,
                    [
                        "rain_melt",
                        "surface",
                        "peak",
                        "hour",
                        "lateral",
                        "base",
                        "delivery",
                        "et",
                        "stock",
                    ],
                ].to_dict(),
            }
        )
    save(pd.DataFrame(rows), root / "contrasts.csv")
    save(pd.DataFrame(events), root / "floods.csv")
    print("300 original histories and 10 matched refinements verified")


if __name__ == "__main__":
    reduce(Path(sys.argv[1]).resolve())
