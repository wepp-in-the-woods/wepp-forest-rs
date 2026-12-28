"""Manual regression against individual D6 hillslope archives, without watershed routing."""

import csv
import hashlib
import json
import os
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
CHECK = [
    ("blackwood", 581),
    ("cedar", 741),
    ("blackwood", 101),
    ("blackwood", 561),
    ("cedar", 381),
]


def outputs(home, directory="hills"):
    return {
        str(p.relative_to(home)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (home / directory).rglob("*")
        if p.is_file()
    }


def balances(home):
    with (home / "err").open() as f:
        return [line for line in f if line.startswith("balance=")]


def check_reporting(ref, home, hill):
    """Scratch D6 reported a reconstructed water limit instead of production porosity."""
    import numpy as np
    import pyarrow.parquet as pq

    def read(directory):
        reports = directory / "hills" / str(hill) / "interchange"
        raw = (reports / "H.reporting.json").read_bytes()
        manifest = json.loads(raw)
        # Match serde_json's original float formatting in the generation digest.
        generation = raw.removeprefix(b'{"generation":').rsplit(b',"digest":', 1)[0]
        assert hashlib.sha256(generation).hexdigest() == manifest.pop("digest")
        for name, expected in manifest["generation"].pop("sha256").items():
            assert hashlib.sha256((reports / name).read_bytes()).hexdigest() == expected
        wat, soil = (
            pq.read_table(reports / f"H.{name}.parquet", use_threads=False)
            for name in ("wat", "soil")
        )
        cap, fraction = wat["ProfilePorosityCap"].to_numpy(), soil["TSMF"].to_numpy()
        assert np.array_equal(
            fraction, np.clip(wat["SoilWaterTotal"].to_numpy() / cap, 0, 1)
        )
        return (
            manifest,
            wat.drop(["ProfilePorosityCap"]),
            soil.drop(["TSMF"]),
            cap,
            fraction,
        )

    a, b = read(ref), read(home)
    assert a[0] == b[0] and a[1].equals(b[1]) and a[2].equals(b[2]), home
    return [float(np.max(np.abs(old - new))) for old, new in zip(a[3:], b[3:])]


def stage_controls(source, home, hill, mode, arm):
    runs = home / "runs"
    if mode == "D" and arm != "omitted":
        runs.symlink_to(source / "runs")
        return
    runs.mkdir()
    name = f"p{hill}.run.toml"
    text = (source / "runs" / name).read_text()
    control = tomllib.loads(text)
    if mode == "S":
        # Archived standard controls relied on the old default.
        assert "distributed_hydrology" not in control
        text = "distributed_hydrology = false\n" + text
    else:
        assert control.pop("distributed_hydrology") is True
        snow = control["inputs"].pop("snow")
        snow.pop("rst")  # Inactive for hourly Harder–Pomeroy.
        assert snow == dict(
            precipitation_phase="harder_pomeroy_hourly",
            hp_phase_temperature_offset_c=0.0,
            newsnw=100.0,
            snowpack_model="single_layer_hourly",
            compaction_rate_multiplier=1.0,
            albedo=0.5,
        )
        head, tail = text.split("[inputs.snow]")
        text = head.removeprefix("distributed_hydrology = true\n")
        if "[" in tail:
            text += "[" + tail.split("[", 1)[1]
        assert tomllib.loads(text) == control
    (runs / name).write_text(text)
    for value in control["inputs"].values():
        if isinstance(value, str):
            (runs / value).symlink_to(source / "runs" / value)


def run(archive, dest, exe, basin, hill, core, mode, arm):
    source = archive / "source" / basin / str(hill) / mode / "candidate"
    home = dest / basin / str(hill) / mode / arm
    home.mkdir(parents=True)
    stage_controls(source, home, hill, mode, arm)
    if arm == "base":
        for name in ("trial", "study-arm", "sync", "inflow", "layers"):
            if (source / name).exists():
                (home / name).write_bytes((source / name).read_bytes())
    with (home / "err").open("xb") as err:
        subprocess.run(
            [
                "taskset",
                "-c",
                str(core),
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                exe,
                "hillslopes",
                home / "hills" / str(hill),
                home / "runs" / f"p{hill}.run.toml",
                "--threads",
                "1",
            ],
            cwd=home,
            stdout=subprocess.DEVNULL,
            stderr=err,
            check=True,
        )
    cost, wall, user, system, rss = (home / "err").read_text().splitlines()[-1].split()
    assert cost == "cost"
    ref = home.parent / "parent" if mode == "S" or arm in ("omitted", "parent") else source
    files = outputs(home)
    expected = outputs(ref)
    diff = [
        k for k in files.keys() | expected.keys() if files.get(k) != expected.get(k)
    ]
    ledgers = balances(home)
    same = balances(ref) == ledgers and (mode == "S" or len(ledgers) == 5)
    print(
        basin,
        hill,
        mode,
        arm,
        wall,
        user,
        system,
        rss,
        len(files),
        sorted(diff),
        same,
        flush=True,
    )
    assert len(files) == 11 and same, home
    delta = [0.0, 0.0]
    if mode == "D" and arm == "current" and diff:
        assert {Path(k).name for k in diff} <= {
            "H.reporting.json",
            "H.soil.parquet",
            "H.wat.parquet",
        }, home
        delta = check_reporting(ref, home, hill)
    else:
        assert not diff, home
    return (
        basin,
        hill,
        mode,
        arm,
        core,
        wall,
        round(float(user) + float(system), 2),
        rss,
        11 - len(diff),
        *delta,
    )


def verify_archive(archive):
    with (PACKAGE / "d6/records.csv").open() as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["grid"] == "source" and r["mode"] == "D" and r["arm"] == "candidate"
        ]
    for r in rows:
        hill = r["hill"]
        base = archive / "source" / r["basin"] / hill / "D/candidate/hills" / hill
        for key, name in (
            ("wat", "interchange/H.wat.parquet"),
            ("pass", "interchange/H.pass.parquet"),
            ("hbp", f"H{hill}.hbp"),
        ):
            assert hashlib.sha256((base / name).read_bytes()).hexdigest() == r[key], (
                base / name
            )
    return rows


