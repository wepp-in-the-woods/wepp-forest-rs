"""Run in fresh scratch, retaining process streams and file evidence."""

import shutil
import subprocess
import sys
from pathlib import Path


def stage(root):
    shutil.copytree("examples/delicate-game", root / "delicate-game")
    runs = root / "runs"
    shutil.copytree("examples/run-files", runs, ignore=shutil.ignore_patterns("output"))
    source = (runs / "p1.run.toml").read_text()
    for i in range(1, 5):
        control = source.replace("id = 1", f"id = {i}").replace("H1.", f"H{i}.")
        if i % 2:
            control = control.replace("p1.cli", f"missing{i}.cli")
        (runs / f"p{i}.run.toml").write_text(control)
    return runs


def chemistry(root, i):
    folder = root / str(i)
    shutil.copytree("diagnostics/hillslopes/wq/indian_spray", folder)
    path = folder / "hill.toml"
    path.write_text(f"""schema = "wepp-forest-hillslope-runfile-v1"
run_name = "Indian Head"
unit_system = "metric"
hillslope_id = {i}
water_balance = "hourly"
years = 1
[inputs]
management = "p2.man"
slope = "p2.slp"
climate = "p2.cli"
soil = "p2.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"
[outputs]
pass = "H{i}.hbp"
[water_quality]
config = "p2.wq"
""")
    return path


def main(binary, root):
    runs = stage(root)
    a, b = [chemistry(runs, i) for i in (1, 2)]
    manifest = b.with_name("p2.wq")
    manifest.write_text(manifest.read_text().replace('p2.chm"', 'absent.chm"'))
    for name, controls in [
        ("four", sorted(runs.glob("p[1-4].run.toml"))),
        ("valid", [runs / f"p{i}.run.toml" for i in (2, 4)]),
        ("third", [runs / "p3.run.toml"]),
        ("late", [a, b]),
    ]:
        output = root / name
        result = subprocess.run(
            [binary, "hillslopes", output, *controls], check=False, capture_output=True
        )
        for stream in ("stdout", "stderr"):
            (root / f"{name}.{stream}").write_bytes(getattr(result, stream))
        print(
            name,
            result.returncode,
            len(result.stdout),
            result.stderr.decode().strip(),
            sorted(p.name for p in output.rglob("*") if p.is_file()),
        )
        assert (result.returncode == 0) == (name == "valid")
    assert a.with_name("p2.wq.csv").stat().st_size > 0


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
