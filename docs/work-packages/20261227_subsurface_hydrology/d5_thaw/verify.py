"""Verify the recorded values independently of build location and runtime."""

import sys
from pathlib import Path

import pandas as pd


def verify(work):
    here = Path(__file__).resolve().parent
    for file in sorted(here.glob("*.csv")):
        other = work / file.name
        if file.name in ("manifest.csv", "watch_manifest.csv"):

            def values(path):
                return pd.read_csv(path).drop(
                    columns=["binary", "cpu_s", "wall_s", "rss_kib"]
                )

            pd.testing.assert_frame_equal(values(file), values(other), check_exact=True)
        else:
            assert file.read_bytes() == other.read_bytes(), file.name
        print("verified", file.name)


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
