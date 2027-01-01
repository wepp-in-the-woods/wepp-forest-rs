"""Run paired, non-production hillslope diagnostics in a scratch build of Git HEAD."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import convert_run
import stage_hillslope

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "tools/subhourly"
CLOCK = PROBE / "clock.rs"
BUILD = ROOT / "target/subhourly"
MODEL = ("Cargo.toml", "Cargo.lock", "src", "third_party", "examples", "docs/run-files", "tests/fixtures")
STEPS = tuple(n for n in range(1, 61) if 60 % n == 0)


def model_environment():
    """Keep inherited production chemistry files out of both replay arms."""
    return {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}


def source_digest(tree):
    """Hash the actual patched inputs, including relative paths and extra files."""
    digest = hashlib.sha256()
    if tree.is_symlink():
        raise ValueError(f"unexpected source symlink: {tree}")
    for path in sorted(tree.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"unexpected source symlink: {path}")
        if path.is_file():
            digest.update(os.fsencode(path.relative_to(tree)) + b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def cache_source(tree):
    # Keep Cargo artifacts separate so changes under model/ can never be
    # mistaken for a verified build of the original archive.
    key = source_digest(tree)
    source = BUILD / key / "model"
    source.parent.mkdir(exist_ok=True)
    if not source.exists():
        try:
            tree.rename(source)
        except OSError:
            if not source.is_dir():
                raise
    if source_digest(source) != key:
        raise ValueError(f"diagnostic cache changed, move {source.parent} aside and retry")
    return source


def cargo_binary(source, target, name):
    """Use Cargo's actual executable, including when a target triple is configured."""
    messages = subprocess.check_output(
        ["cargo", "build", "--release", "--locked", "--bin", name,
         "--target-dir", target, "--message-format=json-render-diagnostics"],
        cwd=source, text=True,
    )
    for line in messages.splitlines():
        artifact = json.loads(line)
        if (artifact["reason"] == "compiler-artifact"
                and artifact["target"]["name"] == name and artifact.get("executable")):
            return Path(artifact["executable"])
    raise ValueError(f"Cargo did not report an executable for {name}")


def build(revision, configure=None):
    """Reconstruct the scratch inputs each time. Cargo can reuse identical builds."""
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        tree = Path(tmp) / "model"
        tree.mkdir()
        archive = Path(tmp) / "model.tar"
        subprocess.run(["git", "archive", "-o", archive, revision, *MODEL],
                       cwd=ROOT, check=True)
        subprocess.run(["tar", "-xf", archive, "-C", tree], check=True)
        subprocess.run(["patch", "--silent", "--batch", "--fuzz=0", "-p1",
                        "-i", PROBE / "driver.patch"], cwd=tree, check=True)
        (tree / "src/continuous/diagnostic_clock.rs").write_bytes(CLOCK.read_bytes())
        with (tree / "src/continuous/erosion.rs").open("ab") as f:
            f.write(b"\n" + (PROBE / "diagnostic.rs").read_bytes())
        with (tree / "src/continuous/erosion/timed.rs").open("ab") as f:
            f.write(b"\n" + (PROBE / "outlet.rs").read_bytes())
        driver = tree / "src/bin/subhourly.rs"
        driver.parent.mkdir(exist_ok=True)
        driver.write_bytes((PROBE / "main.rs").read_bytes())
        if configure is not None:
            configure(tree)
        source = cache_source(tree)
    binary = cargo_binary(source, source.parent / "target", "subhourly")
    return binary, source.parent.name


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
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=("One rainfed OFE, standard hydrology, hourly balance. Untimed CLIGEN refines runoff generation and erosion. "
                "Breakpoint CLIGEN observes routed outlet water and sediment. "
                "Toe return is spread uniformly over the hour. "
                "See docs/subhourly.md for CSV units and replay instructions."),
    )
    parser.add_argument("deck", type=Path, help="hillslope TOML or archived .run, hourly, one OFE")
    parser.add_argument("--minutes", type=int, choices=STEPS, default=5, help="default 5, control 60")
    parser.add_argument("-o", "--output", type=Path, required=True,
                        help="new directory for comparison.csv, intervals.csv, hourly.csv and run.txt")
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
        binary, build_key = build(revision)
        out = scratch / "diagnostic"
        out.mkdir()
        env = model_environment()
        env["DIAGNOSTIC_MINUTES"] = str(args.minutes)
        subprocess.run([binary, deck], cwd=out, env=env, check=True)
        (out / "run.txt").write_text(
            f"Non-production hillslope diagnostic\nsource={revision}\n"
            f"build={build_key}\ninput={path}\nminutes={args.minutes}\n"
        )
        out.rename(dest)
    print(dest)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
