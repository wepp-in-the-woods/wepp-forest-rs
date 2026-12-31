"""Report actual D0 area represented on each archived rectangular WEPP plane."""

import json
import math
import sys
from pathlib import Path

import pandas as pd


def compare(root, archive, site, rows):
    plan = json.loads((root / f"{site}.json").read_bytes())["hills"]
    base = archive / ("Rule" if site == "BL" else "Map")
    inventory = pd.read_csv(base / "verified.csv").set_index("hill")
    for hill, cells in plan.items():
        slope = (base / "hills" / f"p{hill}.slp").read_text().splitlines()
        tokens = iter(
            " ".join(x.partition("#")[0] for x in slope).replace(",", " ").split()
        )
        assert float(next(tokens)) == 97.5 and int(next(tokens)) == len(cells)
        _aspect, width = float(next(tokens)), float(next(tokens))
        sim = []
        for plane in cells:
            n = int(next(tokens))
            sim.append(width * float(next(tokens)))
            for _ in range(n * 2):
                next(tokens)
        assert math.isclose(sum(sim), inventory.loc[int(hill), "area_m2"], rel_tol=1e-6)
        mineral = json.loads((root / site / f"p{hill}.soil.yaml").read_bytes())["ofes"]
        pixel = [c["area_m2"] for c in cells]
        f = [c["rock_area_fraction"] for c in mineral]
        for i, (a, w, d, cell, ofe) in enumerate(
            zip(pixel, sim, f, cells, mineral, strict=True), 1
        ):
            rows.append(
                {
                    "site": site,
                    "hill": int(hill),
                    "ofe": i,
                    "pixel_m2": a,
                    "plane_m2": round(w, 6),
                    "d0": round(d, 10),
                    "selected": cell["effective"],
                    "mukey": ofe["source_key"],
                    "depth_mm": ofe["mineral"]["layers"][-1]["bottom_mm"],
                    "weights": "|".join(
                        f"{k}={v}" for k, v in sorted(cell["weights_m2"].items())
                    ),
                }
            )
        rock = lambda weights, f=f: sum(a * b for a, b in zip(weights, f, strict=True))
        yield {
            "site": site,
            "hill": int(hill),
            "ofes": len(cells),
            "pixels_m2": sum(pixel),
            "plane_m2": sum(sim),
            "pixel_d0_m2": rock(pixel),
            "plane_d0_m2": rock(sim),
            "difference_pp": 100 * (rock(sim) / sum(sim) - rock(pixel) / sum(pixel)),
        }


if __name__ == "__main__":
    root, archive, out = map(Path, sys.argv[1:])
    frames = []
    rows = []
    for site in ["BL", "CE"]:
        frame = pd.DataFrame(compare(root, archive, site, rows))
        totals = frame.sum(numeric_only=True)
        print(
            site,
            totals[["pixels_m2", "plane_m2", "pixel_d0_m2", "plane_d0_m2"]].to_dict(),
            100 * totals.plane_d0_m2 / totals.plane_m2,
            100 * totals.pixel_d0_m2 / totals.pixels_m2,
        )
        print(frame.loc[frame.difference_pp.abs().idxmax()].to_dict())
        frames.append(frame)
    pd.concat(frames).to_csv(out / "geometry.csv", index=False)
    pd.DataFrame(rows).to_csv(out / "ofes.csv", index=False)
