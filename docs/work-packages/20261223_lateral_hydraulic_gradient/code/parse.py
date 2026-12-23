from pathlib import Path
import pandas as pd, numpy as np, json

cols = "year day ofe hour layer area slope length input dz opening ice wp fc ul threshold ks lateral_k hk coca cpm rock down up lat return closing postperc prelat".split()
out = Path("results")
parts = []
for file in sorted(Path("raw").glob("[SD][0-9]*.log")):
    rows = [
        json.loads(s[3:]) for s in file.read_text().splitlines() if s.startswith("BW,")
    ]
    q = pd.DataFrame(rows, columns=cols)
    q["mode"] = file.name[0]
    q["hill"] = int(file.stem[1:])
    parts.append(q)
a = pd.concat(parts, ignore_index=True)
a[cols[:5]] = a[cols[:5]].astype(int)
keys = ["mode", "hill", "year", "day", "ofe", "hour"]
assert a.groupby(keys + ["layer"]).size().eq(1).all()
assert a.groupby(keys[:-1]).hour.nunique().eq(24).all()
assert a.ice.eq(0).all()
# Reapply the instrumented upward excess transfers in bottom-up order.
a["before_debit"] = a.prelat.copy()
for _, g in a.groupby(keys):
    depth = np.float32 if g["mode"].iloc[0] == "S" else np.float64
    idx = list(g.index)
    for i, j in reversed(list(zip(idx, idx[1:]))):
        if a.at[j, "up"] > 0:
            a.at[j, "before_debit"] = a.at[j, "ul"]
            a.at[i, "before_debit"] = depth(a.at[i, "before_debit"]) + depth(
                a.at[j, "up"]
            )
full = a.before_debit >= a.ul
a["supported"] = full.groupby([a[k] for k in keys]).shift(-1, fill_value=True)
assert not ((a.lat > 0) & (~a.supported)).any()
a["direct"] = (
    a.input
    * a.dz.where(a.layer <= 2, 0.0)
    / a.dz.where(a.layer <= 2, 0.0).groupby([a[k] for k in keys]).transform("sum")
)
a["evap"] = a.postperc - a.prelat
a.to_csv(out / "blackwood.csv", index=False)
print(
    a.shape,
    a.groupby(["mode", "hill", "ofe"]).layer.max(),
    a[["wp", "fc", "ul", "ks", "ice", "input"]].min(),
)
print(a[(a.lat > 0) & (~a.supported)].shape)
print(
    a[(a.hill == 572) & (a.ofe == 1) & (a.year == 2005) & (a.hour == 14)][
        [
            "mode",
            "layer",
            "dz",
            "ks",
            "opening",
            "input",
            "before_debit",
            "ul",
            "threshold",
            "lat",
            "down",
            "up",
        ]
    ]
    .round(7)
    .to_string(index=False)
)
print(a.loc[a.layer == a.groupby(keys).layer.transform("max"), "down"].max())
