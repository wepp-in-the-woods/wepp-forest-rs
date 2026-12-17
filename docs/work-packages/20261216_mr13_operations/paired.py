"""Run both hosts on a P11 CLI pulse with no start clock, in scratch."""

import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path("tools").resolve()))
from replay_wq import compare, key, read_rows

revised, binary, root = (Path(x).resolve() for x in sys.argv[1:])
runs = root / "runs"
shutil.copytree(revised / "cases/multi/runs", runs)
(root / "output").mkdir()


def template(name):
    return subprocess.check_output(
        [
            "git",
            "-C",
            "/workdir/wepp-forest",
            "show",
            "b96bfced25b7388e930100693f5549df93375a99:tests/fixtures/wepp_wq_hillslope/" + name,
        ],
        text=True,
    ).splitlines()


control = template("p1.wq")[:16] + ["3"]
soil = template("soil")
soil[26:31] = ["pool: 1 1 1 1 1"] * 5
for name, management in [("up", "manage"), ("down", "quiet"), ("down", "quiet")]:
    control += ["header"] * 3 + [management, name, "1 0 0 0 0"]
    profile = soil[:38] + (["1 1 1 1 1 1 1 1"] if name == "up" else [])
    (runs / name).write_text("\n".join(profile) + "\n")
(runs / "legacy").write_text("\n".join(control) + "\n")
path = runs / "p11.cli"
days = path.read_text().splitlines()
pulse = days[194].split()
assert pulse[:4] == ["28", "6", "2000", "0.0"]
pulse[3:7] = ["72.0", "1.0", "0.5", "1.1"]
days[194] = " ".join(pulse)
path.write_text("\n".join(days) + "\n")
(runs / "ordinary.toml").write_text((runs / "late.run.toml").read_text().split("[[inputs.rain_events]]")[0])
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
for name, manifest, cmd in [
    ("forest", "legacy", [binary]),
    ("rust", "p11.wq", [Path("target/release/wepp-forest-rs").resolve(), "run", "ordinary.toml"]),
]:
    with (root / (name + ".log")).open("wb") as out:
        subprocess.run(
            cmd,
            cwd=runs,
            env=dict(
                env, WEPP_WQ_CONFIG=str(runs / manifest), WEPP_WQ_BUDGET_FILE=str(root / (name + ".csv"))
            ),
            input=(runs / "p11.run").read_bytes(),
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (root / "forest.log").read_text()
data = {key(r): r for r in read_rows(root / "rust.csv")}
assert len(data) == 9864
with (root / "comparison.csv").open("w") as out, (root / "first.csv").open("w") as first:
    compare(csv.writer(out), "P11", data, root / "forest.csv", csv.writer(first))
