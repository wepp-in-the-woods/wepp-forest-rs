#!/usr/bin/env bash
# One-channel sensitivity using the repository example and a single frozen pass.
set -euo pipefail
t=$(realpath "$1")
deck="$PWD/examples/run-files/pw0.slp"
mkdir "$t/small"
git archive HEAD examples/run-files examples/delicate-game tests/fixtures/channel-runon | tar x -C "$t/small"
cd "$t/small/examples/run-files"
"$t/candidate" hillslopes output p1.run.toml
sed -i '/^\[outputs\]/a outlet_timing = true' pw0.run.toml
for grade in 0.0000005 0.0001; do
    sed "s/0\.03/$grade/g" "$deck" > pw0.slp
    for bin in parent candidate; do
        "$t/$bin" watershed pw0.run.toml "$bin-$grade" --threads 6
    done
done
diff -qr {parent,candidate}-0.0001
python -B - <<'PY'
import duckdb
import numpy as np
import pandas as pd

series = []
timing = []
for build in ["parent", "candidate"]:
    root = f"{build}-0.0000005"
    df = pd.read_csv(f"{root}/sediment_steps.csv", float_precision="round_trip")
    df = df.set_index(["year", "day", "end_s"])
    tc = duckdb.read_parquet(f"{root}/interchange/tc_out.parquet").df()
    timing.append(tc.set_index(["year", "julian"]).sort_index())
    series.append(df)
    flow = df.mean_m3_s
    print(build, flow.idxmax(), flow.max(), 600 * flow.sum(), df.filter(regex="^class").sum().sum())
a, b = series
pd.testing.assert_series_equal(a.supply_m3, b.supply_m3, check_exact=True)
assert a.mean_m3_s.max() < b.mean_m3_s.max()
delta = 600 * (b.mean_m3_s - a.mean_m3_s).groupby(level=["year", "day"]).sum()
print("Largest daily volume difference (m3)", delta.abs().idxmax(), delta.abs().max())
before, after = timing
common = before.index.intersection(after.index)
print("Timing records (before, after, common)", len(before), len(after), len(common))
assert len(common) > 0
np.testing.assert_array_equal(before.loc[common].values, after.loc[common].values)
PY
