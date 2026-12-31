"""Manual R1 scratch study. Rebuild spatial inputs without changing the control."""

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R0 = HERE.parent / "r0/results"


def load(name):
    return pd.read_csv(R0 / (name + ".csv"))


def sha(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def put(d, p):
    d.to_csv(p, index=False, float_format="%.12g", lineterminator="\n")


def cohort():
    d = load("ofes")
    t = load("transitions")
    units = load("units").set_index("mukey")
    candidates = set(t.hill)
    assert len(candidates) == 68 and len(t) == 71
    # Multi-OFE forest controls with no assigned or mapped outcrop and mineral leaders.
    controls = set()
    for i, g in d.groupby("hill"):
        if (
            len(g) > 1
            and g.landuse.eq(42).all()
            and g.specialization.eq("forest").all()
            and g.mapped_rock.eq(0).all()
            and g.assigned_rock.eq(0).all()
            and g["mode"].isin([61787, 61788]).all()
            and not g.tied.any()
        ):
            controls.add(i)
    assert not candidates & controls
    base = d[d.hill.isin(candidates | controls | {1})].copy()
    assert (
        not base.tied.any()
        and units.loc[61829, "rock"] == 0.55
        and units.loc[61859, "rock"] == 0.25
    )
    base["role"] = np.select(
        [base.hill.eq(1), base.hill.isin(controls), base.hill.isin(t[t.majority].hill)],
        ["diagnostic", "control", "majority"],
        default="plurality",
    )
    return base


def profile(source, old):
    # D7b keeps survey K, anisotropy, actual terminal depth, and 200 mm break.
    head, data = source.read_text().split("Any comments:")
    depths = re.findall(r"^# +(\d+) +\S+ +(\d+\.\d+)", head, re.MULTILINE)
    end = int(float(depths[-1][1]) * 10)
    block = data.strip().splitlines()
    layers = [s.split() for s in block[2:-1]]
    assert end <= float(layers[-1][0]) < end + 200
    layers[-1][0] = str(end)
    for j, x in enumerate(layers):
        if float(x[0]) > 200:
            if not j or float(layers[j - 1][0]) < 200:
                layers.insert(j, ["200.0", *x[1:]])
            break
    # Keep OFE management coefficients, including the shrub on 143. Use local albedo.
    header = block[1].rsplit("'", 1)[0] + "'"
    values = [
        len(layers),
        block[1].rsplit("'", 1)[1].split()[1],
        *old.rsplit("'", 1)[1].split()[2:],
    ]
    return [header + " " + " ".join(map(str, values)), *[" ".join(x) for x in layers]]


def numeric(chunk):
    return list(
        map(float, chunk[0].rsplit("'", 1)[1].split() + (" ".join(chunk[1:])).split())
    )


def stage(gw, project, work):
    results = work / "results"
    results.mkdir(parents=True, exist_ok=True)
    (work / "decks").mkdir()
    r = cohort()
    expected = {
        line[66:]: line[:64] for line in (R0 / "inputs.sha256").read_text().splitlines()
    }
    files = {}

    def check(root, p):
        f = {"gw8": gw, "project": project}[root] / p
        label = root + "/" + p
        if label not in files:
            files[label] = sha(f)
            if label in expected:
                assert files[label] == expected[label], label
        return f

    check("gw8", "full/candidate")
    for name in ["runs/pw0.str", "runs/pw0.slp", "verified.csv"]:
        check("gw8", "full/Map/" + name)
    folder = "full/Map/hills/"
    for key in ("pmetpara.txt", "frost.txt"):
        shutil.copyfile(check("gw8", folder + key), work / "decks" / key)
    versions = []
    for i, g in r.groupby("hill"):
        for ext in ["cli", "slp", "man", "run.toml"]:
            fn = f"p{i}.{ext}"
            shutil.copyfile(check("gw8", folder + fn), work / "decks" / fn)
        check("gw8", f"full/Map/output/H{i}.hbp")
        f = check("gw8", folder + f"p{i}.sol")
        lines = f.read_text().splitlines()
        j = lines.index("Any comments:") + 2
        assert lines[j - 1].split() == [str(len(g)), "1"]
        new = lines[:j]
        changed = []
        for row in g.itertuples():
            count = int(lines[j].rsplit("'", 1)[1].split()[0])
            block = lines[j : j + 1 + count]
            j += 1 + count
            orig = profile(check("project", f"soils/{row.assigned}.sol"), block[0])
            assert numeric(orig) == numeric(block), (i, row.ofe, orig, block)
            candidate = profile(check("project", f"soils/{row.mode}.sol"), block[0])
            delta = numeric(block) != numeric(candidate)
            if delta:
                changed.append(row.ofe)
            # Retain the exact GW8 lower boundary, even on a changed OFE.
            new.extend([*(candidate if row.mode != row.assigned else block), lines[j]])
            new[4 + row.ofe] = (
                f"# R1 OFE {row.ofe} | SSURGO {row.mode} | {row.specialization}"
            )
            j += 1
        assert j == len(lines)
        target = work / "decks" / f.name
        target.write_text("\n".join(new) + "\n")
        versions.append(
            {
                "hill": i,
                "role": g.role.iloc[0],
                "ofes": len(g),
                "labels_changed": (g.assigned != g["mode"]).sum(),
                "values_changed": len(changed),
                "changed_ofes": "|".join(map(str, changed)),
                "control_sha256": sha(f),
                "spatial_sha256": sha(target),
            }
        )
    put(pd.DataFrame(versions), results / "decks.csv")
    (results / "history.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in sorted(files.items()))
    )
    print(
        pd.DataFrame(versions)
        .groupby("role")
        .agg(
            {
                "hill": "size",
                "ofes": "sum",
                "labels_changed": "sum",
                "values_changed": "sum",
            }
        ),
        flush=True,
    )


def run(gw, work, arm):
    path = gw / "full/Map/hills" if arm == "A" else work / "decks"
    cmd = [
        gw / "full/candidate",
        "hillslopes",
        work / arm,
        *[path / f"p{i}.run.toml" for i in sorted(cohort().hill.unique())],
        "--threads",
        "12",
        "--progress-json",
    ]
    with (work / (arm + ".log")).open("x") as stream:
        subprocess.run(
            ["/usr/bin/time", "-v", *cmd], stdout=stream, stderr=stream, check=True
        )


if __name__ == "__main__":
    gw, project, work = map(Path, sys.argv[1:4])
    if sys.argv[4] == "stage":
        stage(gw, project, work)
    else:
        run(gw, work, sys.argv[4])
