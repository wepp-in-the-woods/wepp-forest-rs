"""Stage qualified pairs locally. This command never publishes a release or mints a DOI."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from compare_candidates import compare
from release_candidate import ROOT, TARGETS, save
from release_fetch import REPO, check_receipt
from release_sidecars import finalize_pair
from release_source import check_revision, sha256

GITHUB = f"https://github.com/{REPO}"
LICENSE = "AGPL-3.0-only"
NOTICES = ("LICENSE", "NOTICE", "CITATION.cff", "DEPENDENCIES.txt", "docs/attribution.md",
           "third_party/openwepp/LICENSE", "third_party/openwepp/NOTICE",
           "third_party/openwepp/Apache-2.0.txt")


def verify_snapshot(path, commit):
    """Compare GitHub/Zenodo ZIP bytes with every blob, ignoring one archive prefix."""
    entries = subprocess.check_output(["git", "ls-tree", "-rz", commit], cwd=ROOT)
    expected = {}
    for row in entries.rstrip(b"\0").split(b"\0"):
        meta, name = row.split(b"\t", 1)
        expected[name.decode()] = meta.split()[2].decode()
    with zipfile.ZipFile(path) as z:
        prefix = None
        for member in z.infolist():
            if member.is_dir():
                continue
            top, _, name = member.filename.partition("/")
            if prefix is None:
                prefix = top
            if top != prefix or name not in expected:
                raise ValueError(f"unexpected snapshot file {member.filename}")
            blob = hashlib.sha1(f"blob {member.file_size}\0".encode(), usedforsecurity=False)
            with z.open(member) as stream:
                while block := stream.read(1024 * 1024):
                    blob.update(block)
            if blob.hexdigest() != expected.pop(name):
                raise ValueError(f"snapshot differs from tested commit: {name}")
    if expected:
        raise ValueError(f"incomplete snapshot: {next(iter(expected))}")


def require_eligible(version):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version) or tuple(map(int, version.split("."))) < (1, 3, 2):
        raise ValueError("DOI publication starts at 1.3.2")


def verified_license(record):
    """Resolve Zenodo's legacy apgl-v3 label against the same record's SPDX rights."""
    value = record["metadata"]["license"]["id"]
    if value != "apgl-v3":
        return value
    request = urllib.request.Request(
        f"https://zenodo.org/api/records/{int(record['id'])}",
        headers={"Accept": "application/vnd.inveniordm.v1+json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        item = json.load(response)
    rights = item["metadata"].get("rights", [])
    if (str(item["id"]) != str(record["id"])
            or item["pids"]["doi"]["identifier"] != record["doi"]
            or len(rights) != 1 or rights[0]["props"]["scheme"] != "spdx"):
        raise ValueError("inconsistent Zenodo SPDX record")
    return rights[0]["id"]


def version_doi(record, tag, version):
    """Accept the exact version of this project's software, never the concept DOI."""
    require_eligible(version)
    meta = record["metadata"]
    doi = record["doi"]
    links = {v["identifier"] for v in meta["related_identifiers"]}
    if (doi != f"10.5281/zenodo.{record['id']}" or doi == record["conceptdoi"]
            or meta["version"] not in (tag, version)
            or meta["resource_type"]["type"] != "software"
            or verified_license(record).lower() != LICENSE.lower()
            or [p["name"] for p in meta["creators"]] != ["Lew, Roger"]
            or not links.intersection({f"{GITHUB}/tree/{tag}", f"{GITHUB}/releases/tag/{tag}"})
            or len(record["files"]) != 1 or not record["files"][0]["key"].endswith(".zip")):
        raise ValueError("Zenodo record does not identify the approved release")
    return doi


def download(url, path):
    with urllib.request.urlopen(url, timeout=120) as response, path.open("xb") as out:
        shutil.copyfileobj(response, out)


