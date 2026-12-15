"""Sensitivity only. Extend the range to cover coarse-bed examples in WEPPpy."""

from route import grid

for k, pa in grid():
    if (k, pa) != (1, 19):
        print(f"{k},{pa}")
for pa in (70, 100, 130, 170):
    for k in (0.1, 0.25, 0.5, 1, 2):
        print(f"{k},{pa}")
