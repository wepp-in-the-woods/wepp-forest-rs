"""Separate dry, ponded, first, wetting and continuing sediment visits."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from measure import HERE, build, change, compare, execute


def edits(file):
    wave = file.parents[1] / "wave.rs"
    change(
        wave, "pub(super) struct Strip {", "pub(super) struct Strip {pub loss:usize,"
    )
    change(
        wave,
        "*strip = Strip {",
        "*strip = Strip { loss:usize::from(f.reinfiltration>0.)+2*usize::from(f.capture>0.),",
    )
    assert file.read_text().count("water: Strip {") == 2
    file.write_text(
        file.read_text().replace("water: Strip {", "water: Strip { loss:0,")
    )

    with file.open("a") as f:
        f.write("\n" + (HERE / "fieldwork.rs").read_text())
    change(
        file,
        "self.hourly_kg = [0.; 24];",
        "LEDGER.with_borrow_mut(|l|*l=Ledger{last:vec![None;cells],..Default::default()});self.hourly_kg = [0.; 24];",
    )
    change(
        file,
        "let out = physics\n                .cell(",
        "LEDGER.with_borrow_mut(|l|{l.index=i;l.step=(step.start,step.end);});let out = physics\n                .cell(",
    )
    change(
        file,
        "add(&mut budget.deposited, settled);",
        "record(water,q,total(available),capacity,total(settled),total(detached),dt);add(&mut budget.deposited, settled);",
    )
    change(
        file,
        "self.hourly_kg[h] = total(hour.exported);",
        "if h==23{emit(source);} self.hourly_kg[h] = total(hour.exported);",
    )


def examine(root, dest):
    def run(i):
        base = root / "hist" / str(i)
        for mode in ["fixed", "loss"]:
            if not (base / mode).exists():
                assert execute(root, base / mode, i, mode)[-1]
        compare(base / "fixed", base / "loss")
        groups = {}
        with (base / "loss/log").open() as log:
            for line in log:
                if line.startswith("VISIT "):
                    _, ofe, day, mode, *items = line.split()
                    y = [int(v) if k < 3 else float(v) for k, v in enumerate(items)]
                    g = groups.setdefault((ofe, mode), [0] * 12)
                    for j in range(6):
                        g[j] += y[j]
                    if y[6] > g[6]:
                        g[6:] = [y[6], int(day), *y[7:]]
        assert groups
        return [[i, *k, *v] for k, v in sorted(groups.items())]

    with ThreadPoolExecutor(4) as pool, (dest / "histories.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "deck",
                "ofe",
                "mode",
                "visits",
                "with_mass",
                "deposits",
                "bed_kg",
                "detached_kg",
                "bed_positive_capacity_kg",
                "max_deposit_kg",
                "day",
                "start_s",
                "q_m3_s",
                "strip",
                "dt_s",
            ]
        )
        for group in pool.map(run, [1641, 925, 1617, 1660]):
            w.writerows(group)


if __name__ == "__main__":
    root, dest = map(Path, sys.argv[1:])
    if not (root / "loss").exists():
        build(root, "loss")
    examine(root, dest)
