"""Build a dated archive from native Cargo output and test its extracted roles."""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib

from release_sidecars import write_pair

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ("x86_64-unknown-linux-gnu", "x86_64-pc-windows-msvc", "aarch64-apple-darwin")


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def licenses(folder, target):
    for name in ("LICENSE", "NOTICE", "CITATION.cff", "docs/attribution.md",
                 "third_party/openwepp/LICENSE", "third_party/openwepp/NOTICE",
                 "third_party/openwepp/Apache-2.0.txt"):
        (folder / name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / name, folder / name)
    metadata = json.loads(command("cargo", "metadata", "--locked", "--format-version", "1",
                                  "--filter-platform", target))
    with (folder / "DEPENDENCIES.txt").open("w", encoding="utf-8") as out:
        for package in sorted(metadata["packages"], key=lambda p: p["id"]):
            if not package["source"]:
                continue
            name = package["name"]
            print(name, package["version"], package["license"], file=out)
            directory = Path(package["manifest_path"]).parent
            files = sorted(p for p in directory.iterdir() if p.is_file() and
                           p.name.lower().startswith(("license", "copying", "notice")))
            if not files and package["license"] == "Apache-2.0":
                files = [ROOT / "third_party/openwepp/Apache-2.0.txt"]
            if not files:
                raise ValueError(f"review missing license text for {name}")
            for path in files:
                print(path.read_text(encoding="utf-8"), file=out)


def records(path, length):
    with path.open(newline="") as f:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    if len(rows) != length or any(not math.isfinite(v) for r in rows for v in r.values()):
        raise ValueError(f"unexpected record count or nonfinite value in {path}")
    return rows


def check_sediment(days):
    """Check the connected example, which starts with no suspended sediment."""
    fluxes = ("hills_kg", "detached_kg", "released_kg", "deposited_kg", "outlet_kg")
    previous = 0.0
    for i, day in enumerate(days, 1):
        hills, fresh, released, deposited, outlet = (day[k] for k in fluxes)
        opening = day["opening_suspended_kg"]
        closing = day["closing_suspended_kg"]
        if opening != previous:
            raise ValueError(f"suspended sediment discontinuity on day {i}: {previous} -> {opening}")
        amounts = (opening, hills, fresh, released, deposited, outlet, closing)
        error = math.fsum((opening, hills, fresh, released, -deposited, -outlet, -closing))
        # One unit in the last place per reported f64 operand at the ledger scale.
        bound = len(amounts) * math.ulp(math.fsum(amounts))
        if ((day["year"], day["day"]) != (1, i) or min(amounts) < 0
                or max(abs(error), abs(day["residual_kg"])) > bound):
            raise ValueError(f"check sediment budget on day {i}: {day}")
        previous = closing
    totals = {k: math.fsum(r[k] for r in days) for k in fluxes}
    if min(totals.values()) <= 0:
        raise ValueError(f"missing sediment process in connected example: {totals}")
    return totals


