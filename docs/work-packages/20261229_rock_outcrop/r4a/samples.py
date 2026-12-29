"""Categorize exclusive user-space instruction samples. Do not attribute callees by guesswork."""

import collections
import subprocess
import sys
from pathlib import Path

import pandas as pd
from freeze import ARMS, rows
from route import fingerprint


def group(name):
    if "parsers::hbp" in name:
        return "HBP parser"
    if "pass_store" in name:
        return "Pass store"
    if "miniz_oxide" in name or "adler32" in name or "flate2::" in name:
        return "Inflate and Adler"
    if "sha2::" in name or "crc32" in name:
        return "Hashes and CRC"
    if "memmove" in name or "memcpy" in name or "memset" in name:
        return "Memory copy and fill"
    if (
        any(
            k in name
            for k in ("malloc", "_free", "_alloc", "calloc", "realloc", "_dealloc")
        )
        or name == "free"
    ):
        return "Allocator"
    if "::channel" in name or "rs7channel" in name:
        return "Channel routines"
    if "parquet::" in name or "arrow_" in name:
        return "Parquet and Arrow"
    return "Other and shared"


def summarize(root, out):
    network = []
    groups = []
    counts = []
    for a in ARMS:
        dst = root / ("route-" + a)
        digest = fingerprint(dst / "output")
        assert {digest} == {
            r["output_sha"] for r in rows("network_cost.csv") if r["arm"] == a
        }
        first, *rest = (dst / "stats").read_text().splitlines()
        wall, user, system, rss = map(float, first.split(","))
        io = {r.split(":")[0]: int(r.split(":")[1]) for r in rest}
        network.append(
            [
                a,
                wall,
                user,
                system,
                int(rss),
                io["syscr"],
                io["rchar"],
                io["read_bytes"],
                sum(
                    p.stat().st_size for p in (dst / "output").rglob("*") if p.is_file()
                ),
                digest,
            ]
        )
        symbols = collections.Counter()
        with subprocess.Popen(
            ["perf", "script", "-i", dst / "perf.data", "-F", "comm,ip,sym"],
            stdout=subprocess.PIPE,
            text=True,
        ) as proc:
            for line in proc.stdout:
                fields = line.strip().split(None, 2)
                if fields and fields[0] == "wepp_forest_rs_":
                    symbols[fields[2] if len(fields) > 2 else "unknown"] += 1
        assert proc.returncode == 0 and sum(symbols.values()) > 0
        total = sum(symbols.values())
        categorized = collections.Counter()
        for name, number in symbols.most_common():
            categorized[group(name)] += number
            if number >= total / 1000:
                counts.append([a, group(name), name, number])
        for key, num in categorized.items():
            groups.append([a, key, num, num / total * 100, user * num / total])
    for file, table, fields in [
        (
            "network",
            network,
            "arm wall_s user_s system_s peak_kib read_calls logical_bytes disk_bytes output_bytes output_sha",
        ),
        ("samples", groups, "arm category samples percent estimated_user_s"),
        ("symbols", counts, "arm category symbol samples"),
    ]:
        df = pd.DataFrame(table, columns=fields.split())
        df.to_csv(out / (file + ".csv"), index=False, float_format="%.10g")
        if file == "samples":
            print(df.pivot(index="category", columns="arm", values="estimated_user_s"))


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
