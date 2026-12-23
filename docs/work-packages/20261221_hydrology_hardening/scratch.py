"""Build a standalone diagnostic from one Git object and a checked patch set."""

import argparse
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
A05 = HERE.parent / "20261221_hydrology_architecture"


def build(work, name, revision, observe=False):
    work = work.resolve()
    dest = work / (name + "-src")
    dest.mkdir()
    paths = "Cargo.toml Cargo.lock src third_party docs examples tests".split()
    with subprocess.Popen(
        ["git", "archive", revision, *paths], stdout=subprocess.PIPE
    ) as git:
        subprocess.run(["tar", "-xC", dest], stdin=git.stdout, check=True)
        if git.wait():
            raise RuntimeError("archive failed")
    for patch in ["mesh", "observe"] if observe else ["mesh"]:
        subprocess.run(
            ["git", "apply", HERE / (patch + ".patch")], cwd=dest, check=True
        )
    if observe:
        (dest / "src/continuous/probe.rs").write_text(
            (A05 / "probe.rs").read_text() + (HERE / "activity.rs").read_text()
        )
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", dest / "target"],
        cwd=dest,
        check=True,
    )
    shutil.copy(dest / "target/release/wepp-forest-rs", work / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("name")
    parser.add_argument("revision")
    parser.add_argument("--observe", action="store_true")
    build(**vars(parser.parse_args()))
