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
    dead_n: f64,
    access: f64,
    retain: bool,
    seasonal: bool,"""),
    ("            live_n: 0.,", """            live_n: 0.,
            dead_n: 0.,
            access: std::env::var("SOIL_ACCESS").unwrap().parse().unwrap(),
            retain: std::env::var("RETAIN").unwrap()=="1",
            seasonal: std::env::var("SEASONAL").unwrap()=="1","""),
    ("n: self.live_n,", "n: self.live_n+self.dead_n,"),
    ("let (t, remaining) =", """let access=self.access * if self.seasonal {activity} else {1.};
        let reserved=top.mobile-top.mobile*access;
        let (t, remaining) ="""),
    ("turnover, top.ammonium, top.mobile);", "turnover, top.ammonium*access, top.mobile*access);"),
    ("top.mobile = remaining;", "top.mobile = remaining + reserved;"),
    ("top.active += d.active;", """if self.retain {
            self.dead_n+=(1.-p.turnover_return)*turnover;
            d.active=p.fresh_retained*mass.n;
        }
        top.active += d.active;"""),
    ("live_n,unresolved_c", "live_n,dead_n,unresolved_c"),
    ("            self.unresolved_c,", "            self.dead_n,\n            self.unresolved_c,"),
])
patch("tools/replay_surface.py", [
    ('if element == "c" else 0', 'if element == "c" else row["dead_n"]'),
    ('row["mineralized_n"] + row["active_transfer_n"])',
     '''row["mineralized_n"] + row["active_transfer_n"] + row["dead_n"] - last_dead)
        close(row["dead_n"] - last_dead, 0.5 * row["turnover_n"] if retain else 0.)
        last_dead = row["dead_n"]'''),
    ("def check_surface(folder, ledger):", """def check_surface(folder, ledger, retain):
    last_dead = 0."""),
])
sys.path.insert(0, str(src / "tools"))
from replay_wq import audit, read_rows, stage
from replay_surface import check_surface, EXAMPLE

# Initial mineral N, spring input and all subsequent N values normalized
# by initial residue N. Frey Tables 3.1-3.3. Endpoints are products of means.
inputs = ["sample,cn,opening,pulse,days,mass1,n1,mass2,n2",
          "winter,110.6,0,1,145,87.39,91,76.25,171",
          "constant,110.6,10,0,145,87.39,91,76.25,171",
          "colorado,187,10,0,185,73.4,180.2,0,0"]
for name, cn, initial, low, high in [
        ("stem", 187, .24, (89.7, .25), (86.6, .30)),
        ("mix", 109, .38, (75.9, .51), (76.3, .72)),
        ("leaf", 41, .99, (69, 1.13), (66.2, 1.36))]:
    for dose, (mass, final) in [(10, low), (100, high)]:
        supply = (10.94 + dose) * .15 / (1500 * initial / 100)
        inputs.append(f"{name}{dose},{cn},{supply},0,30,{mass},{mass * final / initial},0,0")
with (src / surface).open("a") as f:
    f.write("\n" + (here / "assay.rs").read_text())
subprocess.run(["cargo", "test", "--lib", "--locked", "exchange_assay"], cwd=src, check=True,
               env=dict(env, ASSAY=str(work/"assay.csv"), INPUT="\n".join(inputs),
                        SOIL_ACCESS="1", RETAIN="0", SEASONAL="0"))
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=src, env=env, check=True)
stage(work / "decks", forest)


def replay(case, label, access, seasonal, retain, fast):
    out = work / label / case
    out.mkdir(parents=True)
    runs = work / "decks" / case / "runs"
    config = (runs / "p1.wq").read_text().replace('model = "stock"', 'model = "coupled"')
    manifest = runs / "experiment.wq"
    manifest.write_text(config + "\n" + EXAMPLE.read_text().replace("0.71", str(fast)))
    options = dict(env, RETAIN=str(int(retain)), SOIL_ACCESS=str(access), SEASONAL=str(int(seasonal)),
                   WEPP_WQ_CONFIG=str(manifest), WEPP_WQ_BUDGET_FILE=str(out / "ledger.csv"),
                   WEPP_WQ_CARBON_FILE=str(out / "carbon.csv"), WEPP_WQ_SURFACE_FILE=str(out / "surface.csv"))
    with (out / "daily.csv").open("wb") as stream:
        subprocess.run([src/"target/release/wepp-forest-rs", "run", "p1.run"],
                       cwd=runs, env=options, check=True, stdout=stream)
    data = audit(out, 2005, 3, 1, 3)
    check_surface(out, data, retain)
    return {k[:3]: v for k, v in data.items() if k[3] == 1}, list(read_rows(out/"surface.csv"))


with (work / "history.csv").open("w") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow("case variant harvest uptake surface_immobilized surface_mineralized dead_end live_end year jd base_harvest test_harvest".split())
    for case in ("annual", "silage"):
        for label, access, seasonal, retain, fast in [
            ("base", 1, False, False, .71), ("retain", 1, False, True, .71),
            ("activity", 1, True, False, .71), ("both", 1, True, True, .71),
            ("tenth", .1, False, False, .71), ("tenth_retain", .1, False, True, .71),
            ("uniform", 1, False, False, .39), ("uniform_retain", 1, False, True, .39),
        ]:
            data, rows = replay(case, label, access, seasonal, retain, fast)
            if label == "base":
                base = data
            peak = max(data, key=lambda k: abs(data[k]["harvest"] - base[k]["harvest"]))
            totals = [sum(r[k] for r in data.values()) for k in ("harvest", "uptake")]
            flux = [sum(r[k] for r in rows) for k in ("immobilized_n", "mineralized_n")]
            values = [case, label, *totals, *flux, rows[-1]["dead_n"], rows[-1]["live_n"],
                      *peak[1:], base[peak]["harvest"], data[peak]["harvest"]]
            writer.writerow([f"{v:.6f}" if isinstance(v, float) else v for v in values])
