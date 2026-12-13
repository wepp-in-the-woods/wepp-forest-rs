"""Regenerate Forest passes from selected local WEPPcloud decks and route identical copies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[3]
RUST = ROOT / "target/release/wepp-forest-rs"
SUPPORT = "chan.inp chntyp.txt gwcoeff.txt pmetpara.txt wepp_ui.txt snow.txt tc.txt".split()
PROJECTS = (
    "palouse-harvest-local-20261202", "symptomatic-plenty", "edde-ca-20261014",
    "amateurish-regimentation", "rlew-oceanic-crucifix", "clogging-starch",
    "barred-pro", "apochromatic-eelgrass", "declassified-ruse",
    "subtle-shipowner", "mdobre-foursquare-fovea",
)
ENV = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest(directory, names):
    return "".join(f"{digest(directory / name)}  {name}\n" for name in names)


def native(exe, directory, control, role):
    runs = directory / "runs"
    with (directory / "stdout").open("wb") as log:
        subprocess.run([exe], input=(runs / control).read_bytes(), cwd=runs,
                       env=ENV, stdout=log, stderr=subprocess.STDOUT, check=True)
    if f"WEPP COMPLETED {role} SIMULATION SUCCESSFULLY".encode() not in (directory / "stdout").read_bytes():
        raise ValueError(f"incomplete {role} run in {directory}")


def binary_control(path):
    # The current HBP host consumes neither the master filename nor its blank reply.
    lines = path.read_text().splitlines()
    if lines[4] == "../output/pass_pw0.txt":
        lines.pop(4)
        hills = int(lines[4])
        tail = 5 + 3 * hills
        if lines[tail] == "":
            lines.pop(tail)
        if lines[tail:tail + 2] != ["Yes", "No"]:
            raise ValueError("unexpected legacy record after pass list")
        if "../output/initcond_pw0.txt" in lines:
            # Older output templates predate the explicit zero-pond prompt.
            lines.remove("../output/initcond_pw0.txt")
            lines.insert(lines.index("pw0.str"), "No")
            lines.insert(lines.index("pw0.man"), "pw0.imp")
        for i in range(1, hills + 1):
            at = 4 + 3 * i
            if lines[at] != f"../output/H{i}.pass.dat":
                raise ValueError(f"unexpected hill {i} in {path}")
            lines[at] = f"../output/H{i}.hbp"
        path.write_text("\n".join(lines) + "\n")
    return int(lines[4])


HEIGHT_CONTROLS = {
    "amateurish-regimentation", "clogging-starch", "rlew-oceanic-crucifix",
    "apochromatic-eelgrass",
}


def variant(project):
    if project == "apochromatic-eelgrass":
        return project + "-paired"
    if project in HEIGHT_CONTROLS:
        return project + "-current"
    return project


def channel_controls(project, runs):
    # Only in the paired copies. Keep the source management and slope files intact.
    if project in HEIGHT_CONTROLS:
        management = runs / "pw0.man"
        old = b"0.80000 0.98000 0.65000 0.99000 0.00000 1700.00000 0.50000 0.00000"
        data = management.read_bytes()
        if data.count(old) != 1 or b"Fallow management for channel" not in data:
            raise ValueError(f"unexpected channel management in {project}")
        # WEPPpy channel.man, matching the existing cut height in metres.
        management.write_bytes(data.replace(old, old[:-7] + b"0.30400"))
    if project == "apochromatic-eelgrass":
        slope = runs / "pw0.slp"
        lines = slope.read_text().splitlines()
        if lines[0] != "2025.8" or len(lines) != 2 + 3 * int(lines[1]):
            raise ValueError("unexpected channel slope layout")
        for i in range(2, len(lines), 3):
            # Forest input.for consumes only azimuth and width from this record.
            azimuth, width, _, _ = lines[i].split()
            lines[i] = f"{azimuth} {width}"
        slope.write_text("\n".join(lines) + "\n")


def stage(project, work, archive, binaries, jobs):
    source = archive / project[:2] / project / "wepp/runs"
    base = work / ("new-" + variant(project))
    runs = base / "runs"
    runs.mkdir(parents=True)
    (base / "output").mkdir()
    support = [name for name in SUPPORT if (source / name).is_file()]
    names = ["pw0." + ext for ext in "run chn imp str man slp cli sol".split()] + support
    for name in names:
        shutil.copyfile(source / name, runs / name)
    if int((runs / "pw0.imp").read_text().split()[1]) != 0:
        raise ValueError("these controls cover unimpounded networks only")
    count = binary_control(runs / "pw0.run")
    channel_controls(project, runs)

    def hill(i):
        folder = base / "hills" / str(i)
        dest = folder / "runs"
        dest.mkdir(parents=True)
        (folder / "output").mkdir()
        inputs = [f"p{i}.{ext}" for ext in "run slp man cli sol".split()]
        for name in inputs + support:
            shutil.copyfile(source / name, dest / name)
        original = manifest(dest, inputs)
        deck = dest / inputs[0]
        data = deck.read_bytes()
        deck.write_bytes(data.replace(f"H{i}.pass.dat".encode(), f"H{i}.hbp".encode()))
        native(binaries / "wepp_hill", folder, deck.name, "HILLSLOPE")
        name = f"output/H{i}.hbp"
        shutil.copyfile(folder / name, base / name)
        return original

    with ThreadPoolExecutor(jobs) as pool:
        records = list(pool.map(hill, range(1, count + 1)))
    (base / "hills.sha256").write_text("".join(records))
    names += [f"../output/H{i}.hbp" for i in range(1, count + 1)]
    (base / "inputs.sha256").write_text(manifest(runs, names))
    return base


def route(base, binaries):
    ref = base.with_name("f-" + base.name[4:])
    ref.mkdir()
    for name in ("runs", "output"):
        shutil.copytree(base / name, ref / name)
    for row in (base / "inputs.sha256").read_text().splitlines():
        expected, name = row.split()
        if digest(ref / "runs" / name) != expected or digest(base / "runs" / name) != expected:
            raise ValueError(f"changed input {name}")
    with ThreadPoolExecutor(2) as pool:
        forest = pool.submit(native, binaries / "wepp", ref, "pw0.run", "WATERSHED")
        subprocess.run([RUST, "watershed", "pw0.run", "../release", "--forest-sources"],
                       cwd=base / "runs", env=ENV, check=True)
        forest.result()
    slots = (base / "runs/pw0.str").read_text().splitlines()[-1].split()[1:3]
    with (base / "side.csv").open("wb") as out:
        with subprocess.Popen([RUST, "pass-boundary", "pw0.run", "--forest-sources"],
                              cwd=base / "runs", env=ENV, stdout=subprocess.PIPE) as proc:
            sides = {slot.encode() for slot in slots}
            out.write(next(proc.stdout))
            for line in proc.stdout:
                if line.split(b",", 4)[3] in sides:
                    out.write(line)
            if proc.wait():
                raise ValueError(f"pass-boundary failed in {base}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("binaries", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("/wc1/runs"))
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--project", choices=PROJECTS, action="append")
    args = parser.parse_args()
    for project in args.project or PROJECTS:
        base = stage(project, args.work.resolve(), args.archive, args.binaries.resolve(), args.jobs)
        route(base, args.binaries.resolve())
        print(project, "complete", flush=True)
