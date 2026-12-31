"""Compare the same OFEs with A and trace the R1 contact cohort through the complete hill rebuild."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from columns_r4 import FIELDS
from handoff import raw, sha
from observations import MM, R0, observations


def verify(x):
    days, events = observations()
    weeks = events[events.autumn]
    idx = np.concatenate(
        [
            days.index.slice_indexer(s, e).indices(len(days))[:2]
            for s, e in zip(weeks["first"], weeks["last"])
        ]
    ).reshape(-1, 2)
    mask = np.concatenate([np.arange(s, e) for s, e in idx])
    assert len(np.unique(mask)) == 161
    start = days.index.get_loc("1982-01-01")
    res = x / "results"
    rows = pd.read_csv(res / "cases.csv")
    log = pd.read_csv(res / "handoff.csv")
    assert len(log) == 4320 and log.basal_delta_m3.abs().max() < 1e-8
    assert log.max_day_sed_residual_kg.abs().max() < 1e-8
    assert log.closing_pending_kg.min() > -1e-8
    contacts = set(pd.read_csv(R0.parents[1] / "r1/results/contacts.csv").hill)
    assert len(contacts) == 68
    sums = {}
    crest = []
    timing = []
    unchanged = 0
    for hill, g in rows.groupby("hill"):
        subset = "contacts" if hill in contacts else "remainder"
        n = int(g.ofes.iloc[0])
        base = x / "A" / str(hill)
        ctrl, _ = raw(base, n)
        profiles = {}
        for r in g.itertuples():
            a = r.arm
            p = x / r.source / str(hill)
            f = np.loadtxt(p / "fractions", ndmin=2)
            w, _t = raw(p, n)
            np.testing.assert_allclose(w["f"][0], f[:, 0], rtol=2 * np.finfo("f").eps)
            assert np.array_equal(w["area"], ctrl["area"])
            for k in [
                "intake",
                "start",
                "end",
                "ice",
                "thaw",
                "side",
                "pore",
                "deep",
                "snow",
                "et",
                "film",
                "transit",
            ]:
                assert np.isfinite(w[k]).all() and w[k].min() >= 0, (
                    hill,
                    a,
                    k,
                    w[k].min(),
                )
            assert (
                np.isfinite(w["residual"]).all()
                and np.max(np.abs(w["residual"] * w["area"])) < 1e-7
            )
            assert np.all(w["cut"][:, f[:, 1] == 0] == 0)
            if a == "D0" and r.changes == 0 and np.all(f[:, 0] == 1):
                unchanged += 1
                for key in ("pass.hbp", "terminal", "water"):
                    assert sha(p / key) == sha(base / key)
            values = np.load(p / "flux.npy")
            sums.setdefault((a, subset), np.zeros_like(values))[:] += values
            profiles[a] = w
            if a == "A":
                continue
            previous = {"B": "A", "M": "B", "D0": "M", "D1": "D0"}[a]
            for reference in dict.fromkeys(["A", previous]):
                control = profiles[reference]
                for k in ("liquid", "snow", "canopy", "end", "et"):
                    delta = w[k] - control[k]
                    i, j = np.unravel_index(abs(delta).argmax(), delta.shape)
                    crest.append(
                        {
                            "model": a,
                            "reference": reference,
                            "hill": hill,
                            "field": k,
                            "ofe": j + 1,
                            "date": days.index[i],
                            "different": np.count_nonzero(delta),
                            "control": control[k][i, j],
                            "value": w[k][i, j],
                            "delta": delta[i, j],
                            "total_change_m3": (delta * w["area"]).sum()
                            if k in ["liquid", "et"]
                            else None,
                        }
                    )
                    if k == "liquid":
                        for i, j in np.argwhere(delta != 0):
                            timing.append(
                                {
                                    "model": a,
                                    "reference": reference,
                                    "hill": hill,
                                    "ofe": j + 1,
                                    "date": days.index[i],
                                    "diff_mm": delta[i, j] * 1000,
                                    "control": control[k][i, j] * 1000,
                                    "sim": w[k][i, j] * 1000,
                                    "autumn_event": i in mask,
                                }
                            )
    assert unchanged == 223
    print("identical A and D0", unchanged)
    old = (
        pd.read_csv(R0.parents[1] / "r3/results/groups.csv")
        .query("period=='annual' and group=='candidate'")
        .set_index("arm")
    )
    groups = []
    for (arm, subset), v in sums.items():
        for period, flow in [
            ("annual", v[start:].sum(axis=0) / 22),
            ("autumn", v[mask].sum(axis=0)),
        ]:
            z = dict(zip(FIELDS, flow))
            if subset == "contacts" and arm in ("D0", "D1") and period == "annual":
                for k, key in [
                    ("sediment", "I_export"),
                    ("surface", "surface"),
                    ("lateral", "lateral"),
                    ("recharge", "recharge"),
                ]:
                    np.testing.assert_allclose(z[k], old.at[arm, key], rtol=1e-9)
            groups.append(
                dict(
                    model=arm,
                    group=subset,
                    period=period,
                    hills=68 if subset == "contacts" else 796,
                    **{
                        k: z[k] * MM
                        for k in [
                            "liquid",
                            "rock",
                            "cut",
                            "intake",
                            "surface",
                            "lateral",
                            "recharge",
                            "et",
                        ]
                    },
                    delivery_t=z["sediment"] / 1000,
                )
            )
    for name, records in [("cohorts", groups), ("liquid", timing), ("local", crest)]:
        pd.DataFrame(records).to_csv(
            res / (name + ".csv.gz" if name == "local" else name + ".csv"),
            index=False,
            float_format="%.12g",
            compression={"method": "gzip", "mtime": 0} if name == "local" else None,
        )


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
