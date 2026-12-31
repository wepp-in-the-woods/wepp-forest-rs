"""Separate input bytes from calendar placement of delayed winter rain."""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def arrivals(x, days, mm_per_m3, c, e):
    changes = []
    basin = np.zeros(len(days))
    for i in range(1, 865):
        path = x / "C" / str(i)
        other = x / "E" / str(i)
        if other.is_symlink():
            assert path.samefile(other)
            continue
        cli = path / f"p{i}.cli"
        assert cli.samefile(other / cli.name)

        def read(folder):
            t = pq.read_table(
                folder / "output/interchange/H.wat.parquet",
                columns=["P", "frozwt", "Snow-Water", "Area"],
                use_threads=False,
            )
            return {k: t[k].to_numpy().reshape(len(days), -1) for k in t.column_names}

        a, b = read(path), read(other)
        np.testing.assert_array_equal(a["Area"], b["Area"])
        delta = a["P"] - b["P"]
        basin += (delta * a["Area"]).sum(axis=1) * mm_per_m3 / 1000
        affected = np.argwhere(delta != 0)
        if not len(affected):
            continue
        assert len(affected) == 2
        (k, j), (end, ofe) = affected
        assert end == k + 1 and j == ofe
        raw = cli.read_text().splitlines()
        first, second = [list(map(float, r.split())) for r in raw[15 + k : 17 + k]]
        assert pd.Timestamp(*map(int, first[2::-1])) == days[k]
        assert (
            first[8] > 0 and a["Snow-Water"][k - 1, j] == b["Snow-Water"][k - 1, j] == 0
        )
        # Both observed dates yield slot 14 in solar::winter_random_start_hour.
        assert days[k].dayofyear in [340, 365]
        hours = int(first[4] + 0.5)
        carry = first[3] * (hours - 11) / hours
        assert carry > 0
        ice = []
        for t in (a, b):
            frozen = t["frozwt"][k - 1, j]
            ice.append(frozen)
            tail = carry if frozen > 0 else 0.0
            expected = np.array([first[3] - tail, second[3] + tail], dtype=np.float32)
            np.testing.assert_array_equal(t["P"][k : k + 2, j], expected)
        assert min(ice) == 0 and max(ice) > 0
        changes.append(
            {
                "hill": i,
                "ofe": j + 1,
                "first": days[k],
                "tmin_c": first[8],
                "source_mm": first[3],
                "next_mm": second[3],
                "hours": hours,
                "tail_mm": carry,
                "C_ice_mm": ice[0],
                "E_ice_mm": ice[1],
                "C_mm": a["P"][k, j],
                "E_mm": b["P"][k, j],
                "C_next_mm": a["P"][end, j],
                "E_next_mm": b["P"][end, j],
            }
        )
    assert len(changes) == 5
    # Sum of 864 nonnegative terms for each separate basin average.
    bound = 864 * np.finfo(float).eps * (c + e + abs(basin))
    assert (abs(c - e - basin) <= bound).all()
    return pd.DataFrame(changes)
