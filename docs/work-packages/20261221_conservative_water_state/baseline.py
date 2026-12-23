"""Recheck frozen matched-column observations against H02, from day one."""

import csv
import sys
import re
from pathlib import Path

H08 = Path(__file__).resolve().parent.parent / "20261221_hydrology_hardening"
sys.path.insert(0, str(H08))
from drift import audit, hours


def check(root, idx):
    path = root / "matched-runs" / str(idx) / "log"
    history = list(audit.days(path, idx))
    for r in csv.DictReader((H08 / "drift.csv").read_text().splitlines()):
        if r["mode"] != "matched" or int(r["id"]) != idx:
            continue
        week = r["period"] == "week"
        group = [d for d in history if not week or (11, 66) <= d[0] <= (11, 72)]
        misses = sum(
            (dict(audit.balances(group[j : j + 7]))[0][2] or 0) > audit.GOAL
            for j in range(0, len(group), 7)
        )
        values = [
            *dict(audit.balances(group))[0][:3],
            misses,
            *hours(path, group, week, True),
        ]
        assert values == [float(x) for x in list(r.values())[3:] if x], values
        if week:
            unchanged = []
            with path.open() as source:
                for line in source:
                    if line.startswith("PAIR "):
                        before = re.search(r"\[.*?\]", line)[0]
                    elif line.startswith("POST "):
                        post = line[5:].strip()
                    elif line.startswith("HOUR 11 "):
                        fields = line.split()
                        if (
                            66 <= int(fields[2]) <= 72
                            and float(fields[8]) > 0
                            and before == post
                        ):
                            unchanged.append(
                                (int(fields[2]), int(fields[3]), int(fields[4]))
                            )
            assert unchanged == [(j, 2, h) for j in range(66, 73) for h in range(1, 25)]
        print(idx, r["period"], *values, flush=True)


if __name__ == "__main__":
    for idx in sys.argv[2:] or [1641, 485]:
        check(Path(sys.argv[1]), int(idx))
