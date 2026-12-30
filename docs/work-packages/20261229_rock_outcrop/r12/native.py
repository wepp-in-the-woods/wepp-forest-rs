"""Compare the same archived climate on hills 741 and 822. Native rows have five significant digits."""

import hashlib
import os
from pathlib import Path

import numpy as np
import pandas as pd

x = Path(os.environ["X"])


def read(path):
    out = []
    for row in path.read_text().splitlines()[5:]:
        parts = row.replace("NO EVENT", "NOEVENT").split()
        if parts[0] not in {"EVENT", "NOEVENT", "SUBEVENT"}:
            continue
        q = kg = 0.0
        if parts[0] == "EVENT":
            assert len(parts) == 23
            q = float(parts[7])
            kg = q * sum(map(float, parts[15:20]))
        out.append([int(parts[1]), int(parts[2]), q, kg])
    return np.array(out)


def check(i, root, focus):
    path = x / root / f"output/H{i}.pass.dat"
    baseline = read(path)
    old = read(Path(f"/wc1/runs/wa/warming-championship/wepp/output/H{i}.pass.dat"))
    t = pd.date_range("1980-01-01", "2003-12-31")
    for before in (baseline, old):
        np.testing.assert_array_equal(
            before[:, :2], np.array([t.year, t.day_of_year]).T
        )
    records = []
    for case in ["archive", "E", "C"]:
        if case == "archive":
            b = old[:, 2:]
        else:
            folder = x / case / str(i)
            assert (folder / f"p{i}.cli").read_bytes() == (
                x / root / f"runs/p{i}.cli"
            ).read_bytes()
            projection = pd.read_parquet(
                folder / f"output/interchange/H{i}.recharge.parquet"
            )
            np.testing.assert_array_equal(pd.to_datetime(projection.date), t)
            b = projection[["surface_m3", "sediment_kg"]].to_numpy()
        for j, name in enumerate(("m3", "kg")):
            a = baseline[:, 2 + j]
            y = b[:, j]
            bad = np.flatnonzero(y != a)
            peak = abs(a - y).argmax()
            for k in dict.fromkeys(
                [pd.Timestamp(focus), t[peak], t[bad[0]] if len(bad) else t[0], None]
            ):

                def value(arr, key=k):
                    return arr[t.get_loc(key)] if key is not None else arr.sum()

                records.append(
                    {
                        "hill": i,
                        "case": case,
                        "quantity": name,
                        "date": pd.Timestamp(k).date() if k is not None else "total",
                        "wepp_260430": value(a),
                        "comparison": value(y),
                        "changed_days": len(bad),
                    }
                )
    print(hashlib.sha256(path.read_bytes()).hexdigest())
    return records


if __name__ == "__main__":
    pd.DataFrame(
        check(741, "native-full", "1983-02-01") + check(822, "native822", "1995-12-31")
    ).to_csv(x / "native.csv", index=False)
