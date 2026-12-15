"""Check every outlet day, class and water file. Score the pre-existing windows."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

root, runs, dest = map(Path, sys.argv[1:])
pkg = Path(__file__).resolve().parent
dest.mkdir(exist_ok=True)
dates = pd.date_range("1980-01-01","1992-12-31",name="date")
modes = ["daily","runoff","hourly"]


def save(name, frame):
    frame.to_csv(dest / name, index=False, float_format="%.12g")


def read(folder, name):
    d = pd.read_csv(folder / name, float_precision="round_trip")
    np.testing.assert_array_equal(d.year, dates.year)
    np.testing.assert_array_equal(d.day, dates.dayofyear)
    assert np.isfinite(d.values).all()
    d.index = dates
    return d


obs = pd.read_csv(pkg.parent / "20261214_blackwood_hydrology/observed.csv",
                  index_col="date",parse_dates=["date"])
d = pd.DataFrame(index=dates)
d["obs_kg"] = obs.sed
d["obs_m3"] = obs.q * 86400
# Independent audit of hillslope totals across all admitted EVENT records.
passes = pd.read_csv(root / "bw.csv")
passes.index = pd.to_datetime(passes.year.astype(str)+passes.j.astype(str).str.zfill(3),
                              format="%Y%j")
d["surface_m3"] = passes.water.groupby(level=0).sum().reindex(dates,fill_value=0.)
hills = passes.sediment.groupby(level=0).sum().reindex(dates,fill_value=0.)
rounding = passes.kg_error.abs().groupby(level=0).sum().reindex(dates,fill_value=0.)
d["hills_kg"] = hills
summary = []
baseline = read(runs / "daily","water_events.csv")
assert baseline.element.eq(892).all()
d["sim_m3"] = baseline.volume_m3
d["peak_m3_s"] = baseline.peak_m3_s
for mode in modes:
    folder = runs / mode
    x = read(folder,"water_events.csv")
    for f in ["chan.out","chanwb.out"]:
        assert (folder / f).read_bytes() == (runs / "daily" / f).read_bytes()
    for col in ["element","volume_m3","peak_m3_s"]:
        assert x[col].equals(baseline[col])
    kg = x.outlet_sediment_kg
    assert kg.ge(0).all()
    d[mode+"_kg"] = kg
    info = dict(mode=mode, volume_m3=x.volume_m3.sum(), export_kg=kg.sum(),
                net_channel_kg=kg.sum()-hills.sum())
    if mode != "daily":
        b = read(folder,"sediment_budget.csv")
        np.testing.assert_array_equal(kg,b.outlet_kg)
        assert ((hills-b.hills_kg).abs() <= rounding + 586*np.finfo(float).eps*hills).all()
        assert (b[["detached_kg","deposited_kg","dry_deposit_kg"]] >= 0.).all().all()
        np.testing.assert_allclose(b.hills_kg+b.detached_kg,b.deposited_kg+kg,
                                   rtol=306*144*np.finfo(float).eps,atol=0)
        s = pd.read_csv(folder/"sediment_steps.csv",float_precision="round_trip")
        assert len(s)==len(dates)*144 and s.element.eq(892).all()
        assert np.isfinite(s.values).all() and (s.values >= 0).all()
        np.testing.assert_array_equal(s.year,dates.year.repeat(144))
        np.testing.assert_array_equal(s.day,dates.dayofyear.repeat(144))
        np.testing.assert_array_equal(s.end_s,np.tile(600*np.arange(1,145),len(dates)))
        q = s.mean_m3_s.to_numpy().reshape(-1,144)
        np.testing.assert_allclose(q.sum(axis=1)*600,x.volume_m3,rtol=4*np.finfo(np.float32).eps)
        mass = s.filter(regex="^class").values.reshape(-1,144,5)
        np.testing.assert_allclose(mass.sum(axis=(1,2)),kg,rtol=144*np.finfo(float).eps)
        for name in ["detached_kg","deposited_kg","dry_deposit_kg"]:
            d[mode+"_"+name] = b[name]
            info[name] = b[name].sum()
        if mode=="runoff":
            reference = (q, mass, b)
        else:
            prev_q,prev_mass,prev = reference
            np.testing.assert_array_equal(prev_q,q)
            for col in ["hills_kg","negative_coeff_reaches","negative_raw_reaches","water_residual_m3"]:
                np.testing.assert_array_equal(prev[col],b[col])
            save("classes.csv", pd.DataFrame({
                "class": np.arange(1, 6),
                "runoff_kg": prev_mass.sum(axis=(0, 1)),
                "hourly_kg": mass.sum(axis=(0, 1)),
            }))
            b_steps = prev_mass.sum(axis=2)
            c_steps = mass.sum(axis=2)
            i, j = np.unravel_index(abs(c_steps - b_steps).argmax(), c_steps.shape)
            save("pulse.csv", pd.DataFrame({
                "date": dates[i].date(), "end_s": np.arange(1, 145) * 600,
                "mean_m3_s": q[i], "runoff_kg": b_steps[i], "hourly_kg": c_steps[i],
            }))
            b_peak, c_peak = b_steps.argmax(axis=1), c_steps.argmax(axis=1)
            valid = (kg > 0) & (d.runoff_kg > 0)
            save("timing.csv", pd.DataFrame([dict(
                positive_days=valid.sum(), peak_step_change=((b_peak != c_peak) & valid).sum(),
                peak_hour_change=((b_peak // 6 != c_peak // 6) & valid).sum(),
                sum_absolute_step_change_kg=abs(c_steps-b_steps).sum(),
                max_step_date=dates[i].date(), max_step_end_s=(j+1)*600,
                runoff_kg=b_steps[i,j], hourly_kg=c_steps[i,j],
            )]))
            print("Outlet class kg", mass.sum(axis=(0,1)))
            print("Peak slot differs on positive days", ((b_peak != c_peak) & valid).sum())
        info.update(worst_balance_date=b.water_residual_m3.abs().idxmax().date(),
                    max_daily_residual_kg=b.residual_kg.abs().max(),
                    max_class_error_kg=b.max_class_error_kg.max(),
                    negative_coeff_reach_days=b.negative_coeff_reaches.sum(),
                    raw_negative_reach_days=b.negative_raw_reaches.sum(),
                    sum_water_residual_m3=b.water_residual_m3.sum(),
                    max_water_residual_m3=b.water_residual_m3.abs().max())
    summary.append(info)
save("totals.csv",pd.DataFrame(summary))
print(pd.DataFrame(summary).to_string(index=False))

# Independently reconstruct the historical 95th-percentile events with one-day padding.
scored = d.loc["1982":"1992-09-29"]
assert scored.notna().all().all()
wet = scored.obs_kg >= scored.obs_kg.quantile(.95)
event = wet.rolling(3,center=True,min_periods=1).max().astype(bool)
ids = (event & ~event.shift(fill_value=False)).cumsum().where(event,0)
d["event"] = ids.reindex(d.index,fill_value=0)
events = []
for num, part in d[d.event>0].groupby("event"):
    rec = dict(event=num, start=part.index[0].date(), end=part.index[-1].date(),
               period="fit" if num<=19 else "test")
    for col in d.columns:
        if col.endswith("_kg") or col in ("obs_m3","sim_m3"):
            rec[col] = part[col].sum()
    for mode in modes:
        rec[mode+"_ratio"] = rec[mode+"_kg"]/rec["obs_kg"]
    events.append(rec)
e = pd.DataFrame(events)
ref = pd.read_csv(pkg.parent/"20261214_blackwood_sediment/events.csv")
ref = ref.query("flow=='rock25' and pa==19")
assert len(ref)==len(e)==36
for col in ["start","end","period"]:
    np.testing.assert_array_equal(e[col].astype(str),ref[col])
np.testing.assert_allclose(e.obs_kg,ref.obs_kg,rtol=2e-11)
windows = pd.read_csv(pkg.parent/"20261215_watershed_hourly_review/windows.csv")
np.testing.assert_allclose(e.query("period == 'test'").daily_kg, windows.point_kg, rtol=1e-11)
save("events.csv",e)
rows = []
for period, all_days in [("fit",d.loc["1982":"1985"]), ("test",d.loc["1986":"1992-09-29"])]:
    group = e[e.period==period]
    for mode in modes:
        ratio = group[mode+"_ratio"]
        export = group[mode+"_kg"]
        total = all_days[mode+"_kg"].sum()
        rows.append(dict(period=period,mode=mode,events=len(group),hits=ratio.between(.5,1.5).sum(),
                         low=(ratio<.5).sum(),high=(ratio>1.5).sum(),obs_kg=group.obs_kg.sum(),
                         export_kg=export.sum(),event_bias_pct=100*(export.sum()/group.obs_kg.sum()-1),
                         median_abs_log_ratio=np.median(abs(np.log(ratio))),
                         mae_kg=(export-group.obs_kg).abs().mean(),
                         all_obs_kg=all_days.obs_kg.sum(),all_export_kg=total,
                         all_bias_pct=100*(total/all_days.obs_kg.sum()-1)))
scores = pd.DataFrame(rows)
save("scores.csv",scores)
print(scores.to_string(index=False))
largest = e[e.period=="test"].nlargest(2,"obs_kg").event
parts = []
v = d.loc["1986":"1992-09-29"]
assert len(v)==2464
for label, mask in {
    "two floods":v.event.isin(largest),
    "other events":(v.event>0) & ~v.event.isin(largest),
    "outside, no surface event":(v.event==0) & (v.surface_m3==0),
    "outside, runoff only":(v.event==0) & (v.surface_m3>0) & (v.hills_kg==0),
    "outside, sediment input":(v.event==0) & (v.hills_kg>0),
}.items():
    part = v[mask]
    parts.append(dict(group=label,days=len(part),**part.drop(columns=["event","peak_m3_s"]).sum()))
parts = pd.DataFrame(parts)
assert parts.days.sum()==len(v)
# Test whether excess modeled discharge is necessary for excess export.
dry = v[(v.event == 0) & (v.surface_m3 == 0) & (v.sim_m3 <= v.obs_m3)]
save("slow.csv", pd.DataFrame([dict(
    mode=m, days=len(dry), above_obs_days=(dry[m+"_kg"] > dry.obs_kg).sum(),
    obs_m3=dry.obs_m3.sum(), sim_m3=dry.sim_m3.sum(),
    obs_kg=dry.obs_kg.sum(), sim_kg=dry[m+"_kg"].sum(),
) for m in modes]))
save("partition.csv",parts)
print(parts.iloc[:,:10].to_string(index=False))
compare = []
for a,b in [("daily","runoff"),("runoff","hourly"),("daily","hourly")]:
    change = d[b+"_kg"]-d[a+"_kg"]
    day = change.abs().idxmax()
    compare.append(dict(first=a,second=b,date=day.date(),first_kg=d.loc[day,a+"_kg"],
                        second_kg=d.loc[day,b+"_kg"],change_kg=change.loc[day],
                        total_change_kg=change.sum()))
save("changes.csv",pd.DataFrame(compare))
print(pd.DataFrame(compare).to_string(index=False))
dates_to_keep=[pd.Timestamp(row["date"]) for row in compare]+[pd.Timestamp("1987-05-01")]
save("days.csv",d.loc[sorted(set(dates_to_keep))].reset_index())
d.to_csv(runs/"checked_daily.csv",float_format="%.15g")
