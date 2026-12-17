"""Observe H062 in a fresh Rust 1.0.0 export. No changes to the checkout or release."""

import csv
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from basins import checksum, env
from verify import REV, ROOT

# The fixture already present in the source provides the V7778 geometry and soil.
TRIAL = """
    #[test]
    fn inspect_hourly_withdrawal() {
        for demand_mm in [0.1_f32,0.2,0.4,1.1,1.2] {
            let mut c = frost_column();
            for layer in &mut c.layers {
                layer.st = 0.;
                layer.ice = 0.;
            }
            c.layers[0].st = 0.0001;
            c.layers[1].st = 0.001;
            let deep = c.percolate(-demand_mm/1000.);
            eprintln!("PROBE,{},{},{},{}",demand_mm,c.layers[0].st*1000.,c.layers[1].st*1000.,deep*1000.);
        }
    }
"""


def run(panel, scratch):
    scratch.mkdir()
    source = scratch / "source"
    source.mkdir()
    archive = scratch / "source.tar"
    subprocess.run(
        ["git", "archive", REV, "-o", archive], cwd=ROOT.parents[4], check=True
    )
    subprocess.run(["tar", "xf", archive, "-C", source], check=True)
    soil = source / "src/continuous/soil.rs"
    contents = soil.read_text()
    needle = "    fn frost_column() -> Column {"
    assert contents.count(needle) == 1
    soil.write_text(contents.replace(needle, TRIAL + needle))
    cargo_env = dict(os.environ, CARGO_TARGET_DIR=str(scratch / "target"))
    command = [
        "cargo",
        "test",
        "--locked",
        "--offline",
        "--lib",
        "-j",
        "8",
        "inspect_hourly_withdrawal",
        "--",
        "--nocapture",
    ]
    run_test = subprocess.run(
        command,
        env=cargo_env,
        cwd=source,
        check=True,
        stderr=subprocess.PIPE,
        text=True,
    )
    tests = [
        r.split(",")[1:] for r in run_test.stderr.splitlines() if r.startswith("PROBE,")
    ]
    assert len(tests) == 5
    with (scratch / "withdrawal.csv").open("w") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["demand_mm", "first_after_mm", "second_after_mm", "deep_mm"])
        table.writerows(tests)
    soil.write_text(contents)
    # Observe arguments at the hillside call only. Daily and channel paths are separate.
    module = source / "src/continuous/mod.rs"
    point = "deep += column.percolate(hour_input);"
    code = module.read_text()
    assert code.count(point) == 1
    module.write_text(
        code.replace(
            point,
            'if hour_input < 0. { eprintln!("DRAW {} {julian} {} {hour} {hour_input}",d.year,index+1); }\n                    '
            + point,
        )
    )
    subprocess.run(
        ["cargo", "build", "--locked", "--offline", "-j", "8"],
        cwd=source,
        env=cargo_env,
        check=True,
    )
    exe = scratch / "target/debug/wepp-forest-rs"
    with (ROOT / "data/panel.csv").open() as f:
        cases = [
            r
            for r in csv.DictReader(f)
            if r["balance"] == "hourly" and int(r["matched"])
        ]

    def replay(row):
        orig = panel / row["case"] / "rust"
        folder = scratch / "screen" / row["case"]
        runs = folder / "runs"
        shutil.copytree(orig / "runs", runs)
        (folder / "output").mkdir()
        cfg = env.copy()
        if row["wq"]:
            cfg.update(
                WEPP_WQ_CONFIG=str(runs / row["wq"]),
                WEPP_WQ_BUDGET_FILE=str(folder / "ledger.csv"),
            )
        with (folder / "daily.csv").open("wb") as f:
            log = subprocess.run(
                [exe, "run", Path(row["input"]).name + ".toml"],
                cwd=runs,
                env=cfg,
                stdout=f,
                stderr=subprocess.PIPE,
                check=True,
            ).stderr
        assert checksum(folder / "daily.csv") == checksum(orig / "daily.csv"), row[
            "case"
        ]
        return sum(line.startswith(b"DRAW ") for line in log.splitlines())

    with ThreadPoolExecutor(8) as pool:
        counts = list(pool.map(replay, cases))
    print(len(counts), "hourly histories, negative hillside inputs", sum(counts))
    assert len(counts) == 168 and sum(counts) == 0


if __name__ == "__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
