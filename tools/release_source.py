"""Stage a locked, buildable Corresponding Source archive outside the checkout."""
import argparse
from hashlib import file_digest
import gzip
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import tomllib

from release_candidate import ROOT, save

# These registry distributions omit a standalone license file. Both declare
# Apache-2.0 as an option. Recheck the distribution when either crate changes.
APACHE = {("flatbuffers", "25.12.19"), ("r-efi", "7.2.0")}
REQUIRED = ("Cargo.toml", "Cargo.lock", "LICENSE", "NOTICE", "CITATION.cff",
            "third_party/openwepp/Apache-2.0.txt", "examples/p23-day94/state.rs",
            "examples/p23-day94/p23.cli", "examples/run-files/pw0.run.toml",
            "examples/delicate-game/p1.run.toml", "release/README.md")


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(folder, *args):
    return subprocess.check_output(args, cwd=folder, text=True).strip()


def check_revision(tag, commit):
    if not re.fullmatch(r"wepp_forest_rs_\d{6}(?:-\d+\.\d+\.\d+)?", tag):
        raise ValueError("expected full WEPP-Forest Git tag")
    if not re.fullmatch("[0-9a-f]{40}", commit) or run(
            ROOT, "git", "rev-parse", f"refs/tags/{tag}^{{commit}}") != commit:
        raise ValueError("tag does not resolve to tested commit")


def export(commit, folder):
    if any(line.startswith("160000 ") for line in run(ROOT, "git", "ls-tree", "-r", commit).splitlines()):
        raise ValueError("unresolved submodule in source tree")
    with tempfile.TemporaryFile() as tmp:
        subprocess.run(["git", "archive", "--format=tar", commit], cwd=ROOT,
                       stdout=tmp, check=True)
        tmp.seek(0)
        with tarfile.open(fileobj=tmp) as archive:
            if any(not (m.isfile() or m.isdir()) for m in archive):
                raise ValueError("source export requires regular files")
            archive.extractall(folder, filter="data")
    for path in REQUIRED:
        if not (folder / path).is_file():
            raise ValueError(f"missing source input {path}")


def inventory(folder):
    lock = tomllib.loads((folder / "Cargo.lock").read_text(encoding="utf-8"))
    expected = {(p["name"], p["version"]): p["checksum"]
                for p in lock["package"] if "source" in p}
    packages = []
    for directory in sorted((folder / "vendor").iterdir()):
        data = tomllib.loads((directory / "Cargo.toml").read_text(encoding="utf-8"))["package"]
        key = (data["name"], data["version"])
        checksum = json.loads((directory / ".cargo-checksum.json").read_bytes())["package"]
        if not checksum or expected.pop(key, None) != checksum:
            raise ValueError(f"unexpected or mismatched crate {key}")
        texts = [p.relative_to(folder).as_posix() for p in sorted(directory.iterdir())
                 if p.is_file() and p.name.lower().startswith(("license", "copying", "notice"))]
        license_id = data.get("license", "")
        if not texts and key in APACHE and "Apache-2.0" in license_id.split():
            texts = ["third_party/openwepp/Apache-2.0.txt"]
        if not texts or not license_id:
            raise ValueError(f"review license for {key}")
        packages.append(dict(name=key[0], version=key[1], license=license_id,
                             license_files=texts, checksum=checksum))
    if expected:
        raise ValueError(f"missing vendored crates: {list(expected)}")
    return packages


def vendor(folder):
    config = folder / ".cargo/config.toml"
    if (folder / "vendor").exists() or config.exists() or (folder / ".cargo/config").exists():
        raise ValueError("review existing Cargo source configuration before vendoring")
    settings = run(folder, "cargo", "vendor", "--locked", "--versioned-dirs", "vendor")
    if tomllib.loads(settings)["source"]["vendored-sources"]["directory"] != "vendor":
        raise ValueError("expected a relative vendor directory")
    config.parent.mkdir(exist_ok=True)
    config.write_text(settings + "\n", encoding="utf-8")
    return inventory(folder)


def normalize(member):
    """Avoid leaking host account names or restoring host-specific ownership."""
    if not (member.isfile() or member.isdir()):
        raise ValueError(f"unexpected link or special file: {member.name}")
    member.uid = member.gid = member.mtime = 0
    member.uname = member.gname = ""
    member.mode = 0o755 if member.isdir() or member.mode & 0o111 else 0o644
    return member


def package(tag, commit, dest):
    check_revision(tag, commit)
    if dest.exists() or dest.is_relative_to(ROOT):
        raise ValueError("choose an unused output outside the repository")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / tag
        export(commit, folder)
        version = tomllib.loads((folder / "Cargo.toml").read_text(encoding="utf-8"))["package"]["version"]
        packages = vendor(folder)
        info = dict(source_tag=tag, source_commit=commit, package_version=version,
                    rustc=run(folder, "rustc", "-V"), cargo=run(folder, "cargo", "-V"))
        extra = folder / "offline-build"
        extra.mkdir()
        save(extra / "dependencies.json", packages)
        save(extra / "source.json", info)
        (extra / "README.txt").write_text(f"""WEPP-Forest {version} from {commit}
Prepared with {info['rustc']} and {info['cargo']}.
Use the matching Rust toolchain and native linker (Linux GNU with glibc,
Windows MSVC with Windows SDK, or Apple Silicon with Xcode command line tools).
Use a clean directory and the native target in release/README.md.
From the extracted root, replace TARGET with that target triple and run

    cargo build --release --frozen --target TARGET
    cargo test --workspace --frozen --no-fail-fast --target TARGET

Copy target/TARGET/release/wepp-forest-rs (.exe on Windows) to a directory
on PATH. From this root run the three-year example and connected storm

    wepp-forest-rs run examples/delicate-game/p1.run.toml
    wepp-forest-rs hillslopes examples/run-files/output examples/run-files/p1.run.toml
    wepp-forest-rs watershed examples/run-files/pw0.run.toml examples/run-files/output

See LICENSE, NOTICE, docs/attribution.md and offline-build/dependencies.json.
For flatbuffers 25.12.19 and r-efi 7.2.0 see third_party/openwepp/Apache-2.0.txt.
""", encoding="utf-8")
        stage = Path(tmp) / "out"
        stage.mkdir()
        archive = stage / f"{tag}_source.tar.gz"
        with gzip.GzipFile(archive, "wb", compresslevel=2, mtime=0) as zipped:
            with tarfile.open(fileobj=zipped, mode="w") as out:
                out.add(folder, arcname=tag, filter=normalize)
        checksum = sha256(archive)
        (stage / "SHA256SUMS").write_text(f"{checksum}  {archive.name}\n", encoding="ascii")
        save(stage / "source.json", dict(info, source_sha256=checksum, crates=len(packages)))
        stage.rename(dest)
        print(f"{checksum}  {archive.name} ({len(packages)} locked crates)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package(args.tag, args.commit, args.output.resolve())
