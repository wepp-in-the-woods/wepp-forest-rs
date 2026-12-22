"""Pair the optimized and original station calculations, then check every consumer."""

import hashlib
import re
import sys
from pathlib import Path

from station import S5

# isort: split
from consumers import IDS, products, read, save


def audit(path):
    digest = hashlib.sha256()
    counts = []
    with path.open("rb") as log:
        for line in log:
            if line.startswith(b"SHORT "):
                counts.extend(map(int, re.findall(rb"\d+", line)))
            elif not line.startswith((b"distributed=", b"WEPP-WQ stock daily kg")):
                digest.update(line)
    return digest.hexdigest(), counts


def check(root, prior, s5):
    for name in ("consumers", "products", "chemistry", "timing_fields", "friction"):
        assert (root / (name + ".csv")).read_bytes() == (
            S5 / (name + ".csv")
        ).read_bytes()
    rows = []
    for r in read(root / "consumers.csv"):
        i = r["id"]
        ref = prior / i
        controls = root / "controls" / i
        assert products(controls) == products(ref)
        sha, counters = audit(controls / "log")
        assert sha == audit(ref / "log")[0], i
        probe = root / "probe/check" / i
        clean = root / "clean/check" / i
        assert products(clean) == products(probe) == products(s5 / "clean/check" / i)
        full, counts = audit(probe / "log")
        assert full == audit(s5 / "probe/check" / i / "log")[0], i
        a, b, c = counts
        assert counters[0] >= a and counters[1] >= b and counters[2] == 0
        rows.append(
            {
                "id": i,
                "solves": r["solves"],
                "segments": a,
                "stations": b,
                "upper_widths": c,
                "files": r["files"],
                "s4_segments": counters[0],
                "s4_stations": counters[1],
                "s4_trace": sha,
                "s5_trace": full,
            }
        )
    assert {int(r["id"]) for r in rows} == set(IDS)
    save(root / "matches.csv", rows)
    print({k: sum(int(r[k]) for r in rows) for k in list(rows[0])[1:8]})


def speed(root):
    rows = []
    baseline = read(S5 / "scores.csv")
    scores = read(root / "scores.csv")
    for before, after in zip(baseline, scores, strict=True):
        assert before["id"] == after["id"]
        factor = float(after["paired"])
        rows.append(
            {
                "id": after["id"],
                "s5_s": before["coupled_s"],
                "s6_s": after["coupled_s"],
                "saved_pct": 100
                * (1 - float(after["coupled_s"]) / float(before["coupled_s"])),
                "s5_pair": before["paired"],
                "s6_pair": factor,
                "margin_s": 8 * float(after["native_s"]) - float(after["coupled_s"]),
                "pass8": int(factor <= 8),
            }
        )
    save(root / "cost.csv", rows)
    groups = read(root / "groups.csv")
    assert groups[0]["group"] == "development"
    print(
        "PASS"
        if float(groups[0]["median"]) <= 2 and all(r["pass8"] for r in rows)
        else "HOLD"
    )
    for i in IDS:
        for rep in range(4):
            assert products(root / "runs" / str(i) / str(rep) / "coupled") == products(
                root / "clean/check" / str(i)
            )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1])
    if len(sys.argv) == 4:
        check(root, Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        speed(root)
