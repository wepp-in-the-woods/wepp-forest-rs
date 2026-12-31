"""Bind verified experimental passes to fresh, class-resolved projections and actual scratch inputs."""

import hashlib
import json
import shutil
import sys
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from handoff import MISSING, projection
from stage import ARMS, deck, put, sha


def record(values):
    digest = hashlib.sha256(
        json.dumps(values, separators=(",", ":")).encode()
    ).hexdigest()
    return {"values": values, "sha256": digest}


DATES = pd.date_range("1980-01-01", "2003-12-31").to_numpy(dtype="datetime64[D]")


def generate(task):
    root, base, a, h, digest = task
    dest = root / "network" / a / "output"
    src = dest / f"H{h}.hbp"
    assert sha(src) == digest
    path = dest / f"interchange/H{h}.recharge.parquet"
    archive = base / f"output/interchange/H{h}.recharge.parquet"
    schema = pq.read_schema(archive)
    classes = np.zeros((len(MISSING), 5))
    v = projection(src.read_bytes(), h, classes)
    classes = classes[~MISSING]
    assert np.isfinite(classes).all() and (classes >= 0).all()
    mass = classes.sum(axis=1)
    np.testing.assert_allclose(mass, v[:, 4], rtol=1e-12, atol=1e-10)
    kind = np.where(v[:, 0] > 0, 2, np.where(v[:, 1] > 0, 1, 0))
    inputs = [
        np.full(len(v), h),
        DATES,
        kind,
        *v[:, :4].T,
        mass,
        pa.FixedSizeListArray.from_arrays(
            pa.array(classes.ravel()), type=schema.field("class_kg").type
        ),
    ]
    table = pa.Table.from_arrays(inputs, schema=schema)
    if a == "A":
        assert pq.read_table(archive, use_threads=False).equals(
            table, check_metadata=True
        ), (a, h)
        shutil.copyfile(archive, path)
    else:
        pq.write_table(table, path)
        assert pq.read_table(path, use_threads=False).equals(table, check_metadata=True)
    return (a, h), sha(path)


def stage(base, root):
    old = base / "output/H.recharge.json"
    meta = json.loads(old.read_bytes())
    assert all(record(v["values"]) == v for v in meta.values())
    template = meta["hill"]["values"]
    assert template[6] == sha(base.parent / "candidate")
    table = pd.read_csv(root / "results/handoff.csv")
    for a in ARMS:
        (root / "network" / a / "output/interchange").mkdir(exist_ok=True)
    with ProcessPoolExecutor(12) as pool:
        tasks = [
            (root, base, r.arm, r.hill, r.hbp)
            for r in table.itertuples()
            if r.source == r.arm
        ]
        hashes = dict(pool.map(generate, tasks, chunksize=3))
    controls = []
    for a in ARMS:
        inventory = []
        passes = []
        projections = []
        folder = root / "network" / a / "output"
        group = table[table.arm == a].sort_values("hill")
        for r in group.itertuples():
            i = r.hill
            src = root / "inputs" / deck(r.source)
            run = src / f"p{i}.run.toml"
            roles = {
                k: sha(src / v)
                for k, v in tomllib.loads(run.read_text())["inputs"].items()
                if isinstance(v, str)
            }
            roles["run"] = sha(run)
            if a != "A":
                roles["r4_fractions"] = sha(root / r.source / str(i) / "fractions")
            inventory.append([i, sorted(roles.items())])
            passes.append([i, r.hbp])
            key = f"interchange/H{i}.recharge.parquet"
            path = folder / key
            if r.source != a and not path.exists():
                path.hardlink_to(root / "network" / r.source / "output" / key)
            assert sha(path) == hashes[(r.source, i)]
            projections.append([i, hashes[(r.source, i)]])
        # Historical passes and projections exactly reproduce the published GW8 generation.
        solver = template[6] if a == "A" else sha(root / "solver")
        hill = record([*template[:6], solver, template[7], inventory])
        proof = record(
            [meta["receipt"]["values"][0], hill["sha256"], passes, projections]
        )
        path = folder / "H.recharge.json"
        path.write_text(
            json.dumps({"hill": hill, "receipt": proof}, separators=(",", ":"))
        )
        if a == "A":
            assert path.read_bytes() == old.read_bytes()
        controls.append(
            {
                "arm": a,
                "inputs_sha": hill["sha256"],
                "receipt_sha": proof["sha256"],
                "file_sha": sha(path),
            }
        )
        print(a, sha(path), flush=True)
    put(pd.DataFrame(controls), root / "results/receipts.csv")


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
