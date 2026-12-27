"""Independent cross-contact volume and depth checks on synthetic mixed profiles."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "d6"))
from layers import reduce_one
from reduce import HERE, save, trial
from results import read


def verify(w, kind, mode):
    p = trial(w, kind if mode == "D" else "local" + kind, "blackwood", 101, mode)
    days = pd.date_range("1980-01-01", "2025-12-31")
    tab = read(
        p / "hills/101/interchange/H.wat.parquet",
        ["Area", "latqcc", "SubRIn", "ProfileDepth"],
        days,
    )
    send = tab["latqcc"][:, 12].astype(float) * tab["Area"][:, 12] / 1000
    receive = tab["SubRIn"][:, 13].astype(float) * tab["Area"][:, 13] / 1000
    peak = np.argmax(abs(send - receive))
    row = {
        "trial": kind,
        "mode": mode,
        "from_depth": tab["ProfileDepth"][0, 12],
        "to_depth": tab["ProfileDepth"][0, 13],
        "total_m3": send.sum(),
        "credited_m3": receive.sum(),
        "max_m3": abs(send - receive)[peak],
        "date": str(days[peak].date()),
    }
    print(row, flush=True)
    np.testing.assert_allclose(send, receive, rtol=32 * np.finfo("f").eps, atol=0)
    if mode == "S":
        return row
    _, meta = reduce_one(p)
    data = pd.read_parquet(p / "layers.parquet")
    widths = {}
    with (p / "err").open() as f:
        for line in f:
            if line.startswith("K,"):
                i = int(line.split(",", 4)[3])
                if i in (13, 14):
                    dz = np.asarray(line.split(",")[7::6], "f").astype(float)
                    if i in widths:
                        assert np.array_equal(widths[i], dz)
                    widths[i] = dz

    def volume(i, k):
        z = data[data.cell == i]
        return z.assign(v=z[k] * z.area / 1000).pivot(
            index=["date", "hour"], columns="bottom", values="v"
        )

    debit = volume(13, "lateral")
    credit = volume(14, "received")
    assert debit.index.equals(credit.index)
    # Integrate a piecewise uniform donor flux down to each receiving boundary.
    depths = np.r_[0, widths[13].cumsum()]
    target = widths[14].cumsum()
    np.testing.assert_array_equal(np.rint(depths[1:] * 1000), debit.columns)
    np.testing.assert_array_equal(np.rint(target * 1000), credit.columns)
    cum = np.c_[np.zeros(len(debit)), debit.to_numpy().cumsum(axis=1)]
    through = np.array([np.interp(target, depths, y) for y in cum])
    below = cum[:, -1] - through[:, -1]
    through[:, -1] = cum[:, -1]
    expected = np.diff(through, axis=1, prepend=0)
    gap = abs(expected - credit.to_numpy())
    assert (gap <= 128 * np.finfo(float).eps * cum[:, [-1]]).all(), gap.max()
    row.update(
        trace_days=meta["days"],
        layer_hours=meta["layer_hours"],
        worst_layer_m=meta["worst_m"],
        worst_link_m3=meta["link_m3"],
        worst_credit_m3=gap.max(),
        transfer_m3=cum[:, -1].sum(),
        below_m3=below.sum(),
        bottom_m3=credit.iloc[:, -1].sum(),
    )
    return row


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    save(
        pd.DataFrame(verify(w, k, m) for k in ["shallow", "deepen"] for m in "SD"),
        HERE / "interface.csv",
    )
