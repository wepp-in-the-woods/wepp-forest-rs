"""Rebuild the staged source with empty Cargo caches and replay qualification."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from release_candidate import TARGETS, replay
from release_bundle_check import rehearse
from release_source import run, sha256


def verify(source_dir, reference, work, *, check_pair=False):
    info = json.loads((source_dir / "source.json").read_bytes())
    candidate = json.loads((reference / "qualification.json").read_bytes())
    target = candidate["target"]
    if target not in TARGETS or f"host: {target}" not in run(work, "rustc", "-vV").splitlines():
        raise ValueError("expected native target")
    if any(candidate[k] != info[k] for k in ("source_commit", "package_version", "rustc")):
        raise ValueError("source and candidate disagree")
    if run(work, "rustc", "-V") != info["rustc"]:
        raise ValueError("wrong Rust compiler")
    tag = info["source_tag"]
    stem = "wepp_forest_rs_" + candidate["release_tag"]
    if tag not in (stem, stem + "-" + candidate["package_version"]):
        raise ValueError("wrong source tag")
    archive = source_dir / f"{tag}_source.tar.gz"
    if sha256(archive) != info["source_sha256"]:
        raise ValueError("wrong source archive digest")
    for parent in (work, *work.parents):
        if any((parent / ".cargo" / name).exists() for name in ("config", "config.toml")):
            raise ValueError(f"parent Cargo configuration under {parent}")
    with tarfile.open(archive) as tar:
        if any(not (m.isfile() or m.isdir()) or m.name.split("/")[0] != tag for m in tar):
            raise ValueError("unexpected source archive member")
        tar.extractall(work, filter="data")
    source = work / tag
    target_dir = work / "out"
    env = dict(os.environ, CARGO_HOME=str(work / "home"), CARGO_TARGET_DIR=str(target_dir))
    for command in (["build", "--release"], ["test", "--workspace", "--no-fail-fast"]):
        subprocess.run(["cargo", *command, "--frozen", "--target", target], cwd=source, env=env, check=True)
    folder = work / "roles"
    folder.mkdir()
    ext = ".exe" if "windows" in target else ""
    binary = target_dir / target / "release" / ("wepp-forest-rs" + ext)
    for role in ("", "_hill"):
        shutil.copy2(binary, folder / (stem + role + ext))
    replay(source, folder, target, reference, work)
    if check_pair:
        pair = work / "rehearsal"
        pair.mkdir()
        rehearse(source_dir, reference, source, pair)
    print(f"Verified {tag} source SHA-256 {info['source_sha256']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--check-pair", action="store_true", help="Also repackage and exercise both original roles")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        verify(args.source.resolve(), args.candidate.resolve(), Path(temp).resolve(), check_pair=args.check_pair)
