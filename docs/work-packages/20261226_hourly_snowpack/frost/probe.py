"""Replay only the 12 N4 failures in scratch. Observe the existing exchange."""

import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
REV = "48fd2247"
root, work = [Path(p).resolve() for p in sys.argv[1:]]
if (root / ".git").exists() or root == Path.cwd().resolve():
    raise ValueError("Use a scratch source archive for diagnostics")
with (HERE.parent / "n4/failures.csv").open() as f:
    jobs = list(csv.DictReader(f))
with (HERE.parent / "n4/runs.csv").open() as f:
    runs = {(r["id"], r["key"]): r for r in csv.DictReader(f)}
subprocess.run(
    ["sha256sum", "--quiet", "-c", HERE.parent / "n4/inputs.sha256"],
    cwd=work,
    check=True,
)


def patch(name, *edits):
    p = root / "src/continuous" / name
    s = subprocess.check_output(
        ["git", "show", REV + ":src/continuous/" + name], text=True
    )
    for token, extra in edits:
        assert s.count(token) == 1, (token, s.count(token))
        s = s.replace(token, extra)
    p.write_text(s)


dates = sorted({date.fromisoformat(job["date"]) for job in jobs})
match = "|".join(d.strftime("(%Y,") + str(d.timetuple().tm_yday) + ")" for d in dates)
patch(
    "driver.rs",
    (
        "                    f.ingress(column);",
        """                    f.diag = matches!((d.year,julian),DATES);
                    if f.diag { eprintln!("DAY,{},{}",d.year,julian); }
                    f.ingress(column);""".replace("DATES", match),
    ),
)
patch(
    "frost.rs",
    (
        "    bottom_water: Depth,",
        "    pub(super) diag: bool,\n    bottom_water: Depth,",
    ),
    (
        "            bottom_water: 0.,",
        "            diag:false,\n            bottom_water: 0.,",
    ),
    (
        "            e.st_m = soil.st;",
        """            if self.diag {
                eprintln!("IN,{start},{},{},{},{},{},{},{},{},{},{},{}",soil.st,soil.ice,l.thetdr,e.yst_m,e.nwfrzz_m,l.frozen_depth_m,l.dg_m,shortfall,l.saxton.fc,l.upper_limit_m,frozen);
                for v in &self.fine[start..end] {
                    eprintln!("CELL,{},{},{}",v.slfsd_m,v.slsic_m,v.slsw_theta);
                }
            }
            e.st_m = soil.st;""",
    ),
    (
        "            start = end;\n        }\n    }\n    // FROSTN imports",
        """            if self.diag {
                eprintln!("OUT,{start},{shortfall},{}",e.nwfrzz_m);
                for v in &self.fine[start..end] {eprintln!("THETA,{}",v.slsw_theta);}
            }
            start=end;
        }
        self.dump("ingress");
    }
    fn dump(&self,label:&str){
        if self.diag {
            let liq:Depth=self.fine.iter().map(|v|Self::fine_layer_unfrozen_depth_m(v)*v.slsw_theta).sum();
            let ice:Depth=self.fine.iter().map(|v|v.slsic_m).sum();
            let reserve:Depth=self.exchange.iter().map(|e|e.nwfrzz_m).sum();
            eprintln!("SUM,{label},{liq},{ice},{reserve},{},{},{}",self.ponded,self.bottom_water,liq+ice+reserve+self.ponded+self.bottom_water);
        }
    }
    // FROSTN imports""",
    ),
    (
        "        // WATDST updates FGCYCL",
        """        self.dump("hour");
        // WATDST updates FGCYCL""",
    ),
    (
        "        self.daily_exchange = DailyExchange::Published;",
        """        self.dump("publish");
        self.daily_exchange = DailyExchange::Published;""",
    ),
)
subprocess.run(["cargo", "build", "--locked", "--release"], cwd=root, check=True)


def run(job):
    import hashlib

    folder = work / job["id"]
    key = job["key"]
    deck = folder / (key + ".toml")
    assert (
        hashlib.sha256(deck.read_bytes()).hexdigest() == runs[job["id"], key]["sha256"]
    )
    name = job["id"] + key
    with (root / (name + ".txt")).open("w") as log:
        result = subprocess.run(
            [
                root / "target/release/wepp-forest-rs",
                "hillslopes",
                root / ("check-" + name),
                deck.name,
                "--threads",
                "1",
            ],
            cwd=folder,
            stderr=log,
            check=False,
            stdout=log,
        )
        assert result.returncode != 0


with ThreadPoolExecutor(12) as pool:
    list(pool.map(run, jobs))
