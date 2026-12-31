"""Compare volume and normalized shape without allowing simulated dates to move the windows."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from observations import DAY, MM, observations
from stage import put


def compare(dest):
    obs, w = observations()
    q = (
        pd.read_csv(dest / "daily.csv.gz", parse_dates=["date"])
        .pivot(index="date", columns="model", values="q")
        .join(obs[["obs", "wepp_260430"]])
    )
    floods = pd.read_csv(dest / "floods.csv", parse_dates=["date"])
    scores = pd.read_csv(dest / "flood_scores.csv").set_index(["model", "group"])
    output = []
    paired = []
    for group, select in [
        ("all", w),
        ("autumn", w[w.autumn]),
        ("other", w[~w.autumn]),
        ("autumn_no_flags", w[w.autumn & w.estimated.eq(0)]),
        ("fit", w[w.pool.eq("fit")]),
        ("validation", w[w.pool.eq("validation")]),
    ]:
        values = np.stack(
            [q.loc[a:b].to_numpy() for a, b in zip(select["first"], select["last"])]
        )
        assert values.shape == (len(select), 7, len(q.columns))
        v = values.sum(axis=1)
        parts = values / v[:, None, :]
        control = floods[floods.model == "A"].set_index("date").loc[select.index]
        for j, model in enumerate(q.columns):
            for i in range(7):
                output.append(
                    {
                        "model": model,
                        "group": group,
                        "day": i - 3,
                        "q_mean": values[:, i, j].mean(),
                        "fraction": parts[:, i, j].mean(),
                        "mm": values[:, i, j].sum() * MM * DAY,
                    }
                )
            if model == "obs":
                continue
            candidate = (
                floods[floods.model == model].set_index("date").loc[select.index]
            )
            np.testing.assert_allclose(v[:, j] * DAY, candidate.sim7, rtol=1e-10)
            np.testing.assert_allclose(
                scores.at[(model, group), "delivery_mm"],
                v[:, j].sum() * MM * DAY,
                rtol=1e-10,
            )
            paired.append(
                {
                    "model": model,
                    "group": group,
                    "n": len(candidate),
                    "volume_better": (
                        (candidate.sim7 - candidate.obs7).abs()
                        < (control.sim7 - control.obs7).abs()
                    ).sum(),
                    "mae_better": (candidate.mae < control.mae).sum(),
                    "shape_better": (candidate["shape"] < control["shape"]).sum(),
                    "rescued": (control.miss & ~candidate.miss).sum(),
                    "new_misses": (~control.miss & candidate.miss).sum(),
                }
            )
    put(pd.DataFrame(output), dest / "limbs.csv")
    put(pd.DataFrame(paired), dest / "paired_events.csv")


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
