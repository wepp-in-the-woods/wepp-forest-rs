"""Compare the reported tables, excluding measured runtime."""

import sys
from pathlib import Path

import pandas as pd

package = Path(__file__).resolve().parent
work = Path(sys.argv[1])


def data(file):
    return pd.read_csv(file).drop(columns=["elapsed", "seconds"], errors="ignore")


for file in sorted(package.glob("*.csv")):
    pd.testing.assert_frame_equal(data(file), data(work / file.name), check_exact=True)
    print(file.name, "verified")
