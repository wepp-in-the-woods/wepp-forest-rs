"""Archive R4d samples or verify and reduce them offline, including each worker."""

import csv
import gzip
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path
from statistics import median

from bench_network import R4, read, sequence, sha

HERE = Path(__file__).resolve().parent
PAIRS = {
    "hills": ("hill-A", "hill-D0"),
    "routing": ("A-frozen", "D0-compact"),
    "reader-D0": ("D0-base", "D0-compact"),
    "reader-A": ("A-base", "A-compact"),
    "soil-base": ("A-base", "D0-base"),
    "soil-compact": ("A-compact", "D0-compact"),
}


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def encode(records):
    f = io.StringIO()
    writer = csv.DictWriter(f, list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    return f.getvalue().encode()


def archive(w, dest):
    for name in ["hills.csv", "routes.csv", "annual.csv", "builds.json", "legacy.csv"]:
        shutil.copyfile(w / "results" / name, dest / name)
    workers = []
    for batch in rows(dest / "hills.csv"):
        path = w / f"hill-{batch['block']}-{batch['arm']}/workers.csv"
        assert sha(path) == batch["workers_sha"]
        workers.extend(rows(path))
    (dest / "workers.csv.gz").write_bytes(gzip.compress(encode(workers), mtime=0))


def validate_network(root, inputs, samples):
    routes = rows(root / "routes.csv")
    outputs = {}
    for (block, arm, build), r in zip(sequence(), routes, strict=True):
        assert (block, arm, build) == (int(r["block"]), r["arm"], r["build"])
        assert int(r["opens"]) == 20736
        assert inputs[arm]["pass_bytes"] == int(r["pass_bytes"])
        assert inputs[arm]["stderr_sha"] == r["stderr_sha"]
        name = arm + "-" + build
        sig = (r["output_sha"], int(r["output_bytes"]))
        assert outputs.setdefault(name, sig) == sig
        if build == "frozen":
            assert sig[0] == inputs[arm]["archive_sha"]
        samples[block, name] = (
            float(r["wall_s"]),
            float(r["user_s"]) + float(r["system_s"]),
            int(r["rss_kib"]) / 1024,
        )
    assert [int(r["index"]) for r in routes] == list(range(32))
    years = rows(root / "annual.csv")
    assert len(years) == 72
    metrics = []
    for arm in ["A", "D0", "D1"]:
        ys = [
            {k: int(v) for k, v in r.items() if k != "arm"}
            for r in years
            if r["arm"] == arm
        ]
        assert [r["year"] for r in ys] == list(range(1980, 2004))
        for r in ys:
            n, e, z = r["days"], r["events"], r["zero"]
            assert n == 864 * (365 + int(r["year"] % 4 == 0))
            assert 0 <= r["completed"] <= z <= e <= n
            assert r["dense"] == 72 * n + 7288 * e
            assert r["compact"] == 72 * n + 7280 * (e - z) + 1424 * z
        audit = next(r for r in read("audit.csv") if r["run"] == "Map-" + arm)
        metric = {
            "arm": arm,
            **{
                k: sum(y[k] for y in ys)
                for k in ("days", "events", "zero", "completed", "stored")
            },
        }
        for k in ["dense", "compact"]:
            high = max(ys, key=lambda y: y[k])
            metric[k + "_mib"] = round(high[k] / 2**20, 4)
            metric[k + "_year"] = high["year"]
        metric["pass_bytes"] = inputs[arm]["pass_bytes"]
        for k in (
            "gauge_m3",
            "kg",
            "final_bed_t",
            "max_basin_m3",
            "max_network_error_kg",
            "max_class_error_kg",
            "source_residual_kg",
            "max_recharge_error_m3",
            "max_sed_input_error_kg",
        ):
            metric[k] = audit[k]
        metrics.append(metric)
    return metrics


def validate_workers(root, inputs, samples):
    with gzip.open(root / "workers.csv.gz", "rt") as f:
        workers = list(csv.DictReader(f))
    assert len(workers) == 4 * 864
    batches = rows(root / "hills.csv")
    by_hill = {}
    pinned = {(r["arm"], int(r["hill"])): r for r in read("handoff.csv.gz")}
    log = {}
    order = [(i, a) for i in range(2) for a in (["A", "D0"] if i % 2 else ["D0", "A"])]
    for j, ((block, arm), batch) in enumerate(zip(order, batches, strict=True)):
        assert (block, arm) == (int(batch["block"]), batch["arm"])
        group = workers[j * 864 : (j + 1) * 864]
        assert hashlib.sha256(encode(group)).hexdigest() == batch["workers_sha"]
        cpu = 0
        for h, r in enumerate(group, 1):
            assert (int(r["block"]), r["arm"], int(r["hill"])) == (block, arm, h)
            ref = pinned[arm, h]
            assert all(r[k] == ref[k] for k in ["water_sha", "terminal_sha", "hbp"])
            assert ref["bytes"] == r["pass_bytes"]
            assert log.setdefault((arm, h), r["log_sha"]) == r["log_sha"]
            cost = float(r["user_s"]) + float(r["system_s"])
            cpu += cost
            if block:
                by_hill[arm, h] = (cost, float(r["wall_s"]), int(r["rss_kib"]) / 1024)
        assert int(batch["max_worker_kib"]) == max(int(r["rss_kib"]) for r in group)
        assert (
            inputs[arm]["pass_bytes"]
            == int(batch["pass_bytes"])
            == sum(int(r["pass_bytes"]) for r in group)
        )
        assert float(batch["cpu_s"]) == round(cpu, 2)
        samples[block, "hill-" + arm] = (
            float(batch["wall_s"]),
            round(cpu, 2),
            int(batch["max_worker_kib"]) / 1024,
        )
    inv = {(r["arm"], int(r["hill"])): r for r in read("activity.csv")}
    result = []
    for h in range(1, 865):
        a, d = inv["A", h], inv["D0", h]
        same = pinned["A", h]["hbp"] == pinned["D0", h]["hbp"]
        row = {
            "hill": h,
            "ofes": d["ofes"],
            "same_pass": int(same),
            "rock_m2": d["rock_m2"],
            "a_events": a["events"],
            "d_events": d["events"],
            "new_days": d["unique_days"],
        }
        for key, arm in [("a", "A"), ("d", "D0")]:
            values = by_hill[arm, h]
            row[key + "_cpu"] = round(values[0], 2)
            row[key + "_wall"] = values[1]
            row[key + "_mib"] = values[2]
            row[key + "_bytes"] = inv[arm, h]["pass_bytes"]
        row["delta_cpu"] = round(row["d_cpu"] - row["a_cpu"], 2)
        result.append(row)
    return result


def reduce_pairs(samples):
    pairs = []
    stats = []
    for name, (control, candidate) in PAIRS.items():
        count = 1 if name == "hills" else 5
        for i in range(1, count + 1):
            pair = {
                "comparison": name,
                "block": i,
                "control": control,
                "candidate": candidate,
            }
            for j, k in enumerate(["wall", "cpu", "rss"]):
                x, y = samples[i, control][j], samples[i, candidate][j]
                pair["control_" + k] = round(x, 6)
                pair["candidate_" + k] = round(y, 6)
                pair["ratio_" + k] = round(y / x, 9)
            pairs.append(pair)
        p = pairs[-count:]
        stat = {"comparison": name, "pairs": count}
        for key in list(p[0])[4:]:
            vals = [r[key] for r in p]
            stat[key] = median(vals)
            if key.startswith("ratio"):
                stat["min_" + key] = min(vals)
                stat["max_" + key] = max(vals)
        stats.append(stat)
    return pairs, stats


def calculate(root):
    builds = json.loads((root / "builds.json").read_text())
    inputs = builds["inputs"]
    manifest = {
        name: digest
        for digest, name in (
            l.split() for l in (R4 / "router.sha256").read_text().splitlines()
        )
    }
    assert builds["hashes"]["frozen"] == manifest["router"]
    old = rows(HERE.parents[1] / "20261228_groundwater/gw8/results/D2-samples.csv")
    check = next(r for r in old if r["case"] == "archive")
    for r, name in zip(rows(root / "legacy.csv"), ["base", "compact"], strict=True):
        assert r["build"] == name and builds["hashes"][name] == r["binary_sha256"]
        for key in ["deck_sha256", "output_sha256", "output_bytes"]:
            assert r[key] == check[key]
    samples = {}
    metrics = validate_network(root, inputs, samples)
    hills = validate_workers(root, inputs, samples)
    pairs, stats = reduce_pairs(samples)
    return {"cases": metrics, "per_hill": hills, "pairs": pairs, "summary": stats}


def verify(root):
    for key, data in calculate(root).items():
        assert (root / (key + ".csv")).read_bytes() == encode(data), key


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    out = HERE / "results"
    if len(sys.argv) == 2:
        archive(Path(sys.argv[1]), out)
        for key, data in calculate(out).items():
            (out / (key + ".csv")).write_bytes(encode(data))
    verify(out)
    print(
        "Verified annual counts, route samples, worker hashes, paired ratios and legacy control"
    )