def verify_public(record_id, source, tmp):
    tag = source["source_tag"]
    require_eligible(source["package_version"])
    url = f"https://zenodo.org/api/records/{record_id}"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            record = json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise ValueError(f"Zenodo record {record_id} unavailable for {tag}. "
                             "Check the ID and retry the same release after archiving.") from error
        raise
    if record["id"] != record_id:
        raise ValueError("unexpected Zenodo record ID")
    doi = version_doi(record, tag, source["package_version"])
    with urllib.request.urlopen("https://doi.org/" + doi, timeout=30) as response:
        if response.url.rstrip("/") != f"https://zenodo.org/records/{record_id}":
            raise ValueError("version DOI resolved to a different record")
    file = record["files"][0]
    snapshot = tmp / "zenodo.zip"
    download(url + "/files/" + urllib.parse.quote(file["key"], safe="") + "/content", snapshot)
    with snapshot.open("rb") as f:
        if "md5:" + hashlib.file_digest(f, "md5").hexdigest() != file["checksum"]:
            raise ValueError("Zenodo download checksum mismatch")
    archive = tmp / "public.tar.gz"
    download(source["source_url"], archive)
    if sha256(archive) != source["source_sha256"]:
        raise ValueError("public source differs from verified archive")
    source.update(source_doi=doi, concept_doi=record["conceptdoi"], zenodo_record=url)
    return snapshot


def unpack(archive, parent, stem):
    """Only permit regular files and directories under the expected top level."""
    def check(name):
        parts = name.rstrip("/").split("/")
        if (parts[0] != stem or any(p in ("", ".", "..") for p in parts)
                or "\\" in name or ":" in name):
            raise ValueError(f"unsafe archive path {name}")

    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():
                check(entry.filename)
                if entry.external_attr >> 28 == 10:
                    raise ValueError("unexpected ZIP link")
            z.extractall(parent)
    else:
        with tarfile.open(archive) as tar:
            for entry in tar:
                check(entry.name)
                if not (entry.isfile() or entry.isdir()):
                    raise ValueError("unexpected tar link or device")
            tar.extractall(parent, filter="data")
    return parent / stem


def annotate(folder, stem, notes, source, rehearsal):
    for name in NOTICES:
        if not (folder / name).stat().st_size:
            raise ValueError(f"empty notice {name}")
    label = "REHEARSAL ONLY — no DOI issued" if rehearsal else "https://doi.org/" + source["source_doi"]
    link = source["source_url"]
    version = source["package_version"]
    text = f"""WEPP-Forest {version} ({source['source_tag']})
Corresponding Source including locked dependencies
{link}
SHA-256  {source['source_sha256']}
Source revision  {source['source_commit']}
Build instructions  offline-build/README.txt in the source archive
Repository  {GITHUB}

Lew, R. ({source['date'][:4]}). WEPP-Forest ({version}). Zenodo.
{label}
GNU AGPL version 3 only. Distributed without warranty.
See LICENSE, NOTICE, DEPENDENCIES.txt and third_party/openwepp/.
"""
    if rehearsal:
        text = "LOCAL REHEARSAL ONLY. The source URL below is proposed.\n" + text.replace(". Zenodo.", ".")
    (folder / (stem + "_SOURCE.txt")).write_text(text, encoding="utf-8")
    summary = notes.read_text(encoding="utf-8")
    record = summary
    if "## Abstract" in summary:
        report = f"../docs/release-notes/{stem}/README.md"
        if report not in summary:
            raise ValueError("expected report README link in abstract")
        record = (notes.parent / report).read_text(encoding="utf-8")
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        summary = summary.replace(report, f"{GITHUB}/blob/{revision}/{report[3:]}")
    if source["source_commit"] not in record or version not in record:
        raise ValueError("review the version and commit in the operator notes")
    if not rehearsal and (link not in record or label not in record):
        raise ValueError("operator notes must link verified source and DOI")
    (folder / (stem + "_release_notes.md")).write_text(summary, encoding="utf-8")
    if not rehearsal:
        citation = folder / "CITATION.cff"
        original = citation.read_text(encoding="utf-8")
        original = re.sub(r"(?m)^(version|date-released|doi):.*\n?", "", original)
        citation.write_text(original.rstrip() + f"\nversion: '{version}'\ndate-released: {source['date']}\n"
                            f"doi: {source['source_doi']}\n", encoding="utf-8")
        subprocess.run(["cffconvert", "--validate"], cwd=folder, check=True)


