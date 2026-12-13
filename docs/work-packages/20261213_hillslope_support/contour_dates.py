"""Reproduce the inactive-row routing check with the archived P2 decks."""
import argparse
import csv
from pathlib import Path

from replay import REPO, ROOT, compare, execute

CASES = {
    "dated": "contour-dated",
    "grade": "contour-dated",
    "unassigned": "contour-dated",
    "legacy": "contour-control",
    "ridge": "ridge",
    "control": "control",
}


def prepare(case, deck):
    if case not in ("grade", "unassigned"):
        return
    man = deck.with_suffix(".man")
    old, new = {
        "grade": ("0.00500 0.10000 20.00000", "0.02000 0.10000 20.00000"),
        "unassigned": ("1  # contour scenario", "0  # contour scenario"),
    }[case]
    data = man.read_text()
    assert data.count(old) == 1
    man.write_text(data.replace(old, new))


def runoff(folder, model):
    if model == "forest":
        path = folder / model / "output/H2.wat.dat"
        rows = [line.split() for line in path.read_text().splitlines()]
        values = {int(v[1]): float(v[5]) for v in rows if v and v[0] == "1" and v[2] == "1"}
    else:
        with (folder / model / "daily.csv").open() as f:
            values = {int(r["julian_day"]): float(r["runoff_mm"]) for r in csv.DictReader(f)
                      if r["ofe"] == r["simulation_year"] == "1"}
    assert sorted(values) == list(range(1, 366))
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    args = parser.parse_args()
    args.work.mkdir(parents=True)
    with (ROOT / "inventory.csv").open() as f:
        inv = {r["run"]: r for r in csv.DictReader(f)}
    rust = REPO / "target/release/wepp-forest-rs"
    with (args.work / "management.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("case rust_day8_mm forest_day8_mm rows ofe year day rust_mm forest_mm max_abs_mm rust_sum_mm forest_sum_mm".split())
        for case, base in CASES.items():
            folder = args.work / case
            row = inv[f"management/release_audit/{base}/p2.run"]
            for model, binary in [("forest", args.forest.resolve()), ("rust", rust)]:
                # The Rust input contract rejects conset=0 with a declared row.
                if case == "unassigned" and model == "rust":
                    continue
                status = execute(folder / model, row, binary, "", model == "forest",
                                 prepare=lambda deck: prepare(case, deck))
                if status != "ok":
                    raise RuntimeError(f"{case} {model}: {status}")
            native = runoff(folder, "forest")[8]
            if case == "unassigned":
                writer.writerow([case, "", native, *([""] * 9)])
            else:
                writer.writerow([case, runoff(folder, "rust")[8], native, *compare(folder, row)])
    for model in ("rust", "forest"):
        base = runoff(args.work / "dated", model)
        grade = runoff(args.work / "grade", model)
        for day in range(1, 60):
            if base[day] != grade[day]:
                raise SystemExit(f"{model} inactive row changes day {day} runoff "
                                 f"from {base[day]} to {grade[day]} mm")


if __name__ == "__main__":
    main()
