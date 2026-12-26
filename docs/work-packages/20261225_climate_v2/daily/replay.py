"""Manual comparisons of the complete one-year connected control."""

from pathlib import Path
import sys
import tempfile
import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compare import run, compare


def check(root, before, after):
    for distributed in [False, True]:
        for phase in ["rst", "hp"]:
            for weather in ["text", "h4", "vpd"]:
                folder = root / f"{distributed}-{phase}-{weather}"
                args = weather, phase, distributed
                control = run(folder / "before", before, *args)
                old = run(folder / "legacy", after, *args, "legacy_hrtmp")
                default = run(folder / "default", after, *args)
                new = run(folder / "explicit", after, *args, "smoothed")
                print(
                    folder.name,
                    "legacy_files",
                    compare(control, old),
                    "default_files",
                    compare(default, new),
                )
                for table, field, liquid in [
                    ("H.wat", "Snow-Water", "RM"),
                    ("chnwb", "Snow Water (mm)", "RM (mm)"),
                ]:

                    def read(path):
                        data = pq.read_table(path / "interchange" / f"{table}.parquet")
                        assert len(data) == 365
                        x, y = (data[col].to_numpy() for col in (field, liquid))
                        assert np.isfinite(x).all() and np.isfinite(y).all()
                        return x, y.sum(dtype=float)

                    x, old_rm = read(old)
                    y, new_rm = read(new)
                    day = np.argmax(abs(x - y))
                    assert x[day] != y[day]
                    print(
                        table,
                        "day",
                        day + 1,
                        "SWE_mm",
                        x[day],
                        y[day],
                        "max_abs_mm",
                        abs(x[day] - y[day]),
                        "annual_RM_mm",
                        old_rm,
                        new_rm,
                    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        check(Path(folder), Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
