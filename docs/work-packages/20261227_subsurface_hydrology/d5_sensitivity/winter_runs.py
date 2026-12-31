"""Observe the scheduled winter decision and intervene only on March 1."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from impact_runs import BINARY, launch, sha

FROST = r"""
    pub(super) fn probe(&self) -> (Depth,Depth,Depth,bool) {
        let front=self.front_depths();
        (front.frdp,front.thdp,self.fine[0].slsic_m,self.front_retired)
    }
"""
GATE = r"""
            let watch = d.year == 1997 && (45..=68).contains(&julian);
            let entered = winter;
            let winter = if watch && julian==60 && index==24 && std::path::Path::new("invert").exists() {
                assert!(d.tmin>0. && pack.depth==0. && !pack.pending() && timed.is_none());
                !entered
            } else {entered};
            if watch {
                let f=frost.as_ref().unwrap();
                let (front,thaw,ice,retired)=f.probe();
                let timed_winter=timed.is_some_and(|rain| rain.winter);
                println!("OPEN,{julian},{},{},{},{},{},{},{},{front},{thaw},{ice},{retired},{timed_winter},{entered},{winter}",
                         index+1,d.tmin,d.tmax,d.prcp,pack.swe(),pack.pending_m(),f.frozen());
            }
"""
HOURLY = r"""
                            if watch && index==24 {
                                let (front,thaw,ice,retired)=f.probe();
                                println!("HOUR,{julian},{air},{raw_air},{snow},{front},{thaw},{ice},{retired}");
                            }
"""
RELEASE = r"""
            if watch {
                println!("CLOSE,{julian},{},{snow_m},{},{},{natural_m},{winter_input}",index+1,pack.swe(),pack.pending_m());
            }
"""


def build(work, archive, extra=()):
    shutil.copytree(
        archive / "model", work / "model", ignore=shutil.ignore_patterns("target")
    )
    code = work / "model/src/continuous"
    for file, anchor, snippet in [
        ("frost", "    pub(super) fn frozen(&self)", FROST),
        (
            "scheduled",
            "            let input = winter.then(||",
            GATE if not extra else GATE.replace("45..=68", "34..=44"),
        ),
        (
            "scheduled",
            "                        }\n                    },\n                )?;\n                snow_m=",
            HOURLY,
        ),
        ("scheduled", "            let application = if irrigated {", RELEASE),
        *extra,
    ]:
        path = code / (file + ".rs")
        text = path.read_text()
        assert text.count(anchor) == 1, anchor
        path.write_text(text.replace(anchor, snippet + anchor))
    with (work / "build.log").open("x") as log:
        subprocess.run(
            ["cargo", "build", "--locked", "--offline", "--release", "-j", "8"],
            cwd=work / "model",
            stdout=log,
            stderr=log,
            check=True,
        )
        print(sha(work / BINARY), file=log)


def trials():
    for k in (8, 16):
        for arm in ("observed", "inverted"):
            yield arm, 1, k, 40
    yield "observed", 0.5, 8, 80


def replay(work, archive, case):
    arm, t, k, n = case
    src = archive / f"integrated/{t}-{k}/cedar/D-room-{n}"
    dst = work / f"{arm}-{n}-{k}"
    dst.mkdir()
    if arm == "inverted":
        (dst / "invert").touch()
    launch(work, dst, (src / "sync").read_text().strip(), src)


if __name__ == "__main__":
    work, archive = map(Path, sys.argv[1:])
    build(work, archive)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda case: replay(work, archive, case), trials()))
