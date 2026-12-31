"""Read Dobre et al.'s archived Blackwood inputs and passes, with no model execution."""

import hashlib
import re
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATES = pd.date_range("1990-01-01", "2019-12-31")
FIELDS = ["surface", "lateral", "base"]


def historical(path):
    with path.open("rb") as f:
        assert (
            hashlib.file_digest(f, "md5").hexdigest()
            == "6212b8a820946c2e880f39f0287812b3"
        )
    flows = np.zeros((len(DATES), 3))
    calendar = list(zip(DATES.year, DATES.day_of_year))
    area = 0
    groups = Counter()
    with ZipFile(path) as z:
        coeff = z.read("wepp/runs/gwcoeff.txt").strip().splitlines()
        assert [float(x.split()[0]) for x in coeff] == [100, 0.04, 0, 1.001]
        for i in range(1, 682):
            soil = z.read(f"wepp/runs/p{i}.sol").decode()
            lines = soil.strip().splitlines()
            mapped = re.search(r"^# +ksat: +(\S+)", soil, re.MULTILINE)[1]
            k = float(lines[-1].split()[2])
            expected = (
                float(mapped) * 3.6 if mapped != "-" else float(lines[-2].split()[2])
            )
            np.testing.assert_allclose(k, expected, rtol=0, atol=5e-6)
            groups[mapped != "-", k] += 1
            lines = z.read(f"wepp/output/H{i}.pass.dat").splitlines()
            assert lines[1].split() == [b"30", b"1990"]
            area += float(lines[2])
            days = iter(lines[5:])
            for j, raw in enumerate(days):
                s = raw.replace(b"NO EVENT", b"NOEVENT").split()
                assert (int(s[1]), int(s[2])) == calendar[j]
                if s[0] == b"EVENT":
                    more = next(days).split()
                    q, l, b = s[7], s[9], more[-2]
                elif s[0] == b"SUBEVENT":
                    q, l, b = 0, s[4], s[7]
                else:
                    assert s[0] == b"NOEVENT"
                    q, l, b = 0, 0, s[3]
                flows[j, 0] += float(q)
                flows[j, 1] += float(l)
                flows[j, 2] += float(b)
            assert j + 1 == len(DATES)
    assert sum(n for (mapped, k), n in groups.items() if mapped) == 528
    print(area, groups, flush=True)
    return area, pd.DataFrame(flows * 1000 / area, columns=FIELDS, index=DATES)


def compare(root, path):
    area, archive = historical(path)
    data = {"Dobre archive": archive}
    for key, folder in [("D25", "D25"), ("Rule", "blackwood")]:
        data[key] = pd.read_parquet(root / "checks" / folder / "land.parquet")[
            FIELDS
        ].loc[DATES]
    out = []
    for end in ["2014-09-30", "2019-12-31"]:
        for label, x in data.items():
            y = x.loc[:end]
            total = y.sum()
            out.append(
                dict(
                    model=label,
                    area_m2=area if label == "Dobre archive" else 26579114.487,
                    start="1990-01-01",
                    end=end,
                    days=len(y),
                    **(total * 365.25 / len(y)).to_dict(),
                    delivery=total.sum() * 365.25 / len(y),
                    base_pct=100 * total.base / total.sum(),
                )
            )
    d = HERE / "blackwood"
    d.mkdir(exist_ok=True)
    pd.DataFrame(out).to_csv(d / "archive.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    compare(Path(sys.argv[1]), Path(sys.argv[2]))