def stage_pair(reference, dest, notes, source, rehearsal):
    q = json.loads((reference / "qualification.json").read_bytes())
    if any(q[k] != source[k] for k in ("source_commit", "rustc", "package_version")):
        raise ValueError("mixed candidate and source")
    stem = "wepp_forest_rs_" + q["release_tag"]
    if source["source_tag"] not in (stem, stem + "-" + q["package_version"]):
        raise ValueError("candidate tag mismatch")
    target = q["target"]
    suffix = ".zip" if "windows" in target else ".tar.gz"
    if q["archive"] != f"{stem}-{target}-candidate{suffix}":
        raise ValueError("unexpected candidate archive name")
    with tempfile.TemporaryDirectory() as tmp:
        folder = unpack(reference / q["archive"], Path(tmp), stem)
        fields = {k: source[k] for k in ("source_tag", "source_url", "source_sha256", "license")}
        if not rehearsal:
            fields["source_doi"] = source["source_doi"]
        finalize_pair(folder, q, fields, rehearsal=rehearsal)
        annotate(folder, stem, notes, source, rehearsal)
        name = f"{stem}-{target}" + ("-REHEARSAL" if rehearsal else "")
        archive = Path(shutil.make_archive(str(dest / name), "zip" if suffix == ".zip" else "gztar",
                                            folder.parent, stem))
        extracted = unpack(archive, Path(tmp) / "verify", stem)
        for p in folder.rglob("*"):
            if p.is_file() and sha256(p) != sha256(extracted / p.relative_to(folder)):
                raise ValueError(f"archive mismatch for {p.name}")
        if suffix != ".zip" and not (extracted / stem).stat().st_mode & 0o111:
            raise ValueError("lost executable mode")
    return dict(archive=archive.name, sha256=sha256(archive), binary_sha256=q["binary_sha256"])


def stage(args):
    if args.output.exists() or args.output.is_relative_to(ROOT):
        raise ValueError("choose a new output outside the checkout")
    source = json.loads((args.source / "source.json").read_bytes())
    tag = source["source_tag"]
    check_revision(tag, source["source_commit"])
    name = tag + "_source.tar.gz"
    if sha256(args.source / name) != source["source_sha256"]:
        raise ValueError("source checksum mismatch")
    source.update(license=LICENSE, source_url=f"{GITHUB}/releases/download/{tag}/{name}",
                  release_url=f"{GITHUB}/releases/tag/{tag}", date=args.date.isoformat(),
                  native_run=args.run, rehearsal=bool(args.rehearsal_zip))
    check_receipt(args.candidates, source)
    compare(args.candidates)
    if args.notes.name != tag.split("-")[0] + "_release_notes.md":
        raise ValueError("expected shared notes for this release")
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        tmp = Path(tmp)
        snapshot = args.rehearsal_zip or verify_public(args.zenodo_id, source, tmp)
        verify_snapshot(snapshot, source["source_commit"])
        source["snapshot_sha256"] = sha256(snapshot)
        dest = tmp / "out"
        dest.mkdir()
        source["targets"] = {target: stage_pair(args.candidates / ("candidate-" + target), dest,
                                               args.notes, source, source["rehearsal"])
                             for target in TARGETS}
        shutil.copyfile(args.source / name, dest / name)
        # Use the same portable report link as the copy inside each bundle.
        with tarfile.open(dest / source["targets"][TARGETS[0]]["archive"]) as bundle:
            member = tag.split("-")[0] + "/" + args.notes.name
            with bundle.extractfile(member) as summary:
                (dest / args.notes.name).write_bytes(summary.read())
        source["notes"] = args.notes.name
        lines = [f"{sha256(p)}  {p.name}" for p in sorted(dest.iterdir())]
        (dest / "SHA256SUMS").write_text("\n".join(lines)+"\n", encoding="ascii")
        source["notes_sha256"] = sha256(dest / args.notes.name)
        source["checksums_sha256"] = sha256(dest / "SHA256SUMS")
        source["inventory"] = "offline-build/dependencies.json"
        save(dest / "record.json", source)
        dest.rename(args.output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--notes", type=Path, required=True)
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--zenodo-id", type=int)
    mode.add_argument("--rehearsal-zip", type=Path)
    args = parser.parse_args()
    args.output = args.output.resolve()
    stage(args)
