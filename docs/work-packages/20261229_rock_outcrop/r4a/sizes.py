"""Annual compressed bytes plus one equal share of each pass's fixed overhead."""

import sys
from pathlib import Path

import pandas as pd
from freeze import R4


def sizes(root):
    blocks = pd.read_csv(root / "blocks.csv.gz")
    inventory = pd.read_csv(root / "inventory.csv")
    days = pd.read_csv(R4 / "activity.csv")
    key = ["arm", "hill"]
    assert (blocks.groupby(key).size() == 24).all()
    assert not blocks.duplicated(key + ["year"]).any()
    blocks = blocks.merge(inventory[key + ["file_bytes"]], on=key, validate="m:1")
    blocks = blocks.merge(days[key + ["ofes"]], on=key, validate="m:1")
    fixed = blocks.file_bytes - blocks.groupby(key).stored.transform("sum")
    assert fixed.gt(0).all()
    blocks["KiB"] = (blocks.stored + fixed / 24) / 1024
    summaries = []
    for (arm, ofes), g in pd.concat([blocks, blocks.assign(ofes=0)]).groupby(
        ["arm", "ofes"]
    ):
        b = g.KiB
        assert abs(b.sum() * 1024 - g.drop_duplicates("hill").file_bytes.sum()) < 1e-5
        summaries.append(
            [
                arm,
                ofes,
                g.hill.nunique(),
                len(g),
                b.mean(),
                b.median(),
                b.quantile(0.9),
                b.quantile(0.95),
                b.max(),
                g.raw.mean() / 1024,
                g.stored.mean() / 1024,
                g.raw.sum() / g.stored.sum(),
                b.mean() * 46000 / 2**20,
            ]
        )
    out = pd.DataFrame(
        summaries,
        columns=[
            "arm",
            "ofes",
            "hills",
            "years",
            "mean_kib",
            "median_kib",
            "p90_kib",
            "p95_kib",
            "max_kib",
            "raw_kib",
            "stored_kib",
            "ratio",
            "gib_46k",
        ],
    )
    out.to_csv(root / "sizes.csv", index=False, float_format="%.10g")
    print(out.round(2).to_string(index=False))


if __name__ == "__main__":
    sizes(Path(sys.argv[1]))
