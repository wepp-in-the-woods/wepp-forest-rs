"""Compare storage at the IRS gate with the upstream values consumed by GRNA."""
from pathlib import Path
import sys


def inspect(log):
    print(log)
    before = {}
    last_call = {}
    stale = []
    target = (2025, 352)
    reads = []
    with log.open() as stream:
        for line in stream:
            fields = line.split()
            if not fields:
                continue
            tag = fields[0]
            if tag == "PRE":
                year, day, ofe = map(int, fields[1:4])
                date = year, day
                intensity, conductivity = map(float, fields[4:6])
                before[date, ofe] = tuple(map(float, fields[6:]))
                if intensity > conductivity:
                    last_call[ofe] = date
            elif tag == "READ":
                receiver, source = map(int, fields[1:3])
                assert receiver == ofe
                actual = tuple(map(float, fields[3:]))
                expected = before[date, source]
                record = (date, receiver, source, last_call.get(source), expected, actual)
                if actual != expected:
                    stale.append(record)
                if date == target:
                    reads.append(record)
            elif tag in ("CAP", "QI", "OUT") and date == target:
                print(line.strip())
    print("Mismatched upstream reads", len(stale))
    if stale:
        print("First mismatch", stale[0])
    for record in reads:
        print("Storm read", record)
    assert len(reads) == 4
    return [r for r in stale if r[0] == target]


if __name__ == "__main__":
    work = Path(sys.argv[1])
    obs = inspect(work / "obs/1328/forest/log")
    control = inspect(work / "control/1328/forest/log")
    assert {r[2] for r in obs} == {1, 2, 3, 4}
    assert not control
