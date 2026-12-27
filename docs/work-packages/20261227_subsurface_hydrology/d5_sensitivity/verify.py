"""Check a completed manual replay against the recorded numerical evidence."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def check(work):
    for path in sorted(HERE.glob("*.csv")):
        other = work / path.name
        if path.name == "reproduction.csv" and not other.exists():
            continue
        if path.name.endswith("manifest.csv"):
            # Code layout, build paths and machine load can vary.
            def values(file):
                x = pd.read_csv(file)
                return x.drop(
                    columns=x.columns.intersection(
                        ["wall_s", "cpu_s", "rss_kib", "binary"]
                    )
                )

            pd.testing.assert_frame_equal(values(path), values(other), check_exact=True)
        else:
            assert path.read_bytes() == other.read_bytes(), path.name
        print("verified", path.name)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
