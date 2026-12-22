"""Attribute cycle periods to non-overlapping stacks and retain top flat symbols."""

import csv
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scores import REFERENCE, products, read

# Periods belong to the innermost applicable calculation, including libm.
GROUPS = {
    "erosion_yalin_with_class_shares": "yalin",
    "erosion_rill_hydraulics": "other_hydraulics",
    "continuous::erosion": "other_erosion",
    "infiltration::ponded_depth": "ponded_depth",
    "continuous::wq": "wq",
    "Timed::coupled": "other_coupled",
}


def shear_calls(binary):
    # perf reports the instruction before the return address on x86-64.
    # ASLR preserves the offset within the 4 KiB page.
    text = subprocess.check_output(["objdump", "-Cd", binary], text=True)
    body = text.split("::operands::erosion_rill_hydraulics>:\n")[1].split("\n\n")[0]
    lines = body.splitlines()
    sites = [
        (int(lines[i + 1].split(":")[0], 16) - 1) % 4096
        for i, line in enumerate(lines)
        if "call" in line and "::operands::erosion_shears>" in line
    ]
    assert len(set(sites)) == len(sites) == 2
    return dict(zip(sites, ["strip_first", "strip_second"], strict=True))


def assign(block, sites):
    if "::erosion_shears " in block and "::Physics::cell " in block:
        match = re.search(r"\s([0-9a-f]+) \S+::erosion_rill_hydraulics ", block)
        if match:
            return sites[int(match[1], 16) % 4096]
    return next((name for symbol, name in GROUPS.items() if symbol in block), "other")


def stacks(path, sites):
    cycles = Counter()
    count = 0
    for block in (path / "frames.txt").read_text().strip().split("\n\n"):
        cycles[assign(block, sites)] += int(block.split("\n", 1)[0])
        count += 1
    log = (path / "log").read_text()
    assert f"({count} samples)" in log and "lost" not in log, path
    return count, cycles


def symbols(path):
    report = (path / "report.txt").read_text()
    assert "Total Lost Samples: 0" in report
    total = int(re.search(r"Event count \(approx.\): (\d+)", report)[1])
    for line in report.splitlines():
        if "%" in line.partition("|")[0] and "|" in line:
            _, period, dso, symbol, *_ = line.split("|")
            yield dso.strip(), symbol.strip().removeprefix("[.] "), int(period), total


def main(root):
    refs = read(REFERENCE / "products.csv")
    sites = shear_calls(root / "model")
    keys = [*sites.values(), *GROUPS.values(), "other"]
    with (root / "stacks.csv").open("w") as f, (root / "symbols.csv").open("w") as g:
        stack = csv.writer(f, lineterminator="\n")
        flat = csv.writer(g, lineterminator="\n")
        stack.writerow(["id", "samples", "period", *keys])
        flat.writerow(["id", "library", "symbol", "period", "total", "percent"])
        for idx in ("1", "485", "1143", "1617", "1660"):
            for name in ("sample", "stacks"):
                assert products(root / name / idx) == {
                    v["path"]: v["sha256"] for v in refs if v["id"] == idx
                }
            n, cycles = stacks(root / "stacks" / idx, sites)
            stack.writerow([idx, n, cycles.total(), *(cycles[k] for k in keys)])
            for dso, symbol, period, total in list(symbols(root / "sample" / idx))[:15]:
                flat.writerow([idx, dso, symbol, period, total, period * 100 / total])
            print(
                idx,
                n,
                {k: round(100 * cycles[k] / cycles.total(), 2) for k in keys},
                flush=True,
            )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Enable assertions")
    main(Path(sys.argv[1]))
