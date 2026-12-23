"""Integrate matched windows and write the station and router contrasts."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from route import modes, routers
from schedule import events, here, old

sys.path.insert(0, str(here.parent / "mc4"))
from compare import gauge, measure


def flow_stats(q):
    v = q[:48]
    return {
        "peak30": v.max(),
        "peak30_start_min": int(v.argmax() * 30),
        "equivalent30_h": 0.5 * v.sum() / v.max(),
        "first_half_hour_day2": q[48],
        "mean_48": q.mean(),
        "peak48h": q.max(),
        "peak48h_start_min": int(q.argmax() * 30),
    }


def score(cal, w):
    observations = pd.read_csv(
        cal / "continuous/observations.csv", parse_dates=["time"]
    )
    daily = pd.read_csv(
        here.parent / "lateral/availability/calibrated-daily.csv",
        index_col="date",
        parse_dates=["date"],
    )
    stations = pd.read_csv(w / "stations.csv")
    sites = pd.read_csv(old / "storm/sites.csv")
    planes = pd.read_csv(w / "hills.csv")
    display = {}
    rows = []
    source = []
    for event, day in events.items():
        d = pd.Timestamp(day)
        week = daily.loc[d - pd.Timedelta(days=3) : d + pd.Timedelta(days=3)]
        assert len(week) == 7
        obs = gauge(observations, day)
        assert np.isfinite(obs).all()
        ov = week.obs.sum() * 86400
        observed = dict(
            **flow_stats(obs),
            volume_m3=ov,
            mean_day=daily.at[d, "obs"],
            estimated_days=int(week.estimated.sum()),
            q=obs.round(5).tolist(),
        )
        if event in ["jan97", "dec05", "jan17", "apr18"]:
            legacy = pd.read_csv(old / "attribution.csv", index_col="date").at[
                day, "obs_m3"
            ]
            np.testing.assert_allclose(ov, legacy, rtol=1e-9)
        station = stations[(stations.event == day) & (stations.selected == 1)].iloc[0]
        site = sites.loc[
            sites.stationTriplet.str.startswith(str(station.station) + ":")
        ].iloc[0]
        blocks = np.diff(station.iloc[3:].astype(float)).reshape(2, 4)
        fractions = blocks / blocks.sum(axis=1)[:, None]
        lines = {}
        display[event] = {
            "day": day,
            "station": site["name"],
            "fractions": fractions.round(6).tolist(),
            "obs": observed,
            "lines": lines,
        }
        for mode in modes:
            h = planes.query("event==@event and schedule==@mode and offset<2")
            assert len(h) == 2
            surface = h.surface_m3.sum()
            liquid = h.liquid_m3.sum()
            contribution = {
                "event": event,
                "schedule": mode,
                "day1_mm": h.precip_m3.iloc[0] * 1000 / h.area_m2.iloc[0],
                "day2_mm": h.precip_m3.iloc[1] * 1000 / h.area_m2.iloc[1],
                "precip_m3": h.precip_m3.sum(),
                "liquid_m3": liquid,
                "day1_liquid_m3": h.liquid_m3.iloc[0],
                "entered_m3": h.entry_m3.sum(),
                "reinfiltration_m3": h.reinfiltration_m3.sum(),
                "lateral_tile_m3": h.lateral_tile_m3.sum(),
                "base_m3": h.base_m3.sum(),
                "surface_m3": surface,
                "soil_close_m3": h.soil_close_m3.iloc[-1],
                "swe_close_m3": h.swe_close_m3.iloc[-1],
            }
            source.append(contribution)
            for name in routers:
                method = "route" if name.startswith("route") else "volume"
                dt = int(name.removeprefix(method))
                folder = w / "routed" / event / mode / name
                rec, ten, inlet, exchange = measure(folder, event, method, dt, obs)
                if (mode, name) == ("generated", "route600"):
                    fixed, pre, opening = exchange, inlet[:432], rec["opening_m3"]
                    # Compare daily volumes at the binary32 outlet reporting precision.
                    np.testing.assert_allclose(
                        ten.reshape(7, 144).mean(axis=1),
                        week.R25,
                        rtol=np.finfo("f4").eps,
                    )
                np.testing.assert_allclose(exchange, fixed, rtol=1e-12, atol=1e-13)
                np.testing.assert_allclose(inlet[:432], pre, rtol=1e-12, atol=1e-13)
                assert opening == rec["opening_m3"]
                if name == "route600":
                    local = inlet
                else:
                    np.testing.assert_allclose(inlet, local, rtol=1e-12, atol=1e-13)
                half = ten[432:720].reshape(96, 3).mean(axis=1)
                record = dict(
                    event=event,
                    date=day,
                    schedule=mode,
                    router=name,
                    **rec,
                    **flow_stats(half),
                    obs_volume_m3=ov,
                    week_bias_pct=100 * (rec["volume_m3"] / ov - 1),
                    obs_estimated_days=observed["estimated_days"],
                    obs_peak30=observed["peak30"],
                    obs_peak48h=observed["peak48h"],
                    obs_peak48h_start_min=observed["peak48h_start_min"],
                    obs_mean_48=observed["mean_48"],
                    obs_peak30_start_min=observed["peak30_start_min"],
                    obs_mean_day=observed["mean_day"],
                    obs_first_half_hour_day2=observed["first_half_hour_day2"],
                )
                rows.append(record)
                lines[f"{mode}-{name}"] = dict(
                    **record,
                    q=half.round(5).tolist(),
                    hills=inlet[432:720].reshape(96, 3).mean(axis=1).round(5).tolist(),
                    source=contribution,
                )
    metrics = pd.DataFrame(rows)
    metrics.to_csv(w / "metrics.csv", index=False, float_format="%.12g")
    pd.DataFrame(source).to_csv(w / "supply.csv", index=False, float_format="%.12g")
    (w / "series.json").write_text(
        json.dumps(
            display, separators=(",", ":"), allow_nan=False, default=lambda v: v.item()
        )
    )
    errors = metrics.pivot(
        index=["router", "event"], columns="schedule", values="rmse48_halfhour"
    )
    squared = errors**2
    pooled = np.sqrt(squared.groupby(level="router").mean())
    rest = np.sqrt(squared.drop("dec05", level="event").groupby(level="router").mean())
    gain = squared.generated - squared.station
    summary = pooled.join(rest.add_suffix("_excluding_dec05"))
    summary["dec05_share_of_reduction"] = (
        gain.xs("dec05", level="event") / gain.groupby(level="router").sum()
    )
    summary.to_csv(w / "summary.csv", float_format="%.12g")
    print(
        metrics.pivot(
            index=["event", "router"], columns="schedule", values="rmse48_halfhour"
        ).round(2)
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
