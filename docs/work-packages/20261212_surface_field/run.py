"""Scratch-only experiments. Run with a fresh output directory."""
import csv
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REV = "4c071f80a10300f3a75e9056e3267769df7aa243"
forest, work = (Path(s).resolve() for s in sys.argv[1:])
work.mkdir(parents=True)
src = work / "rust"
src.mkdir()
subprocess.run(["tar", "-xC", src], check=True, input=subprocess.check_output(
    ["git", "-C", HERE.parents[2], "archive", REV]))
sys.path.insert(0, str(src / "tools"))
from replay_wq import stage, audit, read_rows
from replay_surface import check_surface, EXAMPLE

env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
env.update(CARGO_TARGET_DIR=str(src / "target"), FIELD_CSV=str(work / "field.csv"))
surface = src / "src/continuous/wq/surface.rs"
original = surface.read_text()
surface.write_text(original + "\n" + (HERE / "field.rs").read_text())
subprocess.run(["cargo", "test", "--locked", "--lib", "withheld_straw"], cwd=src, env=env, check=True)
assert len(list(csv.DictReader((work / "field.csv").open()))) == 18
stage(work / "decks", forest)

# Limit only the opening soil contribution. Keep mineralized N available.
# Smooth only the old queue. New decay is processed normally.
patched = original
for before, after in [
    ("let p = self.params;", """let mut p = self.params;
        if std::env::var("GROW").unwrap()=="off" {p.efficiency=0.;}"""),
    ("let (t, remaining) =", """let access:f64=std::env::var("ACCESS").unwrap().parse().unwrap();
        let excluded=top.mobile-top.mobile*access;
        let (t, remaining) ="""),
    ("turnover, top.ammonium, top.mobile);", "turnover, top.ammonium*access, top.mobile*access);"),
    ("top.mobile = remaining;", "top.mobile = remaining + excluded;"),
    ("for event in events {", """let hold:f64=std::env::var("HOLD").unwrap().parse().unwrap();
        let held=self.pending.drain(if activity>0. {hold} else {0.});
        for event in events {"""),
    ("self.react(activity, n);", "self.react(activity, n); self.pending=self.pending+held;"),
]:
    assert patched.count(before) == 1
    patched = patched.replace(before, after)

binary = src / "target/release/wepp-forest-rs"


def build(code):
    surface.write_text(code)
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=src, env=env, check=True)


def run(case, label, access=1, hold=0):
    runs = work / "decks" / case / "runs"
    out = work / label / case
    out.mkdir(parents=True)
    manifest = runs / "test.wq"
    config = (runs / "p1.wq").read_text().replace('model = "stock"', 'model = "coupled"')
    options = dict(env, GROW="off" if label == "no_growth" else "on", ACCESS=str(access), HOLD=str(hold), WEPP_WQ_CONFIG=str(manifest),
                   WEPP_WQ_BUDGET_FILE=str(out / "ledger.csv"), WEPP_WQ_CARBON_FILE=str(out / "carbon.csv"))
    if label != "legacy":
        config += "\n" + EXAMPLE.read_text()
        options["WEPP_WQ_SURFACE_FILE"] = str(out / "surface.csv")
    manifest.write_text(config)
    with (out / "daily.csv").open("wb") as stream:
        subprocess.run([binary, "run", "p1.run"], cwd=runs, env=options, check=True, stdout=stream)
    data = audit(out, 2005, 3, 1, 3)
    if label != "legacy":
        check_surface(out, data)
    if label == "identity":
        for name in ("daily", "ledger", "carbon", "surface"):
            file = name + ".csv"
            assert (out / file).read_bytes() == (work / "full" / case / file).read_bytes()
    return {k[:3]: v for k, v in data.items() if k[3] == 1}


cases = ("annual", "silage")
build(original)
base = {case: run(case, "legacy") for case in cases}
full = {case: run(case, "full") for case in cases}
build(patched)
with (work / "history.csv").open("w") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow("case variant harvest_total uptake_total immobilized_total year jd legacy_harvest variant_harvest surface_uptake peak_year peak_jd peak_surface_uptake".split())
    for case in cases:
        for label, access, hold in [("legacy", 1, 0), ("full", 1, 0), ("identity", 1, 0),
                                    ("spread", 1, .9), ("ten_pct", .1, 0), ("one_pct", .01, 0),
                                    ("none", 0, 0), ("none_spread", 0, .9), ("no_growth", 1, 0)]:
            data = (base[case] if label == "legacy" else full[case] if label == "full"
                    else run(case, label, access, hold))
            if label == "identity":
                continue
            peak = max(data, key=lambda k: abs(data[k]["harvest"] - base[case][k]["harvest"]))
            totals = [sum(v[k] for v in data.values()) for k in ("harvest", "uptake", "immobilized")]
            surface_values = [""] * 4
            if label != "legacy":
                rows = list(read_rows(work / label / case / "surface.csv"))
                high = max(rows, key=lambda v: v["immobilized_n"])
                surface_values = [sum(v["immobilized_n"] for v in rows), int(high["year"]),
                                  int(high["julian_day"]), high["immobilized_n"]]
            values = [case, label, *totals, *peak[1:], base[case][peak]["harvest"],
                      data[peak]["harvest"], *surface_values]
            writer.writerow([f"{v:.6f}" if isinstance(v, float) else v for v in values])
