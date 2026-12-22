"""Project only the zero/nonzero mineral test at timed.rs:976 for report eligibility."""

import sys
from pathlib import Path

from replay import IDS, timing

root = Path(sys.argv[1])
for i in IDS:
    bits = bytearray()
    with (root / "probe" / str(i) / "log").open() as log:
        for line in log:
            if not line.startswith("MASS "):
                continue
            a = list(
                map(float, line.translate(str.maketrans("[],", "   ")).split()[1:])
            )
            day, ofe = divmod(len(bits), int(timing.CASES[i]["ofes"]))
            assert a[:2] == [day + 1, ofe + 1] and len(a) == 60
            bits.append(int(any(a[32:52])))
    assert len(bits) == sum(
        1
        for line in (root / "probe" / str(i) / "log").open()
        if line.startswith("WATER ")
    )
    print(i, len(bits), sum(bits))
    (Path(sys.argv[2]) / str(i)).write_bytes(bits)
