"""Identify the first return oscillation and compare the accepted hourly hydrographs."""

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from reduce import ARCH, ARCHIVE, HERE, checksame, save, standard, trial
from results import load


def scan(p):
    data = []
    with (p / "err").open() as f:
        for row in f:
            if row.startswith("ITER,"):
                _, step, n = row.strip().split(",")
            if row.startswith("TRACE,"):
                data.append(
                    [int(step), int(n), *map(float, row.strip().split(",")[1:])]
                )
    cols = [
        "iteration",
        "blocked",
        "cell",
        "hour",
        "prior_m",
        "fin",
        "storm_m2",
        "arriving",
        "guess",
        "returned",
        "intake",
        "direct",
    ]
    x = pd.DataFrame(data, columns=cols)
    assert len(x) == x.iteration.max() * 26 * 24
    x["error"] = x.returned - x.guess
    x["connected"] = x.prior_m > 0
    for key in ["fin", "arriving", "guess", "returned", "intake", "direct", "error"]:
        x[key] *= 1000
    return x


def main(w):
    def path(workspace, tag, mode="S"):
        return trial(workspace, tag, "blackwood", 101, mode)

    hourly = pd.DataFrame({"hour": np.arange(1, 49)})
    cases = [("open", "local"), ("two", "localtwo"), ("all", "localall")]
    for name, p in [
        *((label, path(w / "clock", g)) for label, g in cases),
        ("distributed", path(ARCH, "flux", "D")),
        ("season", path(w / "season", "local")),
        ("local", path(w, "local")),
        ("wide", path(w / "wide", "local")),
        (
            "cascade",
            path(w, "newcascade" if (w / "newcascade").exists() else "cascade"),
        ),
    ]:
        x = pd.read_csv(
            io.BytesIO(
                subprocess.check_output([ARCHIVE / "hours", p / "hills/101/H101.hbp"])
            )
        )
        event = x[(x.year == 1997) & (x.julian <= 2)]
        assert np.array_equal(hourly.hour, event.hour + (event.julian - 1) * 24)
        hourly[name] = event.surface_m3.to_numpy() * 1000 / 8091.16
    save(hourly, HERE / "hourly.csv")
    scans = []
    for g, root, tag in [("local", w, "local"), ("localwide", w / "wide", "wide")]:
        p = path(w / "trace", g)
        checksame(p, path(root, "local"))
        trace = scan(p)
        last = trace[trace.iteration == trace.iteration.max()]
        assert (last[last.cell < 26].error == 0).all()
        toe = last[last.cell == 26]
        np.testing.assert_allclose(
            (toe.direct + toe.returned) / 26,
            hourly[tag].to_numpy()[24:],
            rtol=5 * np.finfo("f").eps,
            atol=1e-6,
        )
        scans.append(trace.assign(trial=tag))
    ref, alt = scans
    assert (
        ref[ref.iteration <= 12]
        .drop(columns="trial")
        .equals(alt[alt.iteration <= 12].drop(columns="trial"))
    )
    reference = pd.read_parquet(path(w, "local") / "daily.parquet")
    summary = []
    for label, g in cases:
        p = path(w / "clock", g)
        assert (p / "exit").read_text().strip() == "0"
        stats = load(p)
        frame = pd.read_parquet(p / "daily.parquet")
        pd.testing.assert_frame_equal(
            frame.loc[:"1997-01-01"], reference.loc[:"1997-01-01"], check_exact=True
        )
        standard(p, stats, frame, {"open": 0, "two": 2, "all": 26}[label])
        trace = scan(p)
        scans.append(trace.assign(trial=label))
        day = frame.loc["1997-01-02"]
        event = hourly[label].iloc[24:]
        np.testing.assert_allclose(day.surface, event.sum(), rtol=5 * np.finfo("f").eps)
        summary.append(
            {
                "trial": label,
                "day_worst_mm": stats["day_worst_mm"],
                "drift_mm": stats["drift_mm"],
                "passes": trace.iteration.max(),
                "blocked": trace.blocked.max(),
                "surface": day.surface,
                "lateral": day.lateral,
                "peak": event.max(),
                "stock": day.stock,
                "delivery": day.delivery,
                "total_delivery_change": (frame.delivery - reference.delivery).sum(),
                "wat": stats["wat"],
                "pass": stats["pass"],
                "hbp": stats["hbp"],
            }
        )
    save(pd.DataFrame(summary), HERE / "clock.csv")
    both = pd.concat(scans)
    assert (both.direct == 0).all()
    last = both[both.iteration == both.groupby("trial").iteration.transform("max")]
    assert (last[last.cell < 26].error == 0).all()
    save(
        last[last.cell == 17][
            ["trial", "hour", "fin", "connected", "intake", "arriving", "returned"]
        ],
        HERE / "connection.csv",
    )
    detail = (
        both.groupby(["trial", "iteration", "blocked", "cell"])
        .agg(
            connected=("connected", "first"),
            daily_fin_mm=("fin", "first"),
            gross_arriving_mm=("arriving", "sum"),
            gross_return_mm=("returned", "sum"),
            return_peak_mm_h=("returned", "max"),
            error_mm=("error", lambda x: abs(x).max()),
        )
        .reset_index()
    )
    save(detail, HERE / "iteration.csv")
    both.to_parquet(w / "trace.parquet", index=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
