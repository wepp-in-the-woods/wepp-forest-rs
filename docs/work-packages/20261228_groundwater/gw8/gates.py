"""Collect comparison statistics without pooling paths, decks or warm-ups."""

import csv
import json
import statistics as st
import sys
from pathlib import Path


GW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GW / "gw7a"))
import verify
from bench import fingerprint


def summarize(dest, deck, folder, old=None):
    bench = folder / "bench"
    rows = list(csv.DictReader((bench / "samples.csv").read_text().splitlines()))
    assert len(rows) == 24
    partial = []
    for name, path in (
        [("archive", "legacy"), ("paired", "recharge")]
        if deck == "D2"
        else [("legacy", "legacy"), ("recharge", "recharge")]
    ):
        selected = [r for r in rows if r.get("case", r.get("path")) == name]
        times = {}
        hashes = {}
        for item in selected:
            role = item.get("model", item.get("role"))
            key = role, int(item["repeat"])
            location = bench / f"{name}-{role}-{key[1]}" / "output"
            item["output_sha256"] = item.get("output_sha256") or fingerprint(location)
            assert item["output_sha256"] == hashes.setdefault(
                role, item["output_sha256"]
            )
            times[key] = item
        if path == "legacy":
            assert hashes["candidate"] == hashes["baseline"]
        elif deck == "D2":
            result = verify.audit(
                "D2",
                bench / "paired-candidate-2/output",
                old / "bench/paired-candidate-2/output",
                400,
            )
            (dest / "D2-audit.json").write_text(
                json.dumps(result, indent=2, default=float) + "\n"
            )
        else:
            assert hashes["candidate"] == fingerprint(folder / "f100/output")
        trials = range(2, 7)

        def values(role):
            return [times[role, i] for i in trials]

        def median(role, k):
            return st.median(float(r[k]) for r in values(role))

        ratios = [
            float(times["candidate", i]["wall_s"])
            / float(times["baseline", i]["wall_s"])
            for i in trials
        ]
        record = dict(deck=deck, path=path, ratio=st.median(ratios), worst=max(ratios))
        record.update(
            {f"ratio_{i}": ratio for i, ratio in zip(trials, ratios, strict=True)}
        )
        for role in ("baseline", "candidate"):
            record[role + "_s"] = median(role, "wall_s")
            record[role + "_cpu"] = st.median(
                float(r["user_s"]) + float(r["system_s"]) for r in values(role)
            )
            record[role + "_peak_kib"] = max(int(r["peak_kib"]) for r in values(role))
            record[role + "_output_bytes"] = int(values(role)[0]["output_bytes"])
            if deck == "D2":
                directory = (
                    (folder / "output" if role == "candidate" else folder / "paired")
                    if path == "recharge"
                    else Path(sys.argv[2]) / "scale/output"
                )
                files = list(directory.glob("H*.hbp"))
                assert len(files) == 1000
                record[role + "_pass_bytes"] = sum(p.stat().st_size for p in files)
            else:
                record[role + "_pass_bytes"] = int(values(role)[0]["pass_bytes"])
        partial.append(record)
    save(dest / (deck + "-samples.csv"), rows)
    return partial


def save(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    x, control, gw6, dest = map(Path, sys.argv[1:5])
    dest.mkdir(exist_ok=True)
    rows = summarize(dest, "D2", x / "d2", gw6)
    for case in sys.argv[5:]:
        rows += summarize(dest, case, x / "full" / case)
    save(dest / "runtime.csv", rows)
    assert all(r["ratio"] <= 1.05 for r in rows)
