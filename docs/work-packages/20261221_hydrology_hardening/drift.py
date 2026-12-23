"""Reduce paired columns, including the final hour, without using the model residual."""

import csv
import re
import sys
from math import fsum
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_architecture"))
import audit


def hours(path, history, week, paired):
    records = []
    matched = []
    with path.open() as stream:
        for line in stream:
            if line.startswith("PAIR "):
                left, right, rest = re.findall(r"\[([^]]+)\]", line) + [
                    line.split("]")[-1]
                ]
                old, wide = [
                    list(map(float, text.split(","))) for text in (left, right)
                ]
                sep, fc, ice, k = map(float, rest.split())
                assert sep == min(86400 * k, max(0, old[-1] - max(0, fc - ice))) / 24
            elif line.startswith("POST "):
                post = list(map(float, line.strip()[6:-1].split(",")))
            elif line.startswith("HOUR "):
                y, j, i, h = map(int, line.split()[1:5])
                if week and not (y == 11 and 66 <= j <= 72):
                    continue
                _, a, x, deep, b, c, lat, toe, tile, end = map(float, line.split()[5:])
                day = history[len(records) // 72]
                area = day[1][i - 1][0]
                assert day[0] == (y, j) and (i - 1, h - 1) == divmod(
                    len(records) % 72, 24
                )
                perc = fsum([a, x, -deep, -b])
                drain = fsum([c, -lat, -toe, -tile, -end])
                records.append(
                    [
                        area * v
                        for v in (
                            perc if h < 24 else 0,
                            perc if h == 24 else 0,
                            drain,
                            b - c,
                            deep,
                            x,
                            lat,
                            toe,
                            tile,
                        )
                    ]
                )
                if week and paired:
                    assert x == 0
                    assert abs(perc - fsum([*old, *(-v for v in post), -deep])) < 2**-52
                    matched.append(
                        (
                            area * fsum([*old, *(-v for v in wide), -sep]),
                            area * sep,
                            int(old == post and deep > 0),
                        )
                    )
    assert len(records) == 72 * len(history)
    return [*map(fsum, zip(*records)), *map(fsum, zip(*matched))]


def main(work, dest):
    with (dest / "drift.csv").open("w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            "id mode period residual_m3 scale_m3 relative weekly_misses early_m3 last_m3 drainage_error_m3 ET_debit_m3 deep_m3 supply_m3 lat_m3 return_m3 tile_m3 matched_error_m3 matched_deep_m3 unchanged".split()
        )
        for idx in (1641, 485):
            for mode in ("matched", "wide"):
                path = work / (mode + "-runs") / str(idx) / "log"
                history = list(audit.days(path, idx))
                if mode == "matched":
                    original = history
                else:
                    with (dest / f"precision-{idx}.csv").open("w") as stream:
                        writer = csv.writer(stream, lineterminator="\n")
                        writer.writerow(
                            (
                                HERE.parent
                                / "20261221_hydrology_architecture/differences.csv"
                            )
                            .read_text()
                            .splitlines()[0]
                            .split(",")
                        )
                        audit.predictions(
                            idx, mode, original, history, csv.writer(sys.stderr), writer
                        )
                for week in [True, False] if idx == 1641 else [False]:
                    group = (
                        [d for d in history if d[0][0] == 11 and 66 <= d[0][1] <= 72]
                        if week
                        else history
                    )
                    data = dict(audit.balances(group))[0]
                    misses = sum(
                        (dict(audit.balances(group[j : j + 7]))[0][2] or 0) > audit.GOAL
                        for j in range(0, len(group), 7)
                    )
                    values = hours(path, group, week, mode == "matched")
                    w.writerow(
                        [
                            idx,
                            mode,
                            "week" if week else "union",
                            *data[:3],
                            misses,
                            *values,
                            *([""] * (12 - len(values))),
                        ]
                    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
