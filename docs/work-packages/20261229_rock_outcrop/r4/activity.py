"""Inspect event-day and pass-size changes on the paired hills, independent of route timings."""

import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from columns_r4 import FIELDS
from handoff import MISSING
from stage import put


def counts(p, h):
    buf = p.read_bytes()
    offset = struct.unpack_from("<I", buf, 13)[0]
    assert struct.unpack_from("<IIi", buf, offset) == (h, 24, 1980)
    n = 24 * 366
    start = buf.index(struct.pack("<IIiH", n, 1, 1980, 1), offset) + 4
    return np.frombuffer(buf[start + 10 : start + 29 * n : 29], dtype=np.uint8)[
        ~MISSING
    ] == 2, len(buf)


def study(gw, x):
    prior = pd.read_csv(gw / "full/Map/verified.csv").set_index("hill")
    soils = pd.read_csv(x / "results/assignments.csv")
    output = []
    for h, rows in soils.groupby("hill"):
        markers = {a: counts(x / a / str(h) / "pass.hbp", h) for a in ["A", "D0"]}
        for a, other in [("A", "D0"), ("D0", "A")]:
            folder = x / a / str(h)
            mask, size = markers[a]
            events = mask.sum()
            only = mask & ~markers[other][0]
            runs = np.load(folder / "flux.npy")
            q = runs[:, FIELDS.index("wire_surface")]
            sed = runs[:, FIELDS.index("wire_kg")]
            assert np.all(q[~mask] == 0) and np.all(sed[~mask] == 0)
            if a == "A":
                assert (
                    events == prior.at[h, "events"] and size == prior.at[h, "new_bytes"]
                )
            output.append(
                {
                    "hill": h,
                    "arm": a,
                    "events": events,
                    "unique_days": only.sum(),
                    "surface_m3": q.sum(),
                    "unique_m3": q[only].sum(),
                    "sediment_kg": sed.sum(),
                    "unique_kg": sed[only].sum(),
                    "pass_bytes": size,
                    "rock_m2": rows.mapped_rock.dot(rows.area_m2),
                    "ofes": len(rows),
                }
            )
    data = pd.DataFrame(output)
    put(data, x / "results/activity.csv")
    print(data.groupby("arm").sum(numeric_only=True).to_string())


if __name__ == "__main__":
    study(*map(Path, sys.argv[1:]))
