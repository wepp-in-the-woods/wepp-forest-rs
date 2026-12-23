"""Check the frozen controls and summarize the exact matches in each OFE-day."""

import csv
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_profile"))
from scores import REFERENCE, products, read
from timing import digest

FIELDS = [
    "ofe",
    "day",
    "kept",
    "visits",
    "wet",
    "adjacent",
    "distinct_inputs",
    "distinct_shears",
    "shear_floor",
    "active_classes",
    "covered",
    "sandy",
    "adjacent_q",
    "adjacent_width",
    "adjacent_slope",
    "adjacent_inputs",
    "adjacent_shear",
    "adjacent_floor",
    "previous_inputs",
    "previous_shear",
    "step_inputs",
    "step_shear",
]
DECKS = ("1143", "485", "459")


def summarize(log, idx):
    refs = {int(r["ofe"]): r for r in read(REFERENCE / "steps.csv") if r["id"] == idx}
    counts = {i: Counter() for i in refs}
    for line in log:
        if not line.startswith("REUSE "):
            continue
        values = line[6:].translate(str.maketrans("", "", "[],")).split()
        row = dict(zip(FIELDS, map(int, values), strict=True))
        ofe = row.pop("ofe")
        history = counts[ofe]
        assert row.pop("day") == history["days"] + 1
        assert row["visits"] == row["kept"] * int(refs[ofe]["cells"])
        wet = row["wet"]
        assert row["adjacent"] <= wet <= row["visits"]
        assert row["active_classes"] <= 5 * wet
        assert row["adjacent_inputs"] <= row["adjacent_shear"] <= row["adjacent"]
        for kind, distinct in (
            ("inputs", "distinct_inputs"),
            ("shear", "distinct_shears"),
        ):
            assert (
                row["adjacent_" + kind]
                <= row["previous_" + kind]
                <= wet - row[distinct]
            )
            assert row["step_" + kind] <= wet - row[distinct]
        row["days"] = 1
        row["wet_days"] = int(wet > 0)
        row["cover_powers"] = wet * row["covered"]
        row["fixed_cover_powers"] = row["wet_days"] * row["covered"]
        history.update(row)
    for i, history in counts.items():
        for name in ("days", "kept"):
            assert history[name] == int(refs[i][name]), (idx, i, name)
    counts["all"] = Counter()
    for i in refs:
        counts["all"].update(counts[i])
    return [{"id": idx, "ofe": i, **c} for i, c in counts.items()]


def diagnostics(lines):
    return [line for line in lines if line.startswith(("balance=", "hill="))]


def write(path, rows):
    with path.open("w") as stream:
        out = csv.DictWriter(stream, rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main(root):
    controls = read(REFERENCE / "products.csv")
    checks, counts, times, binaries = {}, [], [], {}
    for mode in ("base", "count", "fixed", "fixed2", "base2"):
        run = root / mode
        binary = digest(run / "model")
        assert binaries.setdefault(mode.removesuffix("2"), binary) == binary
        rows = read(run / "challenge.csv")
        assert tuple(r["id"] for r in rows) == DECKS
        for row in rows:
            idx = row["id"]
            assert row["exit"] == "0" and row["complete"] == "True"
            assert row["sha256"] == binary
            dest = run / "challenge" / idx
            assert products(dest) == {
                r["path"]: r["sha256"] for r in controls if r["id"] == idx
            }
            log = (dest / "log").read_text().splitlines()
            state = diagnostics(log)
            assert state and checks.setdefault(idx, state) == state
            if mode == "count":
                counts.extend(summarize(log, idx))
            else:
                times.append({"build": mode, **row})
    assert len({r["cpu"] for r in times}) == 1
    write(root / "reuse.csv", counts)
    write(root / "timing.csv", times)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
