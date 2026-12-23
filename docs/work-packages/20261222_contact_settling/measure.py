"""Bounded P11 diagnostics. All edits are to an archive of W06."""

import csv
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hillslope_study"))
from capture import change, compare, execute, rebuild
from cost import PIN


def build(root, mode):
    folder = root / "fixed-src"
    paths = [
        "src/continuous/erosion/timed.rs",
        "third_party/openwepp/erosion/erosion_operands.rs",
        "src/continuous/wave.rs",
    ]
    for path in paths:
        (folder / path).write_bytes(
            subprocess.check_output(["git", "show", f"{PIN}:{path}"])
        )
    timed = folder / paths[0]
    if mode == "work":
        with timed.open("a") as f:
            f.write("\n" + (HERE / "work.rs").read_text())
        change(
            timed,
            "let mut moving = Load::default();\n        for (i, (cell, water))",
            "observe(physics,step,widths,source,!arrivals.is_empty(),&self.mobile);\n        let mut moving = Load::default();\n        for (i, (cell, water))",
        )
        change(
            timed,
            "self.hourly_kg[h] = total(hour.exported);",
            "flush_counts(source,h);self.hourly_kg[h] = total(hour.exported);",
        )
    elif mode == "loss":
        from history import edits

        edits(timed)
    else:
        raise ValueError(mode)
    rebuild(root, mode)


def profile(root, dest):
    with (dest / "work.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "deck",
                "ofe",
                "day",
                "hour",
                "phase",
                "steps",
                "visits",
                "sources",
                "loaded",
                "multi",
                "max_sources",
                "empty",
                "empty_runs",
                "max_run",
                "active",
                "adjacent",
                "temporal",
                "repeated",
                "stranded",
            ]
        )
        for idx in [1617, 1660]:
            for mode in ["fixed", "work"]:
                p = root / "hist" / str(idx) / mode
                if not p.exists():
                    assert execute(root, p, idx, mode)[-1]
            compare(p.parent / "fixed", p)
            with (p / "log").open() as log:
                for line in log:
                    if line.startswith("CONTACT "):
                        v = list(map(int, re.findall(r"\d+", line)))
                        assert len(v) == 18 and v[5] == v[10] + v[13] + v[17]
                        writer.writerow([idx, *v])


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    mode = sys.argv[2]
    if mode == "report":
        profile(root, Path(sys.argv[3]))
    else:
        build(root, mode)
