"""Inspect public downloads without credentials and generate the version index."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import tempfile
import urllib.request

from release_candidate import ROOT, TARGETS, save
from release_distribution import GITHUB, REPO, download, require_eligible, verify_public
from release_source import check_revision, sha256


def require_release(record):
    if record["rehearsal"] is not False:
        raise ValueError("rehearsals cannot enter the DOI index")
    require_eligible(record["package_version"])
    if (not re.fullmatch(r"10\.5281/zenodo\.\d+", record["source_doi"])
            or record["source_doi"] == record["concept_doi"] or set(record["targets"]) != set(TARGETS)):
        raise ValueError("incomplete public release record")


def outstanding(record, staged, assets):
    """Allow identical uploads on retry. Never replace a conflicting public file."""
    expected = {item["archive"]: item["sha256"] for item in record["targets"].values()}
    expected[record["source_tag"] + "_source.tar.gz"] = record["source_sha256"]
    expected[record["notes"]] = record["notes_sha256"]
    expected["SHA256SUMS"] = record["checksums_sha256"]
    missing = []
    for name, checksum in expected.items():
        if Path(name).name != name or sha256(staged / name) != checksum:
            raise ValueError(f"staged asset mismatch: {name}")
        if name not in assets:
            missing.append(name)
        elif assets[name]["digest"] != "sha256:" + checksum:
            raise ValueError(f"public asset mismatch: {name}")
    return missing


def inspect(staged, preview):
    record = json.loads((staged / "record.json").read_bytes())
    require_release(record)
    tag = record["source_tag"]
    check_revision(tag, record["source_commit"])
    with urllib.request.urlopen(f"https://api.github.com/repos/{REPO}/releases/tags/{tag}",
                                timeout=30) as response:
        release = json.load(response)
    body = release["body"] or ""
    if (release["tag_name"] != tag or release["draft"] or record["source_url"] not in body
            or "https://doi.org/" + record["source_doi"] not in body):
        raise ValueError("check release identity, source and DOI links")
    assets = {item["name"]: item for item in release["assets"]}
    missing = outstanding(record, staged, assets)
    if tag + "_source.tar.gz" in missing:
        raise ValueError("restore public source before uploading binaries")
    if missing and not preview:
        raise ValueError(f"incomplete public release, missing assets: {missing}")
    with urllib.request.urlopen(f"https://api.github.com/repos/{REPO}/commits/refs/tags/{tag}",
                                timeout=30) as response:
        if json.load(response)["sha"] != record["source_commit"]:
            raise ValueError("public tag differs from tested commit")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        verified = record.copy()
        snapshot = verify_public(int(record["zenodo_record"].split("/")[-1]), verified, tmp)
        if verified != record or sha256(snapshot) != record["snapshot_sha256"]:
            raise ValueError("public snapshot differs from verified staging record")
        if preview:
            print("Missing assets:", *missing)
            return
        for name in (record["notes"], "SHA256SUMS", *(a["archive"] for a in record["targets"].values())):
            dest = tmp / name
            download(f"{GITHUB}/releases/download/{tag}/{name}", dest)
            if sha256(dest) != sha256(staged / name):
                raise ValueError(f"anonymous download mismatch: {name}")
    folder = ROOT / "release/records"
    folder.mkdir(exist_ok=True)
    path = folder / f"{tag}.json"
    if path.exists():
        previous = json.loads(path.read_bytes())
        previous.pop("verified_utc")
        if previous != record:
            raise ValueError("refusing to replace a different published record")
    else:
        save(path, dict(record, verified_utc=datetime.now(timezone.utc).isoformat()))
    index(ROOT / "release", write=True)


def index(folder, *, write=False):
    path = folder / "DOIS.md"
    current = path.read_text(encoding="utf-8")
    before, after = current.split("<!-- verified versions -->")
    _, after = after.split("<!-- end versions -->")
    rows = []
    seen = set()
    for p in sorted((folder / "records").glob("*.json"), reverse=True):
        record = json.loads(p.read_bytes())
        require_release(record)
        tag, doi = record["source_tag"], record["source_doi"]
        if p.stem != tag or doi in seen or not record.get("verified_utc"):
            raise ValueError(f"duplicate or unverified entry: {p}")
        seen.add(doi)
        version = record["package_version"]
        rows.append(f"| [{version}]({record['release_url']}) | [{doi}](https://doi.org/{doi}) "
                    f"| [Source]({record['source_url']}) | [Checksums and evidence](records/{p.name}) |")
    table = ("| Release | Version DOI | Corresponding Source | Record |\n| --- | --- | --- | --- |\n"
             + "\n".join(rows)) if rows else "No version DOI has been verified yet."
    updated = before + "<!-- verified versions -->\n" + table + "\n<!-- end versions -->" + after
    if write:
        path.write_text(updated, encoding="utf-8")
    elif current != updated:
        raise ValueError("stale release/DOIS.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", type=Path)
    mode.add_argument("--record", type=Path)
    mode.add_argument("--check-index", action="store_true")
    args = parser.parse_args()
    if args.check_index:
        index(ROOT / "release")
    else:
        inspect(args.preview or args.record, bool(args.preview))
