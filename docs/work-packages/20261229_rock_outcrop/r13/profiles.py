"""Check the actual Forest resolution and summarize the unscored contrasts."""

import json

import numpy as np
import pandas as pd
from check import AREA
from histories import keys, x

out = x / "results"
out.mkdir(exist_ok=True)
rows = pd.read_csv(x / "resolved.csv")
lookup = pd.read_csv(x / "lookup.csv")
data = lookup.merge(AREA, on=["hill", "ofe"], validate="one_to_one")
assert len(data) == 2335
for col in keys:
    assert np.isfinite(data[col]).all()
np.testing.assert_array_equal(
    data.changed, np.any([data[k] != data["old_" + k] for k in keys], axis=0)
)
lookup = data[["hill", "ofe", "area_m2", "rock", "original", "changed"]].copy()
for case, part in rows.groupby("case"):
    assert set(part.ratio) == {1, 25}
    assert (part.loc[part.ratio.eq(25), "bottom_mm"] <= 500).all()
    assert (
        part.loc[part.ratio.eq(1) & part.bottom_mm.le(500), "bottom_mm"] == 200
    ).all()
    groups = part.groupby(["hill", "ofe"])
    assert len(groups) == 2335
    if case == "F":
        pd.testing.assert_frame_equal(
            part.drop(columns="case").reset_index(drop=True),
            rows.query("case=='C'").drop(columns="case").reset_index(drop=True),
        )
        continue
    summary = groups.agg(
        depth=("bottom_mm", "max"), layers=("layer", "size"), surface=("ratio", "first")
    )
    lookup = lookup.join(summary.add_prefix(case + "_"), on=["hill", "ofe"])
    lookup[case + "_iso200"] = (
        ((part.ratio == 1) & (part.bottom_mm == 200))
        .groupby([part.hill, part.ofe])
        .any()
        .to_numpy()
    )
for i in range(1, 602):
    c, f = [
        json.loads((x / case / str(i) / f"p{i}.soil.yaml").read_text())
        for case in ["C", "F"]
    ]
    source = json.loads((x / "BL" / f"p{i}.soil.yaml").read_text())
    for ofe in source["ofes"]:
        for layer in ofe["mineral"]["layers"]:
            if layer["lateral_to_vertical_ratio"] == 10:
                layer["lateral_to_vertical_ratio"] = 25
    assert c == source
    for j, o in enumerate(c["ofes"], 1):
        target = o.get("specialization") or o["mineral"]
        record = data.loc[(data.hill == i) & (data.ofe == j)].iloc[0]
        for key in keys:
            target[key] = record["old_" + key]
    assert f == c
lookup.to_csv(out / "profiles.csv", index=False)
data.loc[data.changed].to_csv(out / "erosion.csv", index=False)
print(lookup.groupby("changed").area_m2.sum())
print("D0 fraction", np.average(lookup.rock, weights=lookup.area_m2))
print("Shallow isotropic splits", lookup[["A_iso200", "C_iso200"]].sum())

# Match the first resolved layer after specialization. YAML v2 stores the
# enabled lower boundary per OFE, while 7778 has a common profile footer.
paired = lookup[["hill", "ofe", "area_m2"]].copy()
assert rows.sat.eq(0.75).all()
for case in ["A", "C"]:
    first = rows.query("case==@case and layer==1").set_index(["hill", "ofe"])
    paired = paired.join(first.ksat.rename(case + "_top"), on=["hill", "ofe"])
    if case == "A":
        paired = paired.join(first.legacy_bottom.rename("A_bottom"), on=["hill", "ofe"])
boundaries = []
for i in range(1, 602):
    deck = json.loads((x / "C" / str(i) / f"p{i}.soil.yaml").read_bytes())
    assert "bottom_conductivity_mm_h" not in (deck.get("preparation") or {})
    for ofe in deck["ofes"]:
        assert "bottom_conductivity_mm_h" not in (ofe.get("specialization") or {})
        b = ofe["mineral"]["bottom_boundary"]
        assert b["enabled"] == 1
        boundaries.append(b["conductivity_mm_h"])
paired["C_bottom"] = boundaries
assert paired.notna().all().all()
paired.to_csv(out / "conductivity.csv", index=False, float_format="%.12g")
for field in ["top", "bottom"]:
    a, b = [paired[k + "_" + field].to_numpy() for k in ["A", "C"]]
    diff = np.sign(b - a)
    diff[np.isclose(a, b, rtol=1e-12, atol=0)] = 0
    print(field, paired.groupby(diff).area_m2.sum() / paired.area_m2.sum())
