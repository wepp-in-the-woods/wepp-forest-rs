"""Restage trusted local R9 test inputs. No project supplies executable paths."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

FOREST = "0d130a8bc53503aad44c074288eef61a197f6418"
KEYS = {"61857", "61825", "61858", "61829"}
HERE = Path(__file__).resolve().parent


def sha(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("forest", "cligen", "single", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    binaries = args.out / "bin"
    survey = args.out / "survey"
    for folder in (binaries, survey, args.out / "results"):
        folder.mkdir()
    r6 = HERE.parent / "r6"
    pin = r6 / "pins/generator-sidecar.json"
    if sha(args.cligen) != json.loads(pin.read_bytes())["sha256"]:
        raise ValueError("CLIGEN differs from the reviewed R6 fixture")
    shutil.copy(args.cligen, binaries / "cligen")
    shutil.copy(pin, binaries / "cligen.json")
    if (
        sha(args.forest)
        != "571a792966e8c44084a06863d1202400db46e3d6898acdacb75d6c37e146f90d"
    ):
        raise ValueError("Forest differs from the local R8 build")
    for role, name in [("watershed", "forest"), ("hillslope", "forest_hill")]:
        path = binaries / name
        shutil.copy(args.forest, path)
        features = json.loads(subprocess.check_output([path, "capabilities", "--json"]))
        doc = dict(
            schema="wepp-binary-release-metadata-v1",
            binary_name=name,
            binary_role=role,
            source_commit=FOREST,
            release_tag="r8-local",
            sha256=sha(path),
            source_repo="wepp-in-the-woods/wepp-forest-rs",
            validation={"status": "candidate"},
            features=features,
        )
        path.with_suffix(".json").write_text(json.dumps(doc, sort_keys=True))
    shutil.copy(r6 / "metadata.json", survey / "metadata.json")
    for file in (args.single / "survey-v2").glob("*.json"):
        record = json.loads(file.read_bytes())
        body = record["body"]
        expected = json.dumps(
            [file.stem, body], sort_keys=True, separators=(",", ":")
        ).encode()
        if hashlib.sha256(expected).hexdigest() != record["sha256"]:
            raise ValueError(f"Stale R7 cache {file.name}")
        key = body["tables"]["mapunit"][0]["mukey"]
        if key in KEYS:
            (survey / key).write_text(json.dumps(body))
    if {f.name for f in survey.iterdir()} != KEYS | {"metadata.json"}:
        raise ValueError("Missing R7 single-key response")
    for folder in (binaries, survey):
        for file in sorted(folder.iterdir()):
            print(sha(file), file.relative_to(args.out))


if __name__ == "__main__":
    main()
