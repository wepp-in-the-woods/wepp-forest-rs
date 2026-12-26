"""Replay a fixed, paired panel under two input sets and three conductivity expressions."""

import csv
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
N5 = HERE.parent / "n5"
IDS = {b: range(1, n + 1, 20) for b, n in [("cedar", 864), ("blackwood", 601)]}


def sha(content):
    return hashlib.sha256(content).hexdigest()


def prepare(archive, root, basin, mode, soil_dir):
    home = archive / basin / (mode + "-both")
    src = home / "runs"
    with (N5 / "inputs.csv").open() as f:
        row = next(
            r
            for r in csv.DictReader(f)
            if (r["basin"], r["mode"], r["case"]) == (basin, mode, "both")
        )
    h = hashlib.sha256()
    for path in sorted(src.iterdir()):
        h.update(
            path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest()
        )
    assert h.hexdigest() == row["sha256"]
    with (home / "audit.csv").open() as f:
        costs = {int(r["hill"]): float(r["cpu_s"]) for r in csv.DictReader(f)}
    records = []
    jobs = []
    for hill in IDS[basin]:
        prefix = f"p{hill}"
        lines = (src / (prefix + ".sol")).read_text().splitlines(keepends=True)
        start = next(i for i, s in enumerate(lines) if s.strip() == "Any comments:") + 1
        count, flag = map(int, lines[start].split())
        assert flag == int(basin == "cedar") and lines[0].strip() == "7778"
        lines[start] = re.sub(r"0(?=\s*$)", "1", lines[start])
        prepared = "".join(lines)
        units = re.findall(r"/soils/([^/\n]+)\.sol", prepared)
        assert len(units) == count
        j = start + 1
        for o, name in enumerate(units, 1):
            n = int(lines[j].split("'")[4].split()[0])
            file = soil_dir / (name.split("-")[0] + ".sol")
            first = (
                file.read_text()
                .split("Any comments:")[1]
                .strip()
                .splitlines()[2]
                .split()
            )
            current = lines[j + 1].split()
            records.append(
                [
                    basin,
                    mode,
                    hill,
                    o,
                    name,
                    current[0],
                    current[2],
                    first[0],
                    first[2],
                    sha(file.read_bytes()),
                ]
            )
            field = list(re.finditer(r"\S+", lines[j + 1]))[2]
            lines[j + 1] = (
                lines[j + 1][: field.start()] + first[2] + lines[j + 1][field.end() :]
            )
            j += n + 2
        for arm in ["active", "no_rain", "raw", "source"]:
            if arm == "active" and basin == "cedar":
                continue
            case = root / basin / (mode + "-" + arm)
            dest = case / "runs"
            dest.mkdir(parents=True, exist_ok=True)
            for extension in ["man", "slp", "cli", "run.toml"]:
                p = src / (prefix + "." + extension)
                data = p.read_bytes()
                if extension == "run.toml" and basin == "blackwood":
                    assert data.count(b"[inputs]") == 1 and b"frost =" not in data
                    data = data.replace(b"[inputs]", b'[inputs]\nfrost = "frost.txt"')
                check(dest / p.name, data)
            check(
                dest / (prefix + ".sol"),
                ("".join(lines) if arm == "source" else prepared).encode(),
            )
            jobs.append((case, arm, hill, costs[hill]))
    for case in {j[0] for j in jobs}:
        for f in ["pmetpara.txt", "gwcoeff.txt", "frost.txt"]:
            p = src / f if f != "frost.txt" else archive / "cedar/S-both/runs/frost.txt"
            check(case / "runs" / f, p.read_bytes())
    return records, jobs


def check(path, data):
    if path.exists():
        assert path.read_bytes() == data, path
    else:
        path.write_bytes(data)


def execute(job):
    case, arm, i, _ = job
    exe = (
        archive / "trace"
        if arm == "active"
        else work / ("raw" if arm == "source" else arm)
    )
    out = case / f"hills/{i}"
    if (out / f"H{i}.hbp").exists():
        return True
    with (case / f"{i}.log").open("x") as log, (case / f"{i}.err").open("x") as err:
        p = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                exe / "target/release/wepp-forest-rs",
                "hillslopes",
                out,
                case / f"runs/p{i}.run.toml",
                "--threads",
                "1",
            ],
            cwd=case,
            stdout=log,
            stderr=err,
            check=False,
        )
    if p.returncode:
        print("FAILED", case, i, (case / f"{i}.err").read_text()[-480:], flush=True)
        return False
    return True


if __name__ == "__main__":
    archive, work, cedar, blackwood = (Path(p).resolve() for p in sys.argv[1:5])
    for build in [archive / "trace", work / "raw", work / "no_rain"]:
        assert (build / "target/release/wepp-forest-rs").is_file(), build
    jobs = []
    with (work / "inputs.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "basin",
                "mode",
                "hill",
                "ofe",
                "mapping",
                "prepared_depth_mm",
                "prepared_k_mm_h",
                "source_depth_mm",
                "source_k_mm_h",
                "sha256",
            ]
        )
        for basin, soil in [("cedar", cedar), ("blackwood", blackwood)]:
            for mode in ["D", "S"]:
                rows, tasks = prepare(archive, work, basin, mode, soil)
                w.writerows(rows)
                jobs += tasks
    jobs.sort(key=lambda j: -j[3])
    print("scheduled", len(jobs), flush=True)
    failed = 0
    with ThreadPoolExecutor(int(sys.argv[5])) as pool:
        for pos, job in enumerate(
            as_completed(pool.submit(execute, j) for j in jobs), 1
        ):
            failed += not job.result()
            if pos % 25 == 0 or pos == len(jobs):
                print(pos, failed, flush=True)
    sys.exit(bool(failed))
