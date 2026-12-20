"""Exercise finalized 1.3.1 bundles against the original native qualification."""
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
stem = "wepp_forest_rs_261220"
notes = stem + "_release_notes.md"
pins = {
  "x86_64-unknown-linux-gnu": {
    "archive": "wepp_forest_rs_261220-x86_64-unknown-linux-gnu-candidate.tar.gz",
    "sha256": "2825dd2cb58a0a96fbb7d77d46e711da45cb2d97e18fe0a8088739913d43744a",
    "binary": "52fd021e2f495229225ddef0f57132bc2a25279045089a8355992c48d8a03118"
  },
  "x86_64-pc-windows-msvc": {
    "archive": "wepp_forest_rs_261220-x86_64-pc-windows-msvc-candidate.zip",
    "sha256": "df1162bde000814fd5736ce58818c37efea70543041d97ec1d0995c679340e32",
    "binary": "b43d4db09d1c806173827b65d4d741e705160177f3e92a5de260ad97b27f3317"
  },
  "aarch64-apple-darwin": {
    "archive": "wepp_forest_rs_261220-aarch64-apple-darwin-candidate.tar.gz",
    "sha256": "6f1e3e8af1ff9232b573d16a56f70568873cc45569d0367ce4c8aa2a44bdaee0",
    "binary": "d25eb2b6ddfc12215887ac1797e428f58a2474e0c06aec523312bc45aa2dbc70"
  }
}
pin = pins[target]
inputs = Path("candidate")
qual = json.loads((inputs / "qualification.json").read_bytes())
assert qual["source_commit"] == "47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b"
assert qual["target"] == target and qual["package_version"] == "1.3.1"
ext = ".exe" if "windows" in target else ""
source = inputs / qual["archive"]
assert qual["release_tag"] == "261220"
assert source.name == pin["archive"] and digest(source) == pin["sha256"]
out = Path("final").resolve()
out.mkdir()
with tempfile.TemporaryDirectory() as tmp:
    stage = Path(tmp) / "stage"
    shutil.unpack_archive(source, stage)
    folder = stage / stem
    summary = Path("release") / notes
    assert digest(summary) == "f7c6f40a7d0412f077e0bf8a8a215ad0a6fa022c85ca44f9740e673972c9d7c7"
    shutil.copyfile(summary, folder / notes)
    with (folder / "CITATION.cff").open("ab") as citation:
        citation.write(b'\nversion: "1.3.1"\ndate-released: 2026-12-20\ncommit: 47cd1fc784a06b3654b8e2696364c5c6b9d7cc2b\n')
    roles = {}
    for role, suffix in (("watershed",""),("hillslope","_hill")):
        name = stem + suffix + ext
        sidecar = folder / (name + ".json")
        data = json.loads(sidecar.read_bytes())
        assert data["binary_role"] == role and data["binary_name"] == name
        assert data["sha256"] == pin["binary"] == qual["binary_sha256"] == digest(folder / name)
        assert data["source_commit"] == qual["source_commit"] and data["target"] == target
        assert data["package_version"] == qual["package_version"]
        assert data["rustc"] == qual["rustc"] and data["release_tag"] == qual["release_tag"]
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
        assert command(pair / name, "--version") == "wepp-forest-rs 1.3.1"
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