def main():
    archive, dest, exe, parent = (Path(arg).resolve() for arg in sys.argv[1:5])
    stage = sys.argv[5]
    assert stage in ("panel", "check", "standard", "short", "defaults")
    cases = (
        [case for case in CHECK if case[1] in (101, 561)] if stage == "short" else CHECK
    )
    if stage == "panel":
        rows = verify_archive(archive)
        cases = [
            (r["basin"], int(r["hill"]))
            for r in sorted(rows, key=lambda r: -float(r["cpu_s"]))
        ]
        assert len(set(cases)) == len(cases) == 75
    cores = sorted(os.sched_getaffinity(0))[: min(len(cases), 16)]
    mode = "S" if stage == "standard" else "D"
    reference = archive / "candidate/model/target/release/wepp-forest-rs"
    if stage in ("check", "short"):
        assert (
            hashlib.sha256(reference.read_bytes()).hexdigest()
            == "1e7320da5b97fbbea6543cfa544e0b967e8f108e4b7f5d280ede862dcddd697d"
        )

    def worker(i):
        results = []
        for basin, hill in cases[i :: len(cores)]:
            arms = [("current", exe)]
            if stage == "defaults":
                arms = [("parent", parent), ("omitted", exe)]
            if stage == "standard":
                arms.insert(0, ("parent", parent))
            if stage in ("check", "short"):
                arms.insert(0, ("base", reference))
            for arm, binary in arms:
                results.append(
                    run(archive, dest, binary, basin, hill, cores[i], mode, arm)
                )
        return results

    with ThreadPoolExecutor(len(cores)) as pool:
        data = [row for group in pool.map(worker, range(len(cores))) for row in group]
    with (dest / "checks.csv").open("x") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "basin",
                "hill",
                "mode",
                "arm",
                "core",
                "wall_s",
                "cpu_s",
                "rss_kib",
                "byte_matches",
                "max_capacity_mm",
                "max_tsmf",
            )
        )
        w.writerows(data)


if __name__ == "__main__":
    main()
