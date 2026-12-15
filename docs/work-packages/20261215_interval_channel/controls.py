"""Verify the pulse, road, dry-front and resolution controls."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

root, runs, dest = map(Path, sys.argv[1:])
dest.mkdir(exist_ok=True)
fields = ["year", "day", "element", "volume_m3", "peak_m3_s"]

def read(folder):
    return pd.read_csv(folder / "water_events.csv", float_precision="round_trip")

def save(name, rows):
    frame = pd.DataFrame(rows)
    frame.to_csv(dest / name, index=False, float_format="%.12g")
    print(frame.to_string(index=False))

controls = []
for case in ("m4", "delay", "road_route"):
    ref = root / ("m4" if case == "delay" else case) / "routed"
    original = read(ref)
    for mode in ("daily", "runoff", "hourly"):
        f = ref if mode == "daily" else runs / f"{case}_{mode}"
        x = read(f)
        assert x[fields].equals(original[fields])
        for file in ("chan.out", "chanwb.out"):
            assert (f / file).read_bytes() == (ref / file).read_bytes()
        row = dict(case=case, mode=mode, days=len(x), export_kg=x.outlet_sediment_kg.sum(),
                   det_kg=x.detached_kg.sum(), dep_kg=x.deposited_kg.sum())
        if case != "road_route":
            row["pulse_kg"] = x.query("year==2 and day==219").outlet_sediment_kg.item()
            if mode != "daily":
                series = pd.read_csv(f / "sediment_steps.csv")
                pulse = series.query("year==2 and day==219")
                assert len(pulse) == 144
                kg = pulse.filter(regex="^class").sum(axis=1)
                row["hour1_kg"] = kg.iloc[:6].sum()
                row["hour2_kg"] = kg.iloc[6:12].sum()
        controls.append(row)
save("controls.csv", controls)
for file in ("water_events.csv", "sediment_steps.csv", "sediment_budget.csv"):
    assert (runs / "m4_runoff" / file).read_bytes() == (runs / "delay_runoff" / file).read_bytes()
assert controls[2]["hour1_kg"] > 0 and controls[5]["hour1_kg"] == 0
assert controls[2]["hour2_kg"] == 0 and controls[5]["hour2_kg"] > 0

s = root / "sensitivity"
carry = pd.read_csv(s / "carry/sediment_budget.csv")
settle = pd.read_csv(runs / "hourly/sediment_budget.csv", nrows=366)
assert len(carry) == len(settle) == 366
np.testing.assert_array_equal(carry.hills_kg, settle.hills_kg)
np.testing.assert_array_equal(carry.water_residual_m3, settle.water_residual_m3)
assert (carry.closing_suspended_kg == 0).all()
np.testing.assert_allclose(carry.hills_kg + carry.detached_kg,
                           carry.outlet_kg + carry.deposited_kg, rtol=1e-12, atol=0)
delta = carry.outlet_kg - settle.outlet_kg
d = pd.DataFrame(dict(year=carry.year, day=carry.day, dry_kg=settle.dry_deposit_kg,
                      settle_kg=settle.outlet_kg, carry_kg=carry.outlet_kg, change_kg=delta))
print("1980 totals", d.iloc[:, 2:].sum().to_dict())
save("dry.csv", d.loc[(d.dry_kg > 0) | (delta != 0)])

grid = []
ref = read(runs / "m4_hourly")
for dt, n in [(600,10), (300,10), (150,10), (75,10), (60,10), (600,20), (600,40), (150,40)]:
    f = s / f"dt{dt}_n{n}/routed"
    x = read(f)
    assert len(x) == 1095
    if dt == 600:
        assert x[fields].equals(ref[fields])
    if (dt,n) == (600,10):
        assert x.equals(ref)
    pulse = x.query("year==2 and day==219").iloc[0]
    i = (x.outlet_sediment_kg-ref.outlet_sediment_kg).abs().idxmax()
    grid.append(dict(dt_s=dt, segments=n, volume_m3=x.volume_m3.sum(),
                     total_kg=x.outlet_sediment_kg.sum(), pulse_m3=pulse.volume_m3,
                     pulse_peak_m3_s=pulse.peak_m3_s, pulse_kg=pulse.outlet_sediment_kg,
                     max_year=x.year[i], max_day=x.day[i],
                     base_kg=ref.outlet_sediment_kg[i], trial_kg=x.outlet_sediment_kg[i]))
save("grid.csv", grid)

# With FOREST_HILL, all three consumers use the same native HBP files.
if (runs / "f_m4_daily").exists():
    reference = runs / "f_m4_daily"
    base = read(reference)
    assert len(base) == 1095
    native = []
    for mode in ("daily", "runoff", "hourly"):
        folder = runs / f"f_m4_{mode}"
        data = read(folder)
        assert data[fields].equals(base[fields])
        for file in ("chan.out", "chanwb.out"):
            assert (folder / file).read_bytes() == (reference / file).read_bytes()
        i = (data.outlet_sediment_kg-base.outlet_sediment_kg).abs().idxmax()
        native.append(dict(mode=mode, days=len(base), volume_m3=data.volume_m3.sum(),
                           total_kg=data.outlet_sediment_kg.sum(), max_year=data.year[i],
                           max_day=data.day[i], daily_kg=base.outlet_sediment_kg[i],
                           trial_kg=data.outlet_sediment_kg[i]))
    save("native.csv",native)
