"""Recover accepted ledgers and verify all predictions at interior faces."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from capture import TRIALS
from results import load
from seasonal_u2 import ARCH, GROUP, checksame, hourly, path, save, standard

from event import scan


def read(p):
    fields = {
        "DAY": "cell area_m2 length_m gross carry plant residue net rkecum swe pending thaw surface_m2 prior_length",
        "SRC": "cell hour release rate_m_s prescribed runon_m2 upstream_m3",
        "SOIL": "cell hour opening entry lateral_m3 lateral_out basal evap returned closing allocated",
    }
    # Rust logs shortest round-trip decimals. Restore REAL fields before using f64.
    real = [
        "area_m2",
        "length_m",
        "gross",
        "carry",
        "plant",
        "residue",
        "net",
        "rkecum",
        "swe",
        "thaw",
        "surface_m2",
        "prior_length",
        "release",
        "upstream_m3",
        "entry",
        "returned",
    ]
    trace = scan(p)
    out = {k: [] for k in fields}
    state = {}
    with (p / "err").open() as f:
        for line in f:
            tag = line.split(",", 1)[0]
            if tag == "ITER":
                it = int(line.split(",")[1])
            if tag in fields:
                out[tag].append([it, *map(float, line.strip().split(",")[1:])])
            if tag in ("OPEN", "STATE"):
                key = tag + line.split(",")[1]
                assert state.setdefault(key, line) == line
    assert len(state) == 6

    def table(k):
        df = pd.DataFrame(out[k], columns=["iteration", *fields[k].split()])
        for j in set(df) & set(real):
            df[j] = df[j].astype("f").astype(float)
        return df

    x = (
        table("SOIL")
        .merge(table("SRC"), validate="1:1")
        .merge(table("DAY"), validate="m:1")
    )
    keys = ["iteration", "cell", "hour"]
    x = x.merge(
        trace[keys + ["guess", "connected", "intake", "direct", "blocked", "error"]],
        validate="1:1",
    )
    assert len(x) == len(trace)
    x = x[x.iteration == x.iteration.max()].sort_values(["cell", "hour"]).copy()
    assert (
        (x[x.cell < 26].error == 0).all()
        and (x.direct == 0).all()
        and (x.runon_m2 == 0).all()
    )
    x["intake"] = (x.intake / 1000).astype("f").astype(float)
    x["upstream"] = x.upstream_m3 / x.area_m2
    x["lateral_in"] = x.lateral_m3 / x.area_m2
    x["gap"] = (
        x.opening
        + x.entry
        + x.lateral_in
        - x.lateral_out
        - x.basal
        - x.evap
        - x.returned
        - x.closing
    )
    np.testing.assert_allclose(
        x.entry, x.intake + x.upstream, rtol=2 * np.finfo("f").eps
    )
    np.testing.assert_allclose(
        x.lateral_m3.to_numpy()[24:],
        (x.lateral_out * x.area_m2).to_numpy()[:-24],
        atol=1e-12,
        rtol=1e-12,
    )
    np.testing.assert_allclose(
        x.upstream_m3.to_numpy()[24:],
        (x.returned * x.area_m2).to_numpy()[:-24],
        rtol=np.finfo("f").eps,
    )
    for _, t in x.groupby("cell"):
        for k, target in [
            ("release", "gross"),
            ("prescribed", "net"),
            ("allocated", "net"),
            ("intake", "net"),
        ]:
            np.testing.assert_allclose(
                t[k].sum(), t[target].iloc[0], rtol=24 * np.finfo("f").eps
            )
        np.testing.assert_allclose(
            t.gross + t.carry - t.plant - t.residue, t.net, rtol=4 * np.finfo("f").eps
        )
    return x, trace, state


def main(w):
    detail = w / "detail"
    lookup = lambda home, g, m="S": path(home, g, "blackwood", 101, m)
    ref = pd.read_parquet(lookup(GROUP, "local") / "daily.parquet")
    hydro = pd.DataFrame({"hour": range(1, 49)})
    book = []
    summaries = []
    states = []
    traces = {}
    snapshots = {}
    canopy = []
    for tag in ["distributed", *TRIALS]:
        if tag == "distributed":
            p = lookup(ARCH, "flux", "D")
        elif tag in ["history", "localfree"]:
            p = lookup(detail / tag, "local")
        else:
            p = lookup(detail, tag)
        assert (p / "exit").read_text().strip() == "0"
        hydro[tag] = (
            hourly(p, 101, 8091.16).loc["1997-01-01":"1997-01-02"].to_numpy().flatten()
        )
        if tag == "distributed":
            continue
        if tag in ["local", "localwide"]:
            checksame(p, lookup(w / "control", tag))
        if tag == "history":
            checksame(p, lookup(w, "local"))
        x, tr, state = read(p)
        traces[tag] = tr
        if tag == "local":
            opening = state
        if tag != "history":
            assert opening == state
        for k, v in sorted(state.items()):
            digest = hashlib.sha256(v.encode()).hexdigest()
            snapshots[digest] = v
            states.append({"trial": tag, "state": k, "sha256": digest})
        canopy.append(
            x.loc[
                (x.hour == 1) & x.cell.isin([16, 17, 18, 26]),
                [
                    "cell",
                    "area_m2",
                    "length_m",
                    "gross",
                    "carry",
                    "plant",
                    "residue",
                    "net",
                    "rkecum",
                    "swe",
                    "pending",
                    "thaw",
                    "surface_m2",
                    "prior_length",
                ],
            ].assign(trial=tag)
        )
        info = load(p)
        df = pd.read_parquet(p / "daily.parquet")
        if tag != "history":
            pd.testing.assert_frame_equal(
                df.loc[:"1997-01-01"], ref.loc[:"1997-01-01"], check_exact=True
            )
        standard(p, info, df, {"localtwo": 2, "localall": 26}.get(tag, 0))
        toe = x[x.cell == 26].returned.to_numpy() * 1000 / 26
        np.testing.assert_allclose(
            toe, hydro[tag].iloc[24:], rtol=5 * np.finfo("f").eps, atol=1e-6
        )
        if tag not in ("local", "localwide"):
            np.testing.assert_array_equal(x.prescribed, x.allocated)
        c = x[x.cell == 17]
        r = c.iloc[0]
        summaries.append(
            dict(
                trial=tag,
                passes=int(r.iteration),
                blocked=int(r.blocked),
                connected=r.connected,
                opening_mm=r.opening * 1000,
                release_mm=r.gross * 1000,
                net_mm=r.net * 1000,
                h1_mm=r.intake * 1000,
                first_return=int(c[c.upstream > 0].hour.min())
                if c.upstream.any()
                else 0,
                surface_mm=toe.sum(),
                peak_mm_h=toe.max(),
                hour=toe.argmax() + 1,
                worst_mm=x.gap.abs().max() * 1000,
                net_gap_m3=(x.gap * x.area_m2).sum(),
                cpu_s=info["cpu_s"],
                rss_kib=info["rss_kib"],
                binary=(p / "binary").read_text().strip(),
                **{k: info[k] for k in ["hbp", "wat", "pass"]},
            )
        )
        cols = [
            "cell",
            "hour",
            "connected",
            "area_m2",
            "release",
            "rate_m_s",
            "prescribed",
            "allocated",
            "intake",
            "upstream",
            "entry",
            "opening",
            "lateral_in",
            "lateral_out",
            "basal",
            "evap",
            "returned",
            "closing",
            "direct",
            "gap",
        ]
        book.append(x[x.cell.isin([16, 17, 18, 26])][cols].assign(trial=tag))
    a, b = traces["local"], traces["localwide"]
    pd.testing.assert_frame_equal(
        a[a.iteration <= 12], b[b.iteration <= 12], check_exact=True
    )
    diffs = []
    for t in ["local", "localwide", "localtwo", "localall", "localfree", "history"]:
        a = traces[t]
        for i in range(1, int(a.iteration.max()) + 1):
            u = a[(a.iteration == i) & (a.cell == 16)]
            v = a[(a.iteration == i) & (a.cell == 17)]
            diffs.append(
                {
                    "trial": t,
                    "iteration": i,
                    "blocked": u.blocked.iloc[0],
                    "return16_mm": u.returned.sum(),
                    "guess16_mm": u.guess.sum(),
                    "connection17": v.connected.iloc[0],
                    "first17_mm": v.intake.iloc[0],
                }
            )
    save(pd.DataFrame(diffs), w / "iterations.csv")
    (w / "snapshots.txt").write_text("".join(snapshots.values()))
    save(pd.concat(canopy), w / "canopy.csv")
    save(pd.DataFrame(states), w / "states.csv")
    save(hydro, w / "hydrograph.csv")
    save(pd.concat(book), w / "ledger.csv")
    save(pd.DataFrame(summaries), w / "switch.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
