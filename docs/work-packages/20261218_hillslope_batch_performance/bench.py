"""Manual Forest runner. Execute under taskset, give a new trial name each time."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import tomllib
from pathlib import Path


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inventory(root):
    return {
        str(p.relative_to(root)): digest(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def save(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n")


def copy(src, dst):
    with open(src, "rb") as source, open(dst, "xb") as target:
        shutil.copyfileobj(source, target, 1024**2)


def prepare(w):
    src = Path("/wc1/runs/op/opaque-fleet/wepp/runs")
    ids = range(1, 160)
    names = {"gwcoeff.txt", "pmetpara.txt", "snow.txt", "wepp_ui.txt"}
    names.update(
        f"p{i}.{suffix}"
        for i in ids
        for suffix in ("cli", "man", "slp", "sol", "run.toml")
    )
    assert {p.name for p in src.iterdir()} == names
    assert all(p.is_file() and not p.is_symlink() for p in src.iterdir())
    for i in ids:
        p = f"p{i}"
        cfg = tomllib.loads((src / f"{p}.run.toml").read_text())
        assert cfg == {
            "schema": "wepp-forest-hillslope-runfile-v1",
            "run_name": p,
            "hillslope_id": i,
            "years": 100,
            "water_balance": "hourly",
            "unit_system": "metric",
            "inputs": {
                "management": p + ".man",
                "slope": p + ".slp",
                "soil": p + ".sol",
                "climate": p + ".cli",
                "gwcoeff": "gwcoeff.txt",
                "pmetpara": "pmetpara.txt",
                "snow": {"rst": 0, "newsnw": 100, "ssd": 250},
            },
            "outputs": {
                "format": "parquet",
                "pass": f"H{i}.hbp",
                "totalwatsed3": False,
            },
        }
    baseline = inventory(src)
    save(w / "full.json", baseline)
    shutil.copytree(src, w / "full", copy_function=copy)
    assert inventory(w / "full") == baseline


def sample(pid, output):
    sizes = {}
    for root, dirs, files in os.walk(output):
        for f in files:
            try:
                s = (Path(root) / f).stat()
                sizes[s.st_ino] = (s.st_size, "spill" in root or "spill" in f)
            except FileNotFoundError:
                pass
    try:
        tasks = list(Path(f"/proc/{pid}/task").iterdir())
        wait = [(p / "wchan").read_text() for p in tasks]
        status = Path(f"/proc/{pid}/status").read_text().splitlines()
        rss = next(int(l.split()[1]) for l in status if l.startswith("VmRSS:"))
        cpu = sum(map(int, Path(f"/proc/{pid}/stat").read_text().split()[13:15]))
    except (OSError, StopIteration):
        return
    return [
        rss,
        cpu,
        sum(n for n, _ in sizes.values()),
        sum(n for n, s in sizes.values() if s),
        wait.count("0"),
        wait,
        os.getloadavg()[0],
    ]


def trial(w, name, deck, exe, threads, count, *options):
    assert (
        name and name == Path(name).name and deck in ("full", "long", "short", "skew")
    )
    binary = Path(exe).resolve(strict=True)
    folder = w / name
    folder.mkdir()
    runs, output = folder / "runs", folder / "output"
    output.mkdir()
    ids = list(range(1, int(count) + 1))
    base = json.loads((w / (deck + ".json")).read_text())
    selected = {
        k: v
        for k, v in base.items()
        if not k.startswith("p")
        or k == "pmetpara.txt"
        or int(k[1:].split(".")[0]) in ids
    }
    runs.mkdir()
    for k in selected:
        copy(w / deck / k, runs / k)
    assert inventory(runs) == selected
    if "omit-pass" in options:
        for i in ids:
            path = runs / f"p{i}.run.toml"
            line = f'pass = "H{i}.hbp"\n'
            assert line in path.read_text()
            path.write_text(path.read_text().replace(line, ""))
            selected[path.name] = digest(path)
    save(folder / "inputs.json", selected)
    if "reverse" in options:
        ids.reverse()
    cmd = [
        str(binary),
        "hillslopes",
        "../output",
        *[f"p{i}.run.toml" for i in ids],
        "--threads",
        threads,
    ]
    if "progress" in options or "stamp" in options:
        cmd.append("--progress-json")
    meta = {
        "command": cmd,
        "sha256": digest(binary),
        "affinity": sorted(os.sched_getaffinity(0)),
        "load": os.getloadavg(),
        "free": shutil.disk_usage(folder).free,
        "start": time.time(),
    }
    save(folder / "meta.json", meta)
    assert meta["free"] > 32 * 2**30
    with (
        (folder / "samples").open("w") as log,
        (folder / "stdout").open("wb") as out,
        (folder / "stderr").open("wb") as err,
    ):
        start = time.monotonic()
        stamp = "stamp" in options
        proc = subprocess.Popen(
            cmd,
            cwd=runs,
            env=dict(os.environ, TMPDIR=str(folder)),
            stdout=subprocess.PIPE if stamp else out,
            stderr=err,
        )
        if stamp:

            def read():
                with (folder / "times").open("w") as times:
                    for line in proc.stdout:
                        print(time.monotonic() - start, file=times)
                        out.write(line)

            reader = threading.Thread(target=read)
            reader.start()
        done = threading.Event()

        def monitor():
            while not done.wait(1):
                data = sample(proc.pid, output)
                if data:
                    print(
                        json.dumps([time.monotonic() - start, *data]),
                        file=log,
                        flush=True,
                    )

        sampler = threading.Thread(target=monitor)
        sampler.start()
        _, status, ru = os.wait4(proc.pid, 0)
        elapsed = time.monotonic() - start
        proc.returncode = code = os.waitstatus_to_exitcode(status)
        done.set()
        sampler.join()
        if stamp:
            reader.join()
        meta["accounting"] = "wait4"
    meta.update(
        wall=elapsed,
        user=ru.ru_utime,
        system=ru.ru_stime,
        rss=ru.ru_maxrss,
        code=code,
        cores=(ru.ru_utime + ru.ru_stime) / elapsed,
        published=sum(p.stat().st_size for p in output.rglob("*") if p.is_file()),
    )
    save(folder / "time.json", meta)
    print(name, code, elapsed, meta["cores"], flush=True)
    assert code == 0 and (
        "--progress-json" in cmd or not (folder / "stdout").stat().st_size
    )
    assert inventory(runs) == selected
    save(folder / "outputs.json", inventory(output))


if __name__ == "__main__":
    os.umask(0o077)
    root = Path(sys.argv[1]).resolve(strict=True)
    assert root.parent == Path("/wc1/benchmarks") and root.name.startswith(
        "wepp-forest-rs-hillslopes."
    )
    assert any(
        line.split()[4] == "/wc1" and " - nfs4 " in line
        for line in Path("/proc/self/mountinfo").read_text().splitlines()
    )
    if sys.argv[2] == "prepare":
        prepare(root)
    else:
        trial(root, *sys.argv[2:])
