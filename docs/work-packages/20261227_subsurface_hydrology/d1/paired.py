"""Separate standard precision, winter timing and current unmodified histories."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from observe import PLANES, SNOW, cases, source

sys.path.insert(0, str(SNOW / "contacts"))
from columns import DATES, f32


def standard(r):
    # Round-trip the shortest decimal strings to the producer's REAL type.
    records = defaultdict(dict)
    with (source(r) / (r["hill"] + ".err")).open("rb") as log:
        for line in log:
            if line[:2] in (b"W,", b"F,", b"P,", b"G,"):
                code, y, j, i, t, rest = line.split(b",", 5)
                if (int(y), int(j)) in DATES[r["basin"]]:
                    records[y, j, i, t][code] = f32(np.fromstring(rest, sep=","))
    errors = []
    for key, s in sorted(records.items()):
        w, p, g, f = [s[k] for k in (b"W", b"P", b"G", b"F")]
        opening, closing = w[3::5], f[2::2]
        err = (
            opening.sum()
            + w[1]
            - (p[1:] - g[2:]).sum()
            - p[0]
            - f[0]
            - f[1]
            - closing.sum()
        )
        # Split, post vertical pair, side, redistribution and return in REAL.
        # A positive remainder below 1e-10 m can also be cleared once per layer.
        scale = (
            abs(opening).sum()
            + abs(closing).sum()
            + abs(w[1])
            + abs(p[1:] - g[2:]).sum()
        )
        bound = (
            np.finfo(np.float32).eps / 2 * (8 * len(opening) + 4) * scale
            + len(opening) * 1e-10
        )
        assert abs(err) <= bound, (key, err, bound)
        errors.append(err * 1000)
    assert len(errors) == int(r["soil_cells"]) * 24 * len(DATES[r["basin"]])
    return {
        "run": r["run"],
        "columns": len(errors),
        "peak_mm": max(errors, key=abs),
        "signed_mm": sum(errors),
    }


def main(w):
    rows = [standard(r) for r in cases() if r["mode"] == "S"]
    pd.DataFrame(rows).to_csv(w / "standard.csv", index=False, float_format="%.12g")
    summary = []
    for b in ("cedar", "blackwood"):
        for m in "DS":
            x = pd.read_parquet(w / f"stock/{b}/{m}/output/interchange/H.pass.parquet")
            days = pd.date_range(
                "1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31"
            )
            assert (x.year == days.year).all() and (x.julian == days.day_of_year).all()
            summary.append(
                dict(
                    basin=b,
                    mode=m,
                    days=len(days),
                    **x[["runvol", "sbrunv", "gwbfv"]].sum().to_dict(),
                )
            )
    pd.DataFrame(summary).to_csv(w / "stock.csv", index=False, float_format="%.12g")
    ref = pd.read_csv(SNOW / "spacing/tails.csv")
    for n, z in ref.groupby("n"):
        home = PLANES / f"cedar/D-room-{n}"
        p = pd.read_parquet(home / "hills/1/interchange/H.wat.parquet")
        with (home / "1.log").open() as f:
            tails = {
                (int(y), int(j), int(i)): float(v) * 1000
                for line in f
                if line.startswith("N,")
                for _, y, j, i, _, _, v, _ in [line.split(",")]
            }
        for r in z.itertuples():
            d = pd.Timestamp(r.date)
            j = d.day_of_year
            value = p.loc[
                (p.year == d.year) & (p.julian == j) & (p.OFE == r.ofe), "P"
            ].item()
            v = tails.get((d.year, j, r.ofe), 0)
            u = tails.get((d.year, j - 1, r.ofe), 0)
            np.testing.assert_allclose(
                [u, v, value], [r.pending_in, r.pending_out, r.assigned], rtol=5e-9
            )
            assert abs(value + v - u - r.source) <= np.finfo(np.float32).eps * (
                value + v + u
            )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
