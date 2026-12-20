"""Exercise staged role bytes against native evidence, without publishing artifacts."""
import argparse
from datetime import date
import json
from pathlib import Path
import subprocess
import tempfile

from release_candidate import ROOT, TARGETS, replay
from release_distribution import GITHUB, LICENSE, stage_pair, unpack
from release_source import run, sha256


def check(bundle, staged, reference, inputs, work):
    q = json.loads((reference / "qualification.json").read_bytes())
    target = q["target"]
    if target not in TARGETS or f"host: {target}" not in run(work, "rustc", "-vV").splitlines():
        raise ValueError("expected native host")
    if sha256(bundle) != staged["sha256"]:
        raise ValueError("final archive digest mismatch")
    stem = "wepp_forest_rs_" + q["release_tag"]
    folder = unpack(bundle, work / "extract", stem)
    ext = ".exe" if "windows" in target else ""
    for suffix in ("", "_hill"):
        path = folder / (stem + suffix + ext)
        data = json.loads(path.with_name(path.name + ".json").read_bytes())
        if sha256(path) != q["binary_sha256"] or data["sha256"] != q["binary_sha256"]:
            raise ValueError("executable differs from native qualification")
        if json.loads(subprocess.check_output([path, "capabilities", "--json"])) != data["features"]:
            raise ValueError("executable capabilities disagree with sidecar")
    replay(inputs, folder, target, reference, work)


def rehearse(source_dir, reference, inputs, work):
    info = json.loads((source_dir / "source.json").read_bytes())
    tag = info["source_tag"]
    q = json.loads((reference / "qualification.json").read_bytes())
    name = q["archive"]
    if Path(name).name != name or (reference / "SHA256SUMS").read_text().split() != [
            sha256(reference / name), name]:
        raise ValueError("candidate checksum mismatch")
    info.update(license=LICENSE, date=date.today().isoformat(),
                source_url=f"{GITHUB}/releases/download/{tag}/{tag}_source.tar.gz")
    notes = ROOT / "release" / f"wepp_forest_rs_{q['release_tag']}_release_notes.md"
    item = stage_pair(reference, work, notes, info, rehearsal=True)
    check(work / item["archive"], item, reference, inputs, work)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("inputs", type=Path, help="Extracted source or matching checkout")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rehearse-source", type=Path)
    mode.add_argument("--staged", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        if args.rehearse_source:
            rehearse(args.rehearse_source, args.candidate, args.inputs, work)
        else:
            record = json.loads((args.staged / "record.json").read_bytes())
            target = json.loads((args.candidate / "qualification.json").read_bytes())["target"]
            item = record["targets"][target]
            check(args.staged / item["archive"], item, args.candidate, args.inputs, work)
