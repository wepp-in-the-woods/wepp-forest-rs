"""Check parsed horizon ratios and the effective remapped conductivity multiplier."""

import sys
from pathlib import Path

import pandas as pd
from study import write

work = Path(sys.argv[1])
dest = Path(sys.argv[2])
runs = work / "P25/full/distributed/runs"
rows = []
for h in range(1, 602):
    for s in (runs / f"p{h}.sol").read_text().splitlines():
        a = s.split()
        if len(a) == 11 and a[0][0].isdigit():
            rows.append((float(a[0]), float(a[3])))
source = pd.DataFrame(rows, columns=["depth_mm", "ratio"])
assert source.ratio.value_counts().to_dict() == {25: 6901, 1: 3085}
write(
    source.groupby(["depth_mm", "ratio"]).size().reset_index(name="horizons"),
    dest,
    "horizons",
)

z = pd.read_csv(Path(sys.argv[3]) / "mapped.csv")
a = z[z.model.eq("S")].drop(columns="model").reset_index(drop=True)
pd.testing.assert_frame_equal(
    a, z[z.model.eq("D")].drop(columns="model").reset_index(drop=True)
)
g = a.groupby(["hill", "ofe"])
assert g.ngroups == 2335 and (a.layer == g.cumcount() + 1).all()
a["base_mm"] = (g.depth_m.transform("max") * 1000).round().astype(int)
a["bottom_mm"] = (a.depth_m * 1000).round().astype(int)
a["multiplier"] = a.k / a.k_unit
a["k_mm_h"] = a.k * 3.6e6
sites = (
    pd.read_csv(dest / "hills.csv")
    .query("period=='peak' and model=='D'")
    .set_index("hill")
)
a["group"] = a.hill.map(sites.ratio)
a["bed_mm_h"] = a.hill.map(sites.bed_mm_h)
a["input_mm"] = a.hill.map(sites.input_depth_mm)
a["toe"] = a.ofe.eq(a.hill.map(sites.ofes))
a["last"] = a.bottom_mm.eq(a.base_mm)
write(
    a.groupby(["input_mm", "base_mm", "bottom_mm", "group", "bed_mm_h"])
    .agg(
        ofes=("ofe", "size"),
        min_multiplier=("multiplier", "min"),
        max_multiplier=("multiplier", "max"),
        min_k_mm_h=("k_mm_h", "min"),
        max_k_mm_h=("k_mm_h", "max"),
    )
    .reset_index(),
    dest,
    "depth",
)
write(a[a.hill.isin([417, 572])], dest, "examples")
print(
    a[a["last"]]
    .groupby(["group", "base_mm", "bed_mm_h"])
    .multiplier.agg(["size", "min", "max"])
)
print(
    a[a.hill.isin([417, 572])][
        ["hill", "ofe", "bottom_mm", "multiplier", "k_mm_h"]
    ].round(3)
)
