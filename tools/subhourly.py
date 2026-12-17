"""Run paired, non-production hillslope diagnostics in a scratch build of Git HEAD."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

import convert_run
import stage_hillslope

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "tools/subhourly"
CLOCK = ROOT / "docs/work-packages/20261217_five_minute/clock.rs"
BUILD = ROOT / "target/subhourly"
MODEL = ("Cargo.toml", "Cargo.lock", "src", "third_party", "examples", "docs/run-files", "tests/fixtures")
STEPS = tuple(n for n in range(1, 61) if 60 % n == 0)


def build(revision):
    """Cache only under target/. An archive, never a working source file, receives the patch."""
    # Reuse the compiled model across commits that change only reports or results.
    objects = subprocess.check_output(
        ["git", "rev-parse", *(f"{revision}:{name}" for name in MODEL)], cwd=ROOT
    )
    digest = hashlib.sha256(objects)
    files = [CLOCK, PROBE / "diagnostic.rs", PROBE / "driver.patch", PROBE / "main.rs"]
    for path in files:
        digest.update(path.read_bytes())
    source = BUILD / digest.hexdigest()
    BUILD.mkdir(parents=True, exist_ok=True)
    if not source.exists():
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            tree = Path(tmp) / "model"
            tree.mkdir()
            archive = Path(tmp) / "model.tar"
            subprocess.run(["git", "archive", "-o", archive, revision, *MODEL],
                           cwd=ROOT, check=True)
            subprocess.run(["tar", "-xf", archive, "-C", tree], check=True)
            subprocess.run(["patch", "--fuzz=0", "-p1", "-i", PROBE / "driver.patch"],
                           cwd=tree, check=True)
            with (tree / "src/continuous/erosion.rs").open("ab") as f:
                for path in files[:2]:
                    f.write(b"\n" + path.read_bytes())
            driver = tree / "src/bin/subhourly.rs"
            driver.parent.mkdir(exist_ok=True)
            driver.write_bytes((PROBE / "main.rs").read_bytes())
            try:
                tree.rename(source)
            except OSError:
                if not source.is_dir():
                    raise
    subprocess.run(["cargo", "build", "--release", "--locked", "--bin", "subhourly",
                    "--target-dir", source / "target"], cwd=source, check=True)
    return source / "target/release/subhourly"


def control(path, scratch):
    if path.suffix == ".toml":
        return path
    inventory = stage_hillslope.ROOT / "inventory.csv"
    with inventory.open(newline="") as stream:
        for row in csv.DictReader(stream):
            if stage_hillslope.ROOT / row["run"] == path:
                return convert_run.stage_control(stage_hillslope.stage(row, scratch / "input"))
    raise ValueError("expected a hillslope TOML or a .run file from diagnostics/hillslopes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path, help="hillslope TOML or archived .run, hourly, one OFE")
    parser.add_argument("--minutes", type=int, choices=STEPS, default=5, help="default 5, control 60")
    parser.add_argument("-o", "--output", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    path = args.deck.resolve(strict=True)
    dest = args.output.absolute()
    if dest.exists() or dest.is_symlink():
        parser.error(f"output already exists: {dest}")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        scratch = Path(tmp).resolve()
        deck = control(path, scratch)
        binary = build(revision)
        out = scratch / "diagnostic"
        out.mkdir()
        # Ignore production WQ output paths in the parent shell.
        env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
        env["DIAGNOSTIC_MINUTES"] = str(args.minutes)
        subprocess.run([binary, deck], cwd=out, env=env, check=True)
        (out / "run.txt").write_text(
            f"Non-production hillslope diagnostic\nsource={revision}\n"
            f"build={binary.parents[2].name}\ninput={path}\nminutes={args.minutes}\n"
        )
        out.rename(dest)
    print(dest)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
