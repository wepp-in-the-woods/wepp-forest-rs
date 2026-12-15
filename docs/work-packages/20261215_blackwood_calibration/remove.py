"""Source attribution only. Keep water and all daily parameters unchanged."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

work = Path(sys.argv[1]).resolve()
build = work / "observer"
out = work / "remove"
out.mkdir()
hills = pd.read_csv(work / "report/hills.csv")
ids = sorted(hills[hills.cover == "bare"].hill.to_list())
assert ids == [334, 535, 547, 550, 556]
assert (
    len(hills[hills.cover == "bare"])
    == pd.read_csv(work / "report/supply.csv").query("group=='bare'")["count"].iloc[0]
)
source = build / "src/channel.rs"
s = source.read_text()
line = "*hill = passes.inflow(index, day_index);"
assert s.count(line) == 1
injection = f"if {ids}.contains(&id) {{hill.classes = [0.;5];}}"
source.write_text(s.replace(line, line + "\n" + injection))
try:
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=build, check=True)
    (out / "binary").write_bytes((build / "target/release/wepp-forest-rs").read_bytes())
    (out / "binary").chmod(0o755)
finally:
    source.write_text(s)

d = pd.read_csv(work / "inputs.csv", index_col=0, parse_dates=["date"])
v = pd.read_csv(work / "daily_daily.csv", index_col=0, parse_dates=["date"])
a = pd.read_csv(work / "bw.csv")
a.index = pd.to_datetime(a.year.astype(str) + a.j.astype(str).str.zfill(3), format="%Y%j")
d["removed"] = a[a.hill.isin(ids)].groupby(level=0).sediment.sum().reindex(d.index, fill_value=0)
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}


def route(trial):
    dest = out / trial
    src = work / "daily" / trial
    dest.mkdir()
    with (dest / "budget").open("wb") as log, (dest / "sample").open("wb") as sample:
        subprocess.run(
            [out / "binary", "watershed", src / "runs/pw0.run", dest / "routed", "--threads", "2"],
            stdout=log,
            stderr=sample,
            env=env,
            check=True,
        )
    for f in ["chan.out", "chanwb.out"]:
        assert (src / "routed" / f).read_bytes() == (dest / "routed" / f).read_bytes()
    x = pd.read_csv(dest / "routed/water_events.csv", float_precision="round_trip")
    ref = pd.read_csv(src / "routed/water_events.csv", float_precision="round_trip")
    assert x.iloc[:, :5].equals(ref.iloc[:, :5])
    x.index = d.index
    assert (x.outlet_sediment_kg >= 0).all()
    return x.outlet_sediment_kg


trials = ["k1_s19", *(work / "daily_selection.txt").read_text().splitlines(), "k0_s19"]
rows = []
with ThreadPoolExecutor(4) as pool:
    for trial, result in zip(trials, pool.map(route, trials)):
        for period, days in [
            ("full", d),
            ("fit", d.loc["1982":"1985"]),
            ("test", d.loc["1986":"1992-09-29"]),
        ]:
            groups = {"all": days.index}
            if period != "full":
                high = days[days.event > 0].groupby("event").obs_kg.sum().nlargest(2).index
                for label, mask in [
                    ("outside", days.event == 0),
                    ("two largest", days.event.isin(high)),
                    ("other events", (days.event > 0) & ~days.event.isin(high)),
                ]:
                    groups[label] = days.index[mask]
            for label, ix in groups.items():
                change = v.loc[ix, trial] - result.loc[ix]
                day = change.abs().idxmax()
                rows.append(
                    {
                        "period": period,
                        "trial": trial,
                        "group": label,
                        "days": len(ix),
                        "obs_kg": days.obs_kg.loc[ix].sum() if period != "full" else None,
                        "removed_kg": days.removed.loc[ix].sum(),
                        "delivered_kg": change.sum(),
                        "initial_kg": v.loc[ix, trial].sum(),
                        "remaining_kg": result.loc[ix].sum(),
                        "max_date": day.date(),
                        "before_kg": v.loc[day, trial],
                        "after_kg": result[day],
                    }
                )
pd.DataFrame(rows).to_csv(work / "report/removal.csv", index=False, float_format="%.12g")