def exercise(folder, stem, ext, evidence, *, source=ROOT):
    hill = folder / (stem + "_hill" + ext)
    watershed = folder / (stem + ext)
    daily = evidence / "daily.csv"
    with daily.open("wb") as f:
        subprocess.run([hill, "run", source / "examples/delicate-game/p1.run.toml"], stdout=f, check=True)
    rows = records(daily, 1095)
    for i, r in enumerate(rows):
        if (r["ofe"], r["simulation_year"], r["julian_day"]) != (1, i // 365 + 1, i % 365 + 1):
            raise ValueError(f"unexpected hillslope key at record {i+1}")
    work = folder.parent / "check"
    for name in ("examples/delicate-game", "examples/run-files", "tests/fixtures/channel-runon"):
        shutil.copytree(source / name, work / name, ignore=shutil.ignore_patterns("output"))
    deck = work / "examples/run-files"
    output = deck / "output"
    subprocess.run([hill, "hillslopes", output, deck / "p1.run.toml"], check=True)
    subprocess.run([watershed, "watershed", deck / "pw0.run.toml", output], check=True)
    tables = list((output / "interchange").glob("*.parquet"))
    required = ["H.peak.parquet", "H.wat.annual.parquet", "H.reporting.json"]
    # Rehearsals can replay the pre-Zenodo 1.3.1 archive.
    version = tomllib.loads((source / "Cargo.toml").read_text(encoding="utf-8"))["package"]["version"]
    expected = 21 if version == "1.3.1" else 22
    if expected == 22:
        required.append("sediment.channel.daily.parquet")
    if (len(tables) != expected or not all((output / "interchange" / name).is_file() for name in required)
            or (output / "interchange/sediment_delivery.hill.parquet").exists()
            or not (output / "H1.hbp").stat().st_size):
        raise ValueError("incomplete watershed output")
    for name, count in (("bed_storage.csv", 3650), ("sediment_steps.csv", 52560)):
        with (output / name).open() as f:
            if sum(1 for _ in f) != count + 1:
                raise ValueError(f"unexpected length for {name}")
    budget = shutil.copyfile(output / "sediment_budget.csv", evidence / "budget.csv")
    if version not in ("1.3.1", "1.3.2"):
        # Prove the advertised opt-in path using the same connected pass.
        trace = deck / "trace.toml"
        trace.write_text((deck / "pw0.run.toml").read_text() +
                         "\n[routing]\ntrace_hillslope_sediment = true\nhillslope_event_threshold_kg = 1.0\n")
        traced = work / "traced"
        subprocess.run([watershed, "watershed", trace, traced], check=True)
        if not (traced / "interchange/sediment_delivery.hill.parquet").stat().st_size:
            raise ValueError("empty annual hillslope sediment output")
        if digest(traced / "sediment_budget.csv") != digest(budget):
            raise ValueError("tracing changed the sediment budget")
    # Repeat routing with the same pass to compare daily outlet discharge,
    # peak rate and printed channel storage as well as the sediment ledger.
    control = deck / "text.toml"
    control.write_text((deck / "pw0.run.toml").read_text().replace('format = "parquet"', 'format = "text"'))
    text = work / "text"
    subprocess.run([watershed, "watershed", control, text], check=True)
    if digest(text / "sediment_budget.csv") != digest(budget):
        raise ValueError("text and Parquet runs have different sediment budgets")
    events = shutil.copyfile(text / "water_events.csv", evidence / "events.csv")
    water = evidence / "water.csv"
    water.write_text("".join(",".join(row.split()) + "\n"
                             for row in (text / "chanwb.out").read_text().splitlines()))
    for i, (event, wb) in enumerate(zip(records(events, 365), records(water, 365), strict=True), 1):
        if ((event["year"], event["day"], event["element"]) != (1, i, 2)
                or (wb["Year"], wb["Day"], wb["Element"], wb["Channel"]) != (1, i, 2, 1)):
            raise ValueError(f"unexpected channel key on day {i}")
    days = records(budget, 365)
    totals = check_sediment(days)
    return dict(totals=totals, tables=len(tables), water_residual_day1_m3=days[0]["water_residual_m3"],
                max_abs_sediment_residual_kg=max(abs(d["residual_kg"]) for d in days))


def replay(source, folder, target, reference, work):
    qualification = json.loads((reference / "qualification.json").read_bytes())
    stem = "wepp_forest_rs_" + qualification["release_tag"]
    extension = ".exe" if "windows" in target else ""
    evidence = work / "evidence"
    evidence.mkdir()
    exercise(folder, stem, extension, evidence, source=source)
    for report, count in (("daily", 1095), ("budget", 365), ("events", 365), ("water", 365)):
        name = report + ".csv"
        if records(evidence / name, count) != records(reference / name, count):
            raise ValueError(f"qualification mismatch: {name}")
    print(f"{target}: 1095 hillslope and 365 connected days match all four candidate datasets")


def available_tag(source_day, directory, version=None):
    """Reserve prior builds' identifiers even when two commits share a date."""
    # The performance and pollutant reissues retain the 261219 role names.
    # Each has a distinct, versioned Git tag.
    if version in ("1.2.2", "1.3.0"):
        return "261219"
    day = source_day
    while (directory / f"wepp_forest_rs_{day:%y%m%d}_release_notes.md").exists():
        day += timedelta(days=1)
    return day.strftime("%y%m%d")


def build(target, dest):
    version = tomllib.loads((ROOT / "Cargo.toml").read_text())["package"]["version"]
    commit = command("git", "rev-parse", "HEAD")
    branch = os.getenv("GITHUB_REF_NAME") or command("git", "rev-parse", "--abbrev-ref", "HEAD")
    source_day = date.fromisoformat(command("git", "show", "-s", "--format=%cs", "HEAD"))
    tag = available_tag(source_day, ROOT / "release", version)
    stem = f"wepp_forest_rs_{tag}"
    ext = ".exe" if "windows" in target else ""
    binary = ROOT / "target" / target / "release" / ("wepp-forest-rs" + ext)
    if command(binary, "--version") != "wepp-forest-rs " + version:
        raise ValueError("binary and Cargo versions differ")
    if f"host: {target}" not in command("rustc", "-vV").splitlines():
        raise ValueError(f"expected a native {target} build")
    rustc = command("rustc", "-V")
    built = datetime.fromtimestamp(binary.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / stem
        stage.mkdir()
        licenses(stage, target)
        for role in ("", "_hill"):
            shutil.copy2(binary, stage / (stem + role + ext))
        write_pair(stage, tag, commit, branch, built, windows=bool(ext), candidate=True,
                   target=target, package_version=version, rustc=rustc)
        archive = Path(shutil.make_archive(str(dest / f"{stem}-{target}-candidate"),
                                           "zip" if ext else "gztar", stage.parent, stem))
        extracted = Path(tmp) / "extracted"
        shutil.unpack_archive(archive, extracted)
        folder = extracted / stem
        for file in stage.rglob("*"):
            if file.is_file() and digest(file) != digest(folder / file.relative_to(stage)):
                raise ValueError(f"archive mismatch for {file.name}")
        results = exercise(folder, stem, ext, dest)
        save(dest / "qualification.json", dict(target=target, package_version=version, source_commit=commit,
             rustc=rustc, release_tag=tag, binary_sha256=digest(binary), archive=archive.name, **results))
        (dest / "SHA256SUMS").write_text(f"{digest(archive)}  {archive.name}\n")
        print((dest / "qualification.json").read_text())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=TARGETS)
    parser.add_argument("--output", type=Path, default=ROOT / "target/candidate")
    args = parser.parse_args()
    build(args.target, args.output.resolve())
