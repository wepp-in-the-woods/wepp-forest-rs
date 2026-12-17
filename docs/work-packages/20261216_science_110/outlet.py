"""Reconstruct physical 600 s volumes from the 145 accepted outlet ordinates."""
from pathlib import Path
import csv
import sys

import numpy as np

from network import check


def audit(path, reported):
    expected = check(reported)
    stamps, traces = [], []
    for line in Path(path).open():
        if line.startswith("ENDPOINT "):
            _, year, day, element, *rates = line.split()
            assert int(element) == 1909 and len(rates) == 145
            stamps.append((int(element), int(year), int(day)))
            traces.append(rates)
    assert stamps == sorted(k for k in expected if k[0] == 1909)
    # Parse Rust f32 display strings back to binary32, then integrate in binary64.
    q = np.asarray(traces, dtype=np.float32).astype(np.float64)
    assert np.isfinite(q).all() and np.all(q >= 0)
    np.testing.assert_array_equal(q[:-1, -1], q[1:, 0])
    volume = 300 * (q[:, :-1] + q[:, 1:])
    daily = volume.sum(axis=1)
    np.testing.assert_array_equal(q.max(axis=1), [expected[k]["peak_runoff"] for k in stamps])
    np.testing.assert_array_equal(daily.astype(np.float32),
                                  [expected[k]["runoff_volume"] for k in stamps])
    assert np.all(daily > 0)
    wet = volume > 0
    span = 144 - wet.argmax(axis=1) - wet[:, ::-1].argmax(axis=1)
    for width in (1, 2):
        window = np.lib.stride_tricks.sliding_window_view(volume, width, axis=1).sum(axis=2)
        shares = window / daily[:, None]
        i, j = np.unravel_index(shares.argmax(), shares.shape)
        print(path, width, "intervals", "maximum", shares[i, j], stamps[i],
              "start seconds", j * 600, "complete days", (span <= width).sum())
    i = stamps.index((1909, 1990, 50))
    print("1990/050", "daily", daily[i], "first two", volume[i, :2],
          "largest", volume[i].max(), "mean", daily[i] / 86400)
    return volume[i]


if __name__ == "__main__":
    parent = audit(*sys.argv[1:3])
    candidate = audit(*sys.argv[3:5])
    with Path(__file__).with_name("outlet.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["year", "julian", "end_s", "parent_m3", "candidate_m3"])
        for i, (old, new) in enumerate(zip(parent, candidate, strict=True), 1):
            writer.writerow([1990, 50, i * 600, old, new])
