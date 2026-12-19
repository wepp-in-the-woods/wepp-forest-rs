"""Exercise finalized 1.3.0 bundles against the original native qualification."""
from pathlib import Path
import json
import platform
import shutil
import sys
import tempfile
from release_candidate import command, digest, exercise, save

target = sys.argv[1]
assert {"Linux": "x86_64-unknown-linux-gnu", "Darwin": "aarch64-apple-darwin",
        "Windows": "x86_64-pc-windows-msvc"}[platform.system()] == target
assert platform.machine().lower() in (("arm64",) if "apple" in target else ("x86_64","amd64"))
stem = "wepp_forest_rs_261219"
notes = stem + "_release_notes.md"
docs = Path("docs/release-notes") / stem
manifest = json.loads((docs / "publication-manifest.json").read_bytes())
inputs = Path("candidate")
qual = json.loads((inputs / "qualification.json").read_bytes())
assert qual["source_commit"] == manifest["model_source_identity"] == "e4f806c7d790bd99fc71e43e85ade665824242ae"
assert qual["target"] == target and qual["package_version"] == "1.3.0"
ext = ".exe" if "windows" in target else ""
source = inputs / qual["archive"]
assert f"{digest(source)}  {source.name}" in (docs / "archive-sha256.txt").read_text().splitlines()
out = Path("final").resolve()
out.mkdir()
with tempfile.TemporaryDirectory() as tmp:
    stage = Path(tmp) / "stage"
    shutil.unpack_archive(source, stage)
    folder = stage / stem
    assert manifest["publication_status"] == "approved"
    assert digest(docs / manifest["pdf_filename"]) == manifest["pdf_sha256"]
    # Keep the approved scientific text. Make links usable outside the repository.
    repo = "https://github.com/wepp-in-the-woods/wepp-forest-rs"
    base = repo + "/blob/5f16458019b0eeb30edb9ef350983605e39105ea/"
    text = (Path("release") / notes).read_text(encoding="utf-8")
    text = text.replace("](../docs/", "](" + base + "docs/")
    assert "](../" not in text and "wepp_forest_rs_261219-1.3.0" in text
    (folder / notes).write_bytes(text.encode("utf-8"))
    with (folder / "CITATION.cff").open("ab") as citation:
        citation.write(b'\nversion: "1.3.0"\ndate-released: 2026-12-19\ncommit: e4f806c7d790bd99fc71e43e85ade665824242ae\n')
    roles = {}
    for role, suffix in (("watershed",""),("hillslope","_hill")):
        name = stem + suffix + ext
        sidecar = folder / (name + ".json")
        data = json.loads(sidecar.read_bytes())
        assert data["binary_role"] == role and data["binary_name"] == name
        assert data["sha256"] == manifest["binary_sha256"][target + "/" + name] == digest(folder / name)
        assert data["source_commit"] == qual["source_commit"] and data["target"] == target
        assert data["validation"] == {"status":"candidate"}
        data["validation"] = {"release_notes":notes}
        save(sidecar, data)
        roles[name] = data
    archive = Path(shutil.make_archive(str(out / f"{stem}-{target}"), "zip" if ext else "gztar", stage, stem))
    unpack = Path(tmp) / "unpack"
    shutil.unpack_archive(archive, unpack)
    pair = unpack / stem
    for f in folder.rglob("*"):
        if f.is_file():
            assert digest(f) == digest(pair / f.relative_to(folder))
    for name, data in roles.items():
        assert json.loads(command(pair / name, "capabilities", "--json")) == data["features"]
        assert command(pair / name, "--version") == "wepp-forest-rs 1.3.0"
        assert (pair / data["validation"]["release_notes"]).exists()
    for key,value in exercise(pair, stem, ext, out).items():
        assert value == qual[key], key
    for name in ("daily.csv", "water.csv", "events.csv", "budget.csv"):
        assert (inputs / name).read_text() == (out / name).read_text(), name
    qual["archive"] = archive.name
    save(out / "qualification.json", qual)
    sha = f"{digest(archive)}  {archive.name}\n"
    (out / "SHA256SUMS").write_text(sha)
    print(sha)
