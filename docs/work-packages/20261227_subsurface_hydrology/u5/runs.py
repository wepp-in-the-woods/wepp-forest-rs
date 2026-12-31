"""Single-worker comparisons. Never write to the pinned decks or controls."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
U4 = HERE.parent / "u4"
sys.path.insert(0, str(U4))
# isort: split
from prepare import GROUP, PROFILES, deck, digest

# isort: split
from pin import ARCH

LIVE = Path("/workdir/scratch/forest-u4.Lykrl5B1")
PILOT = ("blackwood", 581)
REPEAT = ("blackwood", 101)


def inputs(root, b, h):
    if (b, h) != PILOT:
        return deck(b, h, "D")
    dest = root / "pilot"
    if not dest.exists():
        shutil.copytree(ARCH / "decks" / b / str(h) / "D", dest)
        file = dest / "p581.run.toml"
        assert file.read_text().count("years = 46") == 1
        file.write_text(file.read_text().replace("years = 46", "years = 1"))
    return dest


def location(root, kind, b, h):
    return root / kind / b / str(h)


def launch(root, kind, b, h):
    dest = location(root, kind, b, h)
    dest.mkdir(parents=True)
    src = deck(b, h, "S") if kind == "standard" else inputs(root, b, h)
    (dest / "runs").symlink_to(src)
    binary = (
        root / "reference"
        if kind in ("stock", "standard")
        else root / "model/target/release/wepp-forest-rs"
    )
    if kind in ("integrated", "prior", "again"):
        binary = (
            GROUP if kind == "prior" else LIVE / "clean"
        ) / "model/target/release/wepp-forest-rs"
        for name, value in {
            "inflow": "same",
            "trial": "room",
            "sync": "0.5 8 integrated",
            "discharge": "",
            "fallback": "",
            "layers": "",
        }.items():
            (dest / name).write_text(value + "\n")
        (dest / "study-arm").write_text("partial\n")
    if kind == "fixed":
        (dest / "fixed-window").touch()
    (dest / "binary").write_text(digest(binary) + "\n")
    limit = (
        ["prlimit", "--as=" + str(16 * 1024**3), "--cpu=900", "--core=0", "--"]
        if (b, h) == PILOT
        else []
    )
    with (dest / "err").open("xb") as f:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                *limit,
                binary,
                "hillslopes",
                dest / "hills" / str(h),
                dest / "runs" / f"p{h}.run.toml",
                "--threads",
                "1",
            ],
            cwd=dest,
            stdout=subprocess.DEVNULL,
            stderr=f,
            check=False,
        ).returncode
    (dest / "exit").write_text(str(rc) + "\n")
    print(kind, b, h, rc, flush=True)
    return rc


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    inputs(root, *PILOT)
    jobs = []
    for kind in sys.argv[2:]:
        if kind in ("integrated", "prior"):
            jobs.append((kind, *PILOT))
        elif kind == "again":
            jobs.extend((kind, *p) for p in (REPEAT, ("cedar", 381)))
        else:
            profiles = (
                [REPEAT]
                if kind == "repeat"
                else PROFILES + [PILOT]
                if kind in ("stock", "original")
                else PROFILES
            )
            jobs.extend((kind, *p) for p in profiles)
    with ThreadPoolExecutor(18) as pool:
        codes = list(pool.map(lambda j: launch(root, *j), jobs))
        if any(codes):
            raise RuntimeError(codes)
