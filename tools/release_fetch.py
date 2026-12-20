"""Fetch one successful native build, preserving a digest receipt for offline staging."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

from release_candidate import TARGETS, save
from release_source import sha256

REPO = "wepp-in-the-woods/wepp-forest-rs"


def api(path):
    return ["gh", "api", f"repos/{REPO}/actions/{path}"]


def fetch(run_id, dest):
    if dest.exists():
        raise FileExistsError(dest)
    run = json.loads(subprocess.check_output(api(f"runs/{run_id}")))
    if (run["conclusion"] != "success" or run["path"] != ".github/workflows/build.yml"
            or run["head_repository"]["full_name"] != REPO):
        raise ValueError("expected a successful native run from the source repository")
    items = json.loads(subprocess.check_output(api(f"runs/{run_id}/artifacts")))["artifacts"]
    artifacts = {item["name"]: item for item in items}
    if len(artifacts) != len(items) or set(artifacts) != {"candidate-" + t for t in TARGETS}:
        raise ValueError("expected exactly one candidate per native target")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp) / "candidates"
        receipt = dict(native_run=run_id, source_commit=run["head_sha"], files={})
        for name, item in artifacts.items():
            archive = Path(tmp) / (name + ".zip")
            with archive.open("xb") as f:
                subprocess.run(api(f"artifacts/{item['id']}/zip"), stdout=f, check=True)
            if "sha256:" + sha256(archive) != item["digest"]:
                raise ValueError(f"GitHub artifact checksum mismatch: {name}")
            with zipfile.ZipFile(archive) as z:
                if any(Path(p).name != p or "\\" in p or ":" in p for p in z.namelist()):
                    raise ValueError("expected flat candidate artifact")
                z.extractall(out / name)
            receipt["files"][name] = {p.name: sha256(p) for p in (out / name).iterdir()}
        save(out / "receipt.json", receipt)
        out.rename(dest)


def check_receipt(folder, source):
    receipt = json.loads((folder / "receipt.json").read_bytes())
    if any(receipt[k] != source[k] for k in ("native_run", "source_commit")):
        raise ValueError("candidate receipt belongs to a different run")
    for target in TARGETS:
        name = "candidate-" + target
        if {p.name: sha256(p) for p in (folder / name).iterdir()} != receipt["files"][name]:
            raise ValueError(f"candidate changed since retrieval: {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fetch(args.run_id, args.output.resolve())
