"""Instrument the previous scratch source copy. Require unchanged full pass bytes."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from shutil import copytree, ignore_patterns


def amend(path, key, value):
    s = path.read_text()
    assert s.count(key) == 1, key
    path.write_text(s.replace(key, value))


def build(prior, work):
    root = work / "model"
    copytree(prior / "model", root, ignore=ignore_patterns("target"))
    src = root / "src/continuous"
    driver = src / "driver.rs"
    soil = src / "soil.rs"
    amend(
        soil,
        "    pub fn percolate(&mut self, input:",
        """    pub(super) fn contact_k(&self, i:usize) -> f32 {
        if i+1==self.layers.len(){ self.bottom.conductivity(&self.layers[i],true) }
        else {self.layers[i].frost_k}
    }
    pub fn percolate(&mut self, input:""",
    )
    amend(
        driver,
        "        let seepage = c.percolate(surface)?;",
        """        if let Some((y,j,i))=self.day {
            eprint!("K,{y},{j},{i},{h},{surface}");
            for (k,l) in c.layers.iter().enumerate(){
                eprint!(",{},{},{},{},{},{}",l.st,l.dz,c.contact_k(k),l.lateral_k,l.hk,l.ks);
            }
            eprintln!();
        }
        let seepage = c.percolate(surface)?;""",
    )
    for idx in ["h", "hour"]:
        key = (
            "                let flux = column.drain_link("
            if idx == "h"
            else "                let flux = if hourly_balance {"
        )
        code = """                if let Some((y,j,i))=link.day {
                    eprint!("G,{y},{j},{i},{HOUR},{gradient},{length}");
                    for l in &column.layers {eprint!(",{}",l.st);}
                    eprintln!();
                }
"""
        amend(driver, key, code.replace("HOUR", idx) + key)
    subprocess.run(
        ["cargo", "build", "--locked", "--release", "-j", "24"], cwd=root, check=True
    )


def run(task):
    prior, work, basin, mode = task
    source = prior / basin / (mode + "-same")
    home = work / basin / mode
    home.mkdir(parents=True)
    for name in ["inflow", "study-arm", "runs"]:
        (home / name).symlink_to(source / name)
    with (home / "stdout").open("x") as out, (home / "err").open("x") as err:
        subprocess.run(
            [
                work / "model/target/release/wepp-forest-rs",
                "hillslopes",
                home / "hill",
                home / "runs/p1.run.toml",
                "--threads",
                "1",
            ],
            cwd=home,
            stdout=out,
            stderr=err,
            check=True,
        )
    assert (home / "hill/H1.hbp").read_bytes() == (
        source / "hills/1/H1.hbp"
    ).read_bytes()
    print("verified", basin, mode)


if __name__ == "__main__":
    prior, work = (Path(x).resolve() for x in sys.argv[1:])
    build(prior, work)
    with ThreadPoolExecutor(4) as pool:
        list(
            pool.map(
                run, [(prior, work, b, m) for b in ("cedar", "blackwood") for m in "DS"]
            )
        )
