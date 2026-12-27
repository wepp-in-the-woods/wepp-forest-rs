"""Crossed contrasts, matched calendar masks and pass checks."""

import sys
from pathlib import Path

import pandas as pd
from replay_panel import ARMS, IDS

# isort: split
# Import the fixed N5 calendar and the same comparison routines as the controls.
import results
from hills import calendar, read
from results import flights, summary


def segmentation(work, out):
    rows = []
    for home in sorted((work / "uniform").iterdir()):
        m, k, n = home.name.split("-")
        (home / "output").mkdir(exist_ok=True)
        link = home / "output/H1.hbp"
        if not link.exists():
            link.hardlink_to(home / "hills/1/H1.hbp")
        x, au, _, _ = read(home, 1, calendar("cedar"), False)
        assert au["area"] == 12800 and au["ofes"] == int(n)
        x /= au["area"]
        x["delivery"] = x.surface + x.lateral + x.base
        for window, start, stop, years in [
            ("annual", "1982", "2002", 21),
            ("oct", "1994-10-26", "1994-10-27", 1),
            ("nov", "1999-11-25", "1999-11-25", 1),
        ]:
            y = x.loc[start:stop]
            row = {
                "mode": m,
                "arm": k,
                "n": int(n),
                "window": window,
                "peak": y.delivery.max(),
                "peak_day": y.delivery.idxmax().date(),
                "pass_sha": au["pass_sha256"],
            }
            row.update(
                (
                    y[
                        [
                            "precip",
                            "liquid",
                            "surface",
                            "lateral",
                            "base",
                            "delivery",
                            "deep",
                            "et",
                        ]
                    ].sum()
                    / years
                ).to_dict()
            )
            rows.append(row)
    assert len(rows) == 96
    pd.DataFrame(rows).sort_values(["mode", "window", "n", "arm"]).to_csv(
        out / "uniform.csv", index=False, float_format="%.10g"
    )


def effects(work, out):
    rows = []
    for b in IDS:
        for m in "DS":
            data = {
                k: pd.read_parquet(work / "daily" / b / f"{m}-{k}/land.parquet")
                for k in ["same", *ARMS]
            }
            for k, ref in [
                ("share", "same"),
                ("wait", "same"),
                ("both", "share"),
                ("both", "wait"),
                ("both", "same"),
            ]:
                x, y = data[k], data[ref]
                change = x.delivery - y.delivery
                j = change.abs().idxmax()
                rows.append(
                    {
                        "basin": b,
                        "mode": m,
                        "arm": k,
                        "ref": ref,
                        "date": j.date(),
                        "sim": x.delivery[j],
                        "control": y.delivery[j],
                        "delta": change[j],
                        "total": change.sum(),
                        "max_p": (x.precip - y.precip).abs().max(),
                        "max_swe": (x.swe - y.swe).abs().max(),
                    }
                )
    summary.save(out, "effects", rows)


if __name__ == "__main__":
    terrain, work, out = map(Path, sys.argv[1:4])
    segmentation(work, out)
    if len(sys.argv) == 4:
        results.ARMS = summary.ARMS = flights.ARMS = [
            "archive",
            "active",
            "same",
            *ARMS,
        ]
        summary.REF.update(same="active", share="same", wait="same", both="same")
        summary.DATES["cedar"] = ["1994-10-26", *summary.DATES["cedar"]]
        summary.summarize(work, out)
        flights.sample(terrain, work, out)
        results.seasons(work, out)
        effects(work, out)
