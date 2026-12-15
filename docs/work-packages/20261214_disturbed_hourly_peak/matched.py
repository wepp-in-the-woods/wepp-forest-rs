"""Separate matching total runoff across models from matching return within Rust."""

import sys
from pathlib import Path

import pandas as pd

root = Path(sys.argv[1])
days = pd.read_pickle(root / "open-days.pkl")
out = root / "peak-study"
# The prior peak study used 1% of the reference depth to compare daily volumes.
# Use Rust as the reference here. The filter only selects days for reporting.
fraction = 0.01
matched = days[
    ~days.liquid_above_precip
    & ((days.open_mm - days.runoff).abs() <= fraction * days.runoff)
].copy()
matched["higher"] = matched.open_peak > matched.rust
matched["peak_ratio"] = matched.open_peak / matched.rust
matched["open_direct_only"] = matched.saturation_mm == 0
matched.groupby("group").agg(
    n=("id", "size"),
    open_higher=("higher", "sum"),
    open_direct_only=("open_direct_only", "sum"),
    median_open_over_rust=("peak_ratio", "median"),
).to_csv(out / "matched_runoff.csv", float_format="%.12g")

timing = days[
    (days.mixed_branch == 1)
    & (days.return_mm > 0)
    & ((days.early_mm - days.return_mm).abs() <= fraction * days.return_mm)
    & ((days.late_mm - days.return_mm).abs() <= fraction * days.return_mm)
].copy()
timing["lower_peak"] = timing[["early_peak", "late_peak"]].min(axis=1)
timing["both_above"] = timing.lower_peak > timing.rust
timing["both_double"] = timing.lower_peak > 2 * timing.rust
timing.groupby("group").agg(
    n=("id", "size"),
    median_uniform_return=("peak_return", "median"),
    median_early_return=("early_peak", "median"),
    median_late_return=("late_peak", "median"),
    median_rust_peak=("rust", "median"),
    both_above_rust_peak=("both_above", "sum"),
    both_above_twice_rust_peak=("both_double", "sum"),
).to_csv(out / "matched_return.csv", float_format="%.12g")
