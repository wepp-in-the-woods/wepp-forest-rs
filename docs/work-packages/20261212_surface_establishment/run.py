"""Compile the bounded variants only in a fresh Rust archive."""
import csv
import os
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
forest, work = (Path(s).resolve() for s in sys.argv[1:])
src = work / "rust"
src.mkdir(parents=True)
rev = "4c071f80a10300f3a75e9056e3267769df7aa243"
subprocess.run(["tar", "-xC", src], check=True, input=subprocess.check_output(
    ["git", "-C", here.parents[2], "archive", rev]))
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
env["CARGO_TARGET_DIR"] = str(src / "target")


def patch(path, pairs):
    path = src / path
    code = path.read_text()
    for old, new in pairs:
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    path.write_text(code)


surface = "src/continuous/wq/surface.rs"
patch(surface, [
    ("    live_n: f64,", """    live_n: f64,
    access: f64,
    lag: f64,
    immature: f64,
    #[cfg(test)]
    donors: [(f64,f64);2],"""),
    ("            live_n: 0.,", """            live_n: 0.,
            access: std::env::var("SOIL_ACCESS").unwrap().parse().unwrap(),
            lag: std::env::var("LAG").unwrap().parse().unwrap(),
            immature: 0.,
            #[cfg(test)]
            donors: [(0.,0.);2],"""),
    ("let c = dry * self.composition.carbon_fraction;", """let c = dry * self.composition.carbon_fraction;
        if c>0. {
            let old=self.fast.c+self.slow.c;
            let poor=if n>0. {((c/n-109.)/78.).clamp(0.,1.)} else {1.};
            self.immature=(self.immature*old+c*poor)/(old+c);
        }"""),
    ("let p = self.params;", """let mut p = self.params;
        if self.lag>0. {
            self.immature*=(-activity/self.lag).exp();
            p.efficiency*=1.-self.immature;
        }"""),
    ("top.ammonium, top.mobile);", "top.ammonium*self.access, top.mobile*self.access);"),
    ("top.mobile = remaining;", "top.mobile = remaining + (top.mobile-top.mobile*self.access);"),
    ("let d = &mut self.day;", """#[cfg(test)] {
            self.donors=[(top.mobile*self.access+no3,t.from_no3),
                         (top.ammonium*self.access+nh4,t.from_nh4)];
        }
        let d = &mut self.day;"""),
])
with (src / surface).open("a") as f:
    f.write("\n" + (here / "tracer.rs").read_text())
sys.path.insert(0, str(src / "tools"))
from replay_wq import audit, read_rows, stage
from replay_surface import check_surface, EXAMPLE

env.update(SOIL_ACCESS="1", LAG="0", ASSAY=str(work/"assay.csv"),
           INPUT=(here/"observations.csv").read_text())
subprocess.run(["cargo", "test", "--lib", "--locked", "surface::"], cwd=src, env=env, check=True)
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=src, env=env, check=True)
stage(work / "decks", forest)


def replay(case, lag):
    out = work / str(lag) / case
    out.mkdir(parents=True)
    runs = work / "decks" / case / "runs"
    config = (runs / "p1.wq").read_text().replace('model = "stock"', 'model = "coupled"')
    manifest = runs / "experiment.wq"
    manifest.write_text(config + "\n" + EXAMPLE.read_text())
    options = dict(env, LAG=str(lag), WEPP_WQ_CONFIG=str(manifest),
                   WEPP_WQ_BUDGET_FILE=str(out / "ledger.csv"),
                   WEPP_WQ_CARBON_FILE=str(out / "carbon.csv"),
                   WEPP_WQ_SURFACE_FILE=str(out / "surface.csv"))
    with (out / "daily.csv").open("wb") as stream:
        subprocess.run([src/"target/release/wepp-forest-rs", "run", "p1.run"],
                       cwd=runs, env=options, check=True, stdout=stream)
    data = audit(out, 2005, 3, 1, 3)
    check_surface(out, data)
    return {k[:3]: v for k, v in data.items() if k[3] == 1}, list(read_rows(out/"surface.csv"))


with (work / "history.csv").open("w") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow("case lag harvest uptake surface_immobilized surface_respired_c year jd base_harvest test_harvest".split())
    for case in ("annual", "silage"):
        for lag in (0, 7, 14, 28):
            data, rows = replay(case, lag)
            if not lag:
                base = data
            peak = max(data, key=lambda k: abs(data[k]["harvest"] - base[k]["harvest"]))
            totals = [sum(r[k] for r in data.values()) for k in ("harvest", "uptake")]
            flux = [sum(r[k] for r in rows) for k in ("immobilized_n", "respired_c")]
            values = [case, lag, *totals, *flux, *peak[1:], base[peak]["harvest"], data[peak]["harvest"]]
            writer.writerow([f"{v:.6f}" if isinstance(v, float) else v for v in values])
