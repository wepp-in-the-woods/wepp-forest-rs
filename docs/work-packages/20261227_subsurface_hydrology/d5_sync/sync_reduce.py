"""Run the D5 audit, return and regrouping checks in private history directories."""

import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d5"))
from diagnosis import profile
from inspect_planes import digest, one
from sync_histories import (
    ARCHIVE,
    BASE,
    controls,
    extra,
    home,
    interaction,
    jobs,
    tasks,
)


def cases():
    return [("cascade", j) for j in controls()] + [
        ("integrated", j)
        for j in [*jobs(), *tasks(), *extra(), *interaction()]
        if not j[-1]
    ]


def geometry(folder):
    with (folder / "1.err").open("rb") as f:
        return header(f)


def header(f):
    rows = []
    for x in f:
        if x.startswith(b"ROOT,"):
            break
        if x.startswith(b"CELL,"):
            rows.append(x)
    return rows


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def records(folder):
    with (folder / "1.err").open("rb") as f:
        f.seek(-min(f.seek(0, 2), 1024 * 1024), 2)
        rows = f.read().splitlines()
    assert rows[-1].startswith(b"cost "), folder
    return rows


def process(job):
    work, arm, j = job
    b, t, k, m, n, _ = j
    folder = work / arm
    root = home(folder, j)
    old = home(ARCHIVE, (b, t, 8, m, n, False))
    assert digest(root) == digest(old)
    geometry_rows = geometry(root)
    assert len(geometry_rows) == (5 if b == "blackwood" else 8) * n
    assert geometry_rows == geometry(old)
    lines = records(root)
    result = one((folder, j))
    a, events, groups = result
    a["arm"] = arm if m == "D" else "standard"
    a["geometry"] = hashlib.sha256(b"".join(geometry_rows)).hexdigest()
    a["rss_kib"] = int(lines[-1].split()[-1])
    if m == "D":
        (row,) = [x for x in lines if x.startswith(b"SYNC,")]
        _, flag, steps, c = row.split(b",")
        assert int(steps) == k and (flag == b"true") == (arm == "integrated")
        a["max_kh_dt"] = float(c)
        assert 0 < float(c) <= 0.5
        details = profile((folder, j))
        for x in details:
            x["wet_hours_200"] *= n if x["band"] == "all" else n // 4
    else:
        details = []
    control = []
    if arm == "cascade" or m == "S":
        for key, path in [
            ("hbp", "H1.hbp"),
            ("wat", "interchange/H.wat.parquet"),
            ("pass", "interchange/H.pass.parquet"),
        ]:
            a[key + "_equal"] = sha(root / "hills/1" / path) == sha(
                old / "hills/1" / path
            )
        before, after = [pd.read_parquet(r / "summary.parquet") for r in [old, root]]
        assert before.index.equals(after.index)
        for c in before:
            diff = after[c] - before[c]
            idx = diff.abs().idxmax()
            control.append(
                {
                    "run": a["run"],
                    "quantity": c,
                    "date": str(idx.date()),
                    "prior": before.at[idx, c],
                    "value": after.at[idx, c],
                    "max_abs": abs(diff[idx]),
                    "full_delta": diff.iloc[-1]
                    if c in ("soil", "swe", "ice")
                    else diff.sum(),
                }
            )
    (root / "evidence.json").write_text(
        json.dumps(
            [a, events, groups, details, control], default=float, allow_nan=False
        )
    )
    print("verified", arm, a["run"], flush=True)


def write(rows, name, folder, columns=None):
    pd.DataFrame(rows, columns=columns).to_csv(
        folder / (name + ".csv"), index=False, float_format="%.12g"
    )


def collect(work, extension=()):
    data = []
    for arm, j in [*cases(), *extension]:
        data.append(json.loads((home(work / arm, j) / "evidence.json").read_text()))
    write([x[0] for x in data], "planes", work)
    write(
        [{**event, "arm": a["arm"]} for a, events, *_ in data for event in events],
        "storms",
        work,
    )
    write(
        [r for a, e, g, p, c in data for r in g],
        "regroup",
        work,
        (BASE / "d5/regroup.csv").read_text().splitlines()[0].split(","),
    )
    write(
        [{**r, "arm": a["arm"]} for a, e, g, p, c in data for r in p], "profile", work
    )
    write([r for a, e, g, p, c in data for r in c], "scheduling", work)


def ready(path):
    f = path / "1.err"
    if not f.exists() or f.stat().st_size < 100:
        return False
    with f.open("rb") as stream:
        stream.seek(-100, 2)
        return stream.readlines()[-1].startswith(b"cost ")


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    incremental = "--ready" in sys.argv
    pending = []
    for arm, j in cases():
        folder = work / arm
        root = home(folder, j)
        if incremental and ((root / "evidence.json").exists() or not ready(root)):
            continue
        if (
            incremental
            and j[1] == 2
            and j[4] == 40
            and not ready(home(folder, (*j[:-1], True)))
        ):
            continue
        pending.append((work, arm, j))
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(process, pending))
    if not incremental or all(
        (home(work / arm, j) / "evidence.json").exists() for arm, j in cases()
    ):
        collect(work)
