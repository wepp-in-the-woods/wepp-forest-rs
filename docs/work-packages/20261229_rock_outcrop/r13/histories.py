"""Stage isolated Blackwood cases and run complete hills independently."""

import csv
import hashlib
import json
import os
import shlex
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

x = Path(os.environ["X"])
ref = Path(os.environ["G"]) / "Rule"
here = Path(__file__).resolve().parent
exe = Path(os.environ["L"]) / "image/r9/forest"
observer = x / "observer/target/release/wepp-forest-rs"
keys = ["interrill_erodibility_kg_s_m4", "rill_erodibility_s_m", "critical_shear_pa"]


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def original(p):
    lines = iter(
        l for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")
    )
    assert next(lines) == "7778"
    next(lines)
    n, flag = next(lines).split()
    assert flag == "1"
    for _ in range(int(n)):
        row = shlex.split(next(lines))
        assert float(row[-4]) == 0.75
        for _ in range(int(row[2])):
            assert float(next(lines).split()[3]) in {25, 1}
        next(lines)
        yield dict(zip(keys, map(float, row[-3:]), strict=True))


def prepare():
    assert (
        sha(exe)
        == json.loads((here.parent / "r12_refresh/inventory.json").read_bytes())[
            "inventory"
        ]["forest"]["sha256"]
    )
    assert (x / "A.audit.csv").is_file()
    data = []
    (x / "F").mkdir()
    for i in range(1, 602):
        p = f"p{i}"
        source = ref / "hills"
        control = (source / f"{p}.run.toml").read_text()
        run = tomllib.loads(control)
        assert (
            run["years"] == 46
            and run["hillslope_id"] == i
            and run["distributed_hydrology"]
        )
        new = json.loads((x / "BL" / f"{p}.soil.yaml").read_bytes())
        for ofe in new["ofes"]:
            for l in ofe["mineral"]["layers"]:
                assert l["lateral_to_vertical_ratio"] == (
                    10 if l["bottom_mm"] <= 500 else 1
                )
                # D7a changes only originally anisotropic source horizons.
                # A preparation override would reclassify a 200 mm split.
                if l["lateral_to_vertical_ratio"] == 10:
                    l["lateral_to_vertical_ratio"] = 25.0
        for case in ["A", "C", "F"]:
            d = x / case / str(i)
            if case == "A" and d.exists():
                assert (d / "run.toml").read_text() == control
                for f in run["inputs"].values():
                    if isinstance(f, str):
                        assert (d / f).samefile(source / f)
                continue
            if case == "F":
                changes = False
                for num, (o, v) in enumerate(
                    zip(new["ofes"], original(source / f"{p}.sol"), strict=True), 1
                ):
                    target = o.get("specialization") or o["mineral"]
                    actual = {k: target[k] for k in keys}
                    changes |= actual != v
                    data.append(
                        dict(
                            hill=i,
                            ofe=num,
                            rock=o["rock_area_fraction"],
                            original=not bool(o.get("specialization")),
                            changed=actual != v,
                            **{"old_" + k: v[k] for k in keys},
                            **actual,
                        )
                    )
                    target.update(v)
                if not changes:
                    d.symlink_to(x / "C" / str(i), target_is_directory=True)
                    continue
            d.mkdir(parents=True)
            for key, f in run["inputs"].items():
                if not isinstance(f, str):
                    continue
                if key == "soil" and case != "A":
                    (d / f"{p}.soil.yaml").write_text(json.dumps(new, sort_keys=True))
                else:
                    (d / f).symlink_to(source / f)
            (d / "run.toml").write_text(
                control
                if case == "A"
                else control.replace(f"{p}.sol", f"{p}.soil.yaml")
            )
    with (x / "lookup.csv").open("w") as out:
        writer = csv.DictWriter(out, list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    print(
        len(data),
        len({r["hill"] for r in data if r["changed"]}),
        sum(r["changed"] for r in data),
    )


def run(task):
    case, i = task
    d = x / case / str(i)
    if d.is_symlink():
        return 0
    if (d / "ok").exists():
        assert sha(d / "pass.hbp") == (d / "ok").read_text().strip()
        return 0
    binary = observer if case in ("A", "C") else exe
    with (d / "log").open("x") as log, (d / "obs").open("x") as out:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%e,%U,%S,%M",
                "-o",
                "time",
                binary,
                "hillslopes",
                d / "output",
                d / "run.toml",
                "--threads",
                "1",
            ],
            cwd=d,
            check=False,
            stderr=log,
            stdout=out,
        ).returncode
    if not rc:
        (d / "pass.hbp").symlink_to(f"output/H{i}.hbp")
        digest = sha(d / "pass.hbp")
        (d / "ok").write_text(digest + "\n")
    print(case, i, rc, (d / "time").read_text().strip(), flush=True)
    return rc


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1] == "stage":
        prepare()
    else:
        hills = sorted(
            range(1, 602), key=lambda i: -(ref / f"output/H{i}.hbp").stat().st_size
        )
        if len(sys.argv) > 3:
            hills = list(map(int, sys.argv[3:]))
        jobs = [(case, i) for i in hills for case in sys.argv[2].split(",")]
        with ThreadPoolExecutor(int(sys.argv[1])) as pool:
            sys.exit(int(any(list(pool.map(run, jobs)))))
