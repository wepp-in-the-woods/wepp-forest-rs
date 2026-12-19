"""Outside timed runs, compare manifests, check physical dates and summarize samples."""

import csv
import json
import sys
import tomllib
from datetime import date
from hashlib import sha256
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from bench import digest


def read(p):
    return json.loads(p.read_text())


def dates(folder, hashes):
    out = folder / "output/interchange"
    receipt = read(out / "H.reporting.json")
    g = receipt["generation"]
    assert (
        sha256(json.dumps(g, separators=(",", ":")).encode()).hexdigest()
        == receipt["digest"]
    )
    for name, sha in g["sha256"].items():
        assert hashes["interchange/" + name] == sha
    hills = g["hills"]
    assert [h["id"] for h in hills] == list(range(1, len(hills) + 1))
    lengths = []
    passes = set()
    for h in hills:
        cfg = tomllib.loads((folder / f"runs/p{h['id']}.run.toml").read_text())
        if "pass" in cfg["outputs"]:
            passes.add(cfg["outputs"]["pass"])
        assert h["days"] == date(cfg["years"], 12, 31).toordinal() and h["ofes"] == 1
        lengths.append(h["days"])
    assert {p for p in hashes if not p.startswith("interchange/")} == passes
    assert len(hashes) == len(passes) + 10
    ends = np.cumsum(lengths)
    starts = np.r_[0, ends[:-1]]
    calendar = np.arange("0001-01-01", "1001-01-01", dtype="datetime64[D]")
    y = calendar.astype("datetime64[Y]")
    m = calendar.astype("datetime64[M]")
    lookup = {
        "year": y.astype(int) + 1970,
        "month": m.astype(int) % 12 + 1,
        "day_of_month": (calendar - m).astype(int) + 1,
        "julian": (calendar - y).astype(int) + 1,
    }
    for table in ["pass", "wat", "soil", "peak"]:
        file = pq.ParquetFile(out / f"H.{table}.parquet")
        cols = [k for k in lookup if k in file.schema_arrow.names]
        offset = 0
        for b in file.iter_batches(columns=["wepp_id", "sim_day_index", *cols]):
            index = np.arange(offset, offset + len(b))
            ids = np.searchsorted(ends, index, side="right")
            day = index - starts[ids]
            assert np.array_equal(b.column("wepp_id").to_numpy(), ids + 1)
            assert np.array_equal(b.column("sim_day_index").to_numpy(), day + 1)
            for k in cols:
                assert np.array_equal(b.column(k).to_numpy(), lookup[k][day])
            offset += len(b)
        assert offset == ends[-1]
    print(
        "verified",
        folder.name,
        digest(folder / "outputs.json"),
        len(hashes),
        offset,
        "last",
        calendar[max(lengths) - 1],
        flush=True,
    )
    return offset


def progress(folder):
    times = folder / "times"
    if not times.exists():
        return
    days = {}
    rows = {}
    active = set()
    markers = set()
    with times.open() as stamps, (folder / "stdout").open() as stream:
        for stamp, line in zip(stamps, stream, strict=True):
            t = float(stamp)
            item = json.loads(line)
            i = item.get("id")
            event = item["event"]
            if event == "start":
                active.add(i)
                if i == 17:
                    print("reassignment", t, len(active))
            if event == "simulation":
                days[i] = item["days"]
                if i == 1:
                    for n in [4096, 16384, 100000, 200000, 300000, 350000]:
                        if n not in markers and days[i] >= n:
                            markers.add(n)
                            others = [days.get(j, 0) for j in range(2, 17)]
                            print(
                                folder.name,
                                "at",
                                round(t, 3),
                                days[i],
                                min(others),
                                max(others),
                                sum(days.values()),
                                round(sum(days.values()) / t, 1),
                            )
            if event == "consolidate":
                rows[i] = item["rows"]
            if event == "terminal":
                active.remove(i)
                if i == 1:
                    print("first terminal", t, days)
    assert event == "summary" and item["published"] and not active
    print("final days", days, "observations", sum(rows.values()))


def main(w, csvfile):
    groups = {}
    results = []
    for manifest in sorted(w.glob("*/outputs.json")):
        folder = manifest.parent
        meta = read(folder / "time.json")
        key = digest(folder / "inputs.json")
        if key not in groups:
            count = dates(folder, read(manifest))
            groups[key] = manifest, count
        expected, ndays = groups[key]
        if (folder / "readback").is_file():
            records = (folder / "readback").read_text().splitlines()
            assert len(records) == len(read(manifest)) - 10
            for line in records:
                i, version, planes, years, slots = line.split()
                assert (
                    version == "2.2"
                    and planes == "1"
                    and int(slots) == 366 * int(years)
                )
                assert (
                    int(years)
                    == tomllib.loads((folder / f"runs/p{i}.run.toml").read_text())[
                        "years"
                    ]
                )
        assert manifest.read_bytes() == expected.read_bytes(), (folder, expected)
        samples = [
            json.loads(line) for line in (folder / "samples").read_text().splitlines()
        ]
        wall = meta["wall"]
        # Older captures used cumulative child rusage. Refuse to display
        # impossible CPU figures from an interpreter that inherited children.
        valid = meta["cores"] <= len(meta["affinity"])
        cmd = meta["command"]
        result = {
            "trial": folder.name,
            "binary": Path(cmd[0]).name,
            "threads": cmd[cmd.index("--threads") + 1],
            "affinity": f"{min(meta['affinity'])}-{max(meta['affinity'])}",
            "load_1min": round(meta["load"][0], 2),
            "progress": int("--progress-json" in cmd),
            "hill_days": ndays,
            "wall_s": round(wall, 3),
            "user_s": round(meta["user"], 3) if valid else "",
            "system_s": round(meta["system"], 3) if valid else "",
            "cores": round(meta["cores"], 3) if valid else "",
            "hill_days_s": round(ndays / wall),
            "rss_KiB": meta["rss"] if valid else "",
            "sampled_output_peak_B": max((s[3] for s in samples), default=""),
            "sampled_spill_peak_B": max((s[4] for s in samples), default=""),
            "published_B": meta["published"],
            "paths": len(read(manifest)),
            "inventory_sha256": digest(manifest),
        }
        print(*result.values())
        results.append(result)
        progress(folder)
    with Path(csvfile).open("w") as dest:
        writer = csv.DictWriter(dest, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
