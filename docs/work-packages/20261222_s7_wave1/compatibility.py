"""Compare standard histories and the S6 outlet report with fixed side pass."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_s5_coupled"))
from run import IDS, products, timing

if not __debug__:
    raise SystemExit("Enable assertions")
root, standard, prior = (Path(x).resolve() for x in sys.argv[1:])
for i in IDS:
    group = "challenge" if i in timing.CHALLENGE else "full"
    for series in [group, "common"] if i in (1617, 1660) else [group]:
        expected = products(standard / series / str(i) / "1/standard")
        dest = root / series / str(i)
        assert timing.run(root / "clean", dest, i, "standard", series != "common")[-1]
        assert expected and products(dest) == expected
        print("standard", i, series, len(expected), flush=True)

site = root / "fixed"
fixture = prior / "network"
site.mkdir()
for file in [*fixture.glob("w.*"), fixture / "chan.inp", fixture / "ws.toml"]:
    shutil.copy(file, site)
shutil.copytree(fixture / "runs", site / "runs")
(site / "passes").mkdir()
shutil.copy(fixture / "passes/H2.hbp", site / "passes")
shutil.copy(root / "clean/check/1143/out/H1.hbp", site / "passes")


def hashes(folder):
    return {
        p.relative_to(folder): timing.digest(p)
        for p in folder.rglob("*")
        if p.is_file()
    }


expected = hashes(fixture / "candidate")
assert len(expected) == 20
for n in (1, 8):
    out = site / str(n)
    with (site / f"{n}.log").open("w") as log:
        subprocess.run(
            [
                root / "clean/model",
                "watershed",
                site / "ws.toml",
                out,
                "--threads",
                str(n),
            ],
            stderr=log,
            check=True,
        )
    assert hashes(out) == expected
    print("fixed", n, len(expected))
