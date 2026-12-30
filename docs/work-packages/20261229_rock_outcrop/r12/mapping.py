"""Separate land cover, mineral inputs and geometric exposure."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from hills import HERE, R4, sha

sys.path.insert(0, str(HERE.parents[1] / "20261229_rock_soil_builder/rs5"))
import geometry


def load(p):
    return json.loads(p.read_bytes())


def tables(x):
    records = []
    list(geometry.compare(x, Path(os.environ["G"]), "CE", records))
    fields = pd.DataFrame(records).drop(columns=["site", "d0"])
    reference = pd.read_csv(R4 / "assignments.csv")
    links = reference.merge(fields, on=["hill", "ofe"], validate="one_to_one")
    assert len(links) == 1904
    np.testing.assert_allclose(links.area_m2, links.plane_m2, rtol=1e-6)
    links["same_key"] = links.chosen == links.mukey.astype(int)
    extra = []
    for i in range(1, 865):
        name = f"p{i}.soil.yaml"
        path = x / "C" / str(i) / name
        assert sha(path) == sha(x / "CE" / name)
        d0 = load(x / "D0" / str(i) / "D0.yaml")
        frozen = load(x / "E" / str(i) / name)
        mineral = load(path)
        for j, (c, e, d) in enumerate(
            zip(mineral["ofes"], frozen["ofes"], d0["ofes"], strict=True), 1
        ):
            assert dict(e, rock_area_fraction=c["rock_area_fraction"]) == c
            fc = c["rock_area_fraction"]
            fe = e["rock_area_fraction"]
            assert fc >= fe and abs(fe - d["rock_area_fraction"]) < 1e-11
            current = c["mineral"]
            previous = d["mineral"]
            bottom = "bottom_boundary"

            def depths(p):
                return "|".join(str(int(v["bottom_mm"])) for v in p["layers"])

            extra.append(
                {
                    "hill": i,
                    "ofe": j,
                    "use": c["specialization"]["land_use"],
                    "D0": d["rock_area_fraction"],
                    "E": fe,
                    "C": fc,
                    "old_bottom_k": previous[bottom]["conductivity_mm_h"],
                    "new_bottom_k": current[bottom]["conductivity_mm_h"],
                    "old_cells": depths(previous),
                    "new_cells": depths(current),
                }
            )
    result = links.merge(pd.DataFrame(extra), on=["hill", "ofe"], validate="one_to_one")
    result.to_csv(x / "mapping.csv", index=False, float_format="%.12g")
    print(result.groupby(["selected", "use"]).size())
    print(
        "new leading key",
        sum(~result.same_key),
        "geometry changes",
        sum(result.old_cells != result.new_cells),
        "lower K changes",
        sum(result.old_bottom_k != result.new_bottom_k),
    )
    for key in ["pixel_m2", "plane_m2"]:
        w = result[key]
        print(
            key,
            w.sum(),
            [(k, (result[k] * w).sum() / w.sum()) for k in ["D0", "E", "C"]],
        )


if __name__ == "__main__":
    tables(Path(os.environ["X"]))
