"""Write reference-only summaries. No revised model scores."""

import hashlib
import json

import pandas as pd
from histories import ref, sha, x

out = x / "results"
l = pd.read_csv(x / "A.ledger.csv")
prior = pd.read_csv(ref / "verified.csv")
assert len(l) == 601 and (l.hbp == prior.new_sha256).all()
a = l.area_m2.sum()
d = pd.read_csv(x / "A.daily.csv", index_col="date", parse_dates=True)
h = pd.read_parquet(x / "A.hills.parquet")
assert d.index.equals(h.index)
season = h[
    [
        "P",
        "RM",
        "et",
        "Snow-Water",
        "depth_m",
        "SoilWaterTotal",
        "ProfilePorosityCap",
        "omitted_mm",
    ]
].copy()
for key in ["surface_m3", "lateral_m3", "bottom_drainage_m3"]:
    season[key] = h[key]
for key in [
    "spring_m3",
    "spill_admitted_m3",
    "channel_recharge_m3",
    "closing_shallow_m3",
    "gauge_m3",
    "hills_kg",
    "outlet_kg",
    "q",
]:
    season[key] = d[key]
season.loc["1996-12-29":"1997-01-04"].to_csv(out / "january.csv", index_label="date")
totals = []
for period, months in [
    ("full", range(1, 13)),
    ("Nov-Mar", [11, 12, 1, 2, 3]),
    ("Apr-Jul", [4, 5, 6, 7]),
    ("Aug-Oct", [8, 9, 10]),
]:
    z = season.loc[season.index.month.isin(months)]
    cols = [
        "P",
        "RM",
        "et",
        "omitted_mm",
        "hills_kg",
        "outlet_kg",
        *[k for k in season if k.endswith("_m3") and k != "closing_shallow_m3"],
    ]
    row = {"period": period, "days": len(z)}
    for k in cols:
        if k.endswith("_m3"):
            row[k[:-3] + "_mm"] = z[k].sum() / 46 * 1000 / a
        else:
            row[k] = z[k].sum() / 46
    for k in [
        "Snow-Water",
        "depth_m",
        "SoilWaterTotal",
        "ProfilePorosityCap",
        "closing_shallow_m3",
        "q",
    ]:
        row["mean_" + k] = z[k].mean()
    totals.append(row)
pd.DataFrame(totals).to_csv(out / "reference.csv", index=False)
hashes = {}
for arm in ["A", "C", "F"]:
    hashes[arm] = [
        sha(x / arm / str(i) / f"p{i}.soil.yaml")
        if arm != "A"
        else sha(x / arm / str(i) / f"p{i}.sol")
        for i in range(1, 602)
    ]
    hashes[arm + "_controls"] = [
        sha(x / arm / str(i) / "run.toml") for i in range(1, 602)
    ]
assert hashes["C_controls"] == hashes["F_controls"]
summary = {
    "inputs_sha256": sha(x / "inputs.sha256"),
    "hills": len(l),
    "days": int(l.days.sum()),
    "ofes": int(l.ofes.sum()),
    "area_m2": a,
    "snow_hours": int(l.hours.sum()),
    "max_snow_mass_m": l.max_mass_m.max(),
    "max_snow_energy_as_m": l.max_heat_m.max(),
    "max_abs_m3": l.filter(like="_max_m3").max().to_dict(),
    "signed_drift_m3": l.filter(like="_drift_m3").sum().to_dict(),
    "negative_m3": l.filter(like="_negative_m3").sum().to_dict(),
    "et_counts": l.filter(regex="_negative$").sum().to_dict(),
}
for key, values in {**hashes, "HBP": l.hbp.tolist()}.items():
    summary[key + "_sha256"] = hashlib.sha256(
        "".join(h + "\n" for h in values).encode()
    ).hexdigest()
(out / "historical.json").write_text(json.dumps(summary, indent=2) + "\n")
print(len(h), a)
