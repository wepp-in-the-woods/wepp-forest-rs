"""Compare S7 and imported laws at common depths on actual center-day states."""

import argparse
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from run import EVENTS

HERE = Path(__file__).resolve().parent


def run(root, exe, out):
    centers = {(d.year, d.timetuple().tm_yday): name for name, d in EVENTS.items()}
    lines = []
    for h in range(1, 602):
        for line in (root / f"work/H{h}/trace.log").read_text().splitlines():
            if not line.startswith("SET 1 "):
                continue
            _, _, year, j, ofe, *args = line.split()
            name = centers.get((int(year), int(j)))
            if name is None:
                continue
            lines.append(" ".join([name, str(h), ofe, *args]))
    with (root / "depths.csv").open("w") as f:
        subprocess.run(
            [exe, "states"],
            input="\n".join(lines) + "\n",
            text=True,
            stdout=f,
            check=True,
        )
    area = pd.read_csv(HERE.parent / "areas.csv")
    x = pd.read_csv(root / "depths.csv").merge(
        area, on=["hill", "ofe"], validate="many_to_one"
    )
    x["forest_f"] = 8 * 9.807 * x.slope / x.forest_alpha**2
    x["ratio"] = x.alpha / x.forest_alpha
    x["alternate_branch"] = (x.re > 1000) != (x.seed_q_m2_s / 1.14e-6 > 1000)
    assert not x.duplicated(["event", "hill", "ofe", "cover", "h_m"]).any()
    rows = []
    for (name, cover, depth), g in x.groupby(["event", "cover", "h_m"]):
        assert len(g) == len(area)

        def fraction(mask, g=g):
            return 100 * g.area_m2[mask].sum() / g.area_m2.sum()

        row = {
            "event": name,
            "cover": cover,
            "depth_mm": depth * 1000,
            "ofes": len(g),
            "faster_area_pct": fraction(g.ratio > 1),
            "turbulent_area_pct": fraction(g.re > 1000),
            "alternate_branch_area_pct": fraction(g.alternate_branch),
        }
        for col in [
            "forest_f",
            "f_skin",
            "f_form",
            "f_wave",
            "f_veg",
            "f_total",
            "ratio",
            "lai",
            "height",
        ]:
            order = np.argsort(g[col].to_numpy())
            i = np.searchsorted(
                g.area_m2.to_numpy()[order].cumsum(), g.area_m2.sum() / 2
            )
            row[col + "_median"] = g[col].iloc[order[i]]
        rows.append(row)
    pd.DataFrame(rows).to_csv(out / "depths.csv", index=False)
    x.query("event=='jan97' and hill==195 and cover==.2").to_csv(
        out / "h195.csv", index=False
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ["work", "exe", "out"]:
        p.add_argument(name, type=Path)
    args = p.parse_args()
    run(args.work, args.exe, args.out)
