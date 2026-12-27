"""Signed adjacent-grid differences on identical periods and physical areas."""

import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from planes_run import home, jobs


def compare(work):
    data = pd.concat(
        pd.read_csv(work / filename) for filename in ("planes.csv", "half.csv")
    ).set_index("run")
    events = pd.concat(
        pd.read_csv(work / filename) for filename in ("storms.csv", "half_events.csv")
    ).set_index(["run", "date"])
    changes = []
    days = []
    pulse = []
    for b in ["cedar", "blackwood"]:

        def series(t, s, c, b=b):
            return f"{t}-{s}/{b}/D-room-{c}"

        for factor, seq in [
            ("soil", [series(1, 8, c) for c in [20, 40, 80]]),
            ("soil_half", [series(0.5, 8, c) for c in [40, 80, 160]]),
            ("surface1", [series(t, 8, 80) for t in [1, 0.5]]),
            ("surface2_half", [series(t, 8, 40) for t in [1, 0.5]]),
            ("surface4", [series(t, 8, 20) for t in [2, 1]]),
            ("surface2", [series(t, 8, 40) for t in [2, 1]]),
            ("time", [series(1, n, 40) for n in [4, 8, 16, 60, 120]]),
        ]:
            for old, new in pairwise(seq):
                row = {"basin": b, "factor": factor, "old": old, "new": new}
                if not factor.startswith("soil"):
                    assert data.at[old, "deck"] == data.at[new, "deck"]
                cols = [
                    "surface",
                    "lateral",
                    "delivery",
                    "base",
                    "et",
                    "basal",
                    "uptake",
                    "jas_et",
                    *[f"stock_{i}" for i in (0, 20, 40, 60)],
                ]
                delta = data.loc[new, cols] - data.loc[old, cols]
                changes.append({**row, **delta.to_dict()})
                for date, prior in events.loc[old].iterrows():
                    pulse.append(
                        {
                            **row,
                            "date": date,
                            **(events.loc[(new, date)] - prior).to_dict(),
                        }
                    )
                a, z = (
                    pd.read_parquet(work / key / "summary.parquet")
                    for key in (old, new)
                )
                assert a.index.equals(z.index)
                for c in ["surface", "lateral", "base", "et", "soil"]:
                    diff = z[c] - a[c]
                    idx = diff.abs().idxmax()
                    days.append(
                        {
                            **row,
                            "quantity": c,
                            "date": idx.date(),
                            "prior": a.at[idx, c],
                            "value": z.at[idx, c],
                            "max_abs": abs(diff[idx]),
                            "full_delta": diff.sum() if c != "soil" else diff.iloc[-1],
                        }
                    )
    for name, rows in [
        ("increments", changes),
        ("event_steps", pulse),
        ("daily", days),
    ]:
        pd.DataFrame(rows).to_csv(
            work / f"{name}.csv", index=False, float_format="%.12g"
        )


def stages(work):
    base = work.parent / "d5b"
    rows = []
    for j in jobs():
        if j[-1]:
            continue
        src = home(base, j)
        dst = home(work, j)
        row = {"run": str(dst.relative_to(work))}
        for name, path in [
            ("hbp", "H1.hbp"),
            ("wat", "interchange/H.wat.parquet"),
            ("pass", "interchange/H.pass.parquet"),
        ]:
            row[name] = (src / "hills/1" / path).read_bytes() == (
                dst / "hills/1" / path
            ).read_bytes()
        a, z = (pd.read_parquet(p / "summary.parquet") for p in (src, dst))
        assert a.index.equals(z.index)
        for k in ["surface", "lateral", "base", "et", "soil"]:
            diff = z[k] - a[k]
            idx = diff.abs().idxmax()
            row[k] = diff[idx]
            if diff[idx] != 0:
                row[k + "_day"] = idx.date()
        rows.append(row)
    pd.DataFrame(rows).to_csv(
        work / "cold_impact.csv", index=False, float_format="%.12g"
    )


def receiver(work):
    rows = []
    for stage in ["before", "after"]:
        text = (work.parent / f"cold-{stage}.log").read_text()
        assert "2 passed; 0 failed" in text
        for line in text.splitlines():
            if "CASE," in line:
                rows.append([stage, *line.split("CASE,")[1].split(",")])
    assert len(rows) == 128
    data = pd.DataFrame(
        rows,
        columns=[
            "stage",
            "distributed",
            "bottom_mm",
            "fin_m",
            "ice",
            "basal_m",
            "return_m",
            "excess_m",
            "error_m",
        ],
    )
    assert (
        data.query('stage=="after"').excess_m.astype(float) <= 8 * np.finfo("f").eps
    ).all()
    data.to_csv(work / "receiver.csv", index=False)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    compare(work)
    receiver(work)
    stages(work)
