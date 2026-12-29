"""Stage checked passes for the HBP 3.0 recharge reader and launch the frozen GW8 router."""

import csv
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from columns_r4 import FIELDS
from stage import ARMS, PKG, deck, put, sha

GW8 = PKG.parent / "20261228_groundwater/gw8"
sys.path.insert(0, str(GW8))
from bench import fingerprint


def prepare(gw, x):
    sample = pd.read_csv(GW8 / "results/Map-samples.csv").query(
        "path=='recharge' and role=='candidate'"
    )
    base = gw / "full/Map"
    binary = gw / "final/pair/wepp_forest_rs_261228"
    assert sample.binary_sha256.eq(sha(binary)).all()
    orig = base / "runs"
    control = orig / "pw0.run.toml"
    assert sample.control_sha256.eq(sha(control)).all()
    net = tomllib.loads(control.read_text())["inputs"]
    assert len(net["hillslopes_block"]) == 864
    assert all(
        row == {"pass_file": f"../output/H{i}.hbp", "hillslope_id": i}
        for i, row in enumerate(net["hillslopes_block"], 1)
    )
    keys = {v for v in net.values() if isinstance(v, str)} | {control.name, "pw0.chn"}
    receipts = {name: sha(orig / name) for name in keys}
    receipts["router"] = sha(binary)
    receipts["experimental_hill"] = sha(x / "solver")
    (x / "results/router.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in sorted(receipts.items()))
    )
    table = pd.read_csv(x / "results/cases.csv")
    old = pd.read_csv(PKG / "r2/results/checks.csv").set_index(["arm", "hill"])
    historical = pd.read_csv(base / "verified.csv").set_index("hill")
    hashes = table.set_index(["arm", "hill"])
    checks = []
    costs = []
    for arm in ARMS:
        folder = x / "network" / arm
        runs = folder / "runs"
        output = folder / "output"
        runs.mkdir(parents=True, exist_ok=True)
        output.mkdir(exist_ok=True)
        for name in keys:
            shutil.copyfile(orig / name, runs / name)
            assert sha(runs / name) == receipts[name]
        for r in table[table.arm == arm].itertuples():
            i = r.hill
            p = x / r.source / str(i)
            for key in [arm, r.source]:
                assert (
                    sha(x / "inputs" / deck(key) / f"p{i}.sol")
                    == hashes.loc[key, i].soil_sha
                )
                assert sha(x / key / str(i) / "fractions") == r.fraction_sha
            assert (p / "ok").read_text() == receipts["experimental_hill"]
            info = json.loads((p / "checked.json").read_text())
            assert (info["hill"], info["arm"]) == (i, r.source)
            if r.source == "A":
                assert r.changes == 0
                assert (
                    historical.loc[i, "new_sha256"]
                    == info["hbp"]
                    == sha(base / f"output/H{i}.hbp")
                )
            if (arm, i) in old.index:
                for k in ("water_sha", "terminal_sha", "hbp"):
                    assert old.loc[(arm, i), k] == info[k], (arm, i, k)
            target = output / f"H{i}.hbp"
            if not target.exists():
                target.hardlink_to(p / "pass.hbp")
            assert sha(target) == info["hbp"]
            cost = {k: info.pop(k) for k in ["cpu_s", "wall_s", "rss_kib"]}
            if arm == r.source:
                costs.append(dict(arm=arm, hill=i, **cost))
            checks.append(
                {**info, "arm": arm, "source": r.source, "bytes": target.stat().st_size}
            )
    put(pd.DataFrame(checks), x / "results/handoff.csv")
    put(pd.DataFrame(costs), x / "results/hill_cost.csv")
    return binary


def assemble(x, arm):
    table = pd.read_csv(x / "results/handoff.csv")
    hills = table[table.arm == arm]
    topo = np.loadtxt(x / "network" / arm / "runs/pw0.str", skiprows=1, dtype=int)
    assert topo.shape[0] == 371
    receiver = {h: i for i, ids in enumerate(topo[:, 1:4]) for h in ids if h > 0}
    assert len(receiver) == np.count_nonzero(topo[:, 1:4]) == 864
    summed = np.zeros((8766, len(FIELDS)))
    recharge = np.zeros((8766, 371))
    summary = []
    for r in hills.sort_values("hill").itertuples():
        v = np.load(x / r.source / str(r.hill) / "flux.npy")
        summed += v
        recharge[:, receiver[r.hill]] += v[:, FIELDS.index("recharge")]
        summary.append(
            dict(
                arm=arm,
                hill=r.hill,
                reach=receiver[r.hill] + 1,
                area_m2=r.area_m2,
                **dict(zip(FIELDS, v.sum(axis=0))),
            )
        )
    np.save(x / "network" / arm / "recharge.npy", recharge)
    np.save(x / "network" / arm / "daily.npy", summed)
    return summary


def route(gw, x, arm, trial, cpus="16-25"):
    binary = gw / "final/pair/wepp_forest_rs_261228"
    folder = x / "network" / arm
    control = folder / "runs/pw0.run.toml"
    out = folder / trial
    out.mkdir()
    with (out / "stderr").open("w") as err:
        cmd = [
            "/usr/bin/time",
            "-f",
            "%e,%U,%S,%M",
            "-o",
            out / "time",
            "taskset",
            "-c",
            cpus,
            binary,
            "watershed",
            control,
            out / "output",
            "--threads",
            "10",
            "--pass-memory-mib",
            "4096",
        ]
        subprocess.run(cmd, stderr=err, check=True)
    wall, user, system, rss = map(float, (out / "time").read_text().split(","))
    digest = fingerprint(out / "output")
    if arm == "A":
        expected = pd.read_csv(GW8 / "results/Map-samples.csv").query(
            "path=='recharge' and role=='candidate'"
        )
        assert expected.output_sha256.eq(digest).all(), digest
    memo = folder / "digest"
    if memo.exists():
        assert digest == memo.read_text()
    else:
        memo.write_text(digest)
    size = sum(f.stat().st_size for f in (out / "output").rglob("*") if f.is_file())
    rec = [arm, trial, cpus, wall, user, system, int(rss), size, digest]
    print(*rec, flush=True)
    with (x / "results/network_cost.csv").open("a") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        if handle.tell() == 0:
            writer.writerow(
                [
                    "arm",
                    "trial",
                    "cpus",
                    "wall_s",
                    "user_s",
                    "system_s",
                    "rss_kib",
                    "output_bytes",
                    "output_sha",
                ]
            )
        writer.writerow(rec)


if __name__ == "__main__":
    gw, x = (Path(p).resolve() for p in sys.argv[1:3])
    if sys.argv[3] == "stage":
        prepare(gw, x)
        put(
            pd.DataFrame([r for a in ARMS for r in assemble(x, a)]),
            x / "results/hill_totals.csv",
        )
    elif sys.argv[3] == "paired":
        for j in range(1, 6):
            for arm in ["A", "D0"] if j % 2 else ["D0", "A"]:
                route(gw, x, arm, str(j))
    else:
        route(gw, x, *sys.argv[3:])
