"""Observe the forcing selected on the largest daily and peak changes at 8/h."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from thaw_build import BINARY, FROST, replace, sha
from trials import CASES, run

WATCH = """(d.year == 1997 && matches!(julian,60|61|68))
                || (d.year == 1999 && matches!(julian,16|17|54|55|56|59))"""

# Record the opening state and the timed partition used by each physical column.
RAIN = """
            if watch {
                let rain = partition.as_ref().unwrap().rain;
                println!("RAIN,{},{julian},{},{melt_event},{natural_m},{net},{rain:?}",d.year,index+1);
            }
"""


def observe(args):
    work, archive, arm = args
    dest = work / "watch" / arm
    shutil.copytree(
        work / "model", dest / "model", ignore=shutil.ignore_patterns("target")
    )
    code = dest / "model/src/continuous"
    if arm == "parent":
        marker = "    pub(super) fn frozen(&self)"
        original = (archive / "model/src/continuous/frost.rs").read_text()
        (code / "frost.rs").write_text(replace(original, marker, FROST + marker))
    driver = code / "scheduled.rs"
    text = replace(
        driver.read_text(), "d.year == 1997 && (34..=68).contains(&julian)", WATCH
    )
    anchor = "            let substeps = if hourly_balance { 24 } else { 1 };"
    driver.write_text(
        replace(text, anchor, RAIN.replace("if watch", "if " + WATCH) + anchor)
    )
    with (dest / "build.log").open("x") as log:
        subprocess.run(
            [
                "cargo",
                "build",
                "--release",
                "--offline",
                "--locked",
                "-j",
                "10",
                "--bin",
                "wepp-forest-rs",
            ],
            cwd=dest / "model",
            stdout=log,
            stderr=log,
            check=True,
        )
        print(sha(dest / BINARY), file=log)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda case: run(dest, archive, case), [CASES[0], CASES[2]]))


if __name__ == "__main__":
    w, v = map(Path, sys.argv[1:])
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(observe, [(w, v, arm) for arm in ("parent", "trial")]))
