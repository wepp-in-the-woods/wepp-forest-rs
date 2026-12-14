"""Evaluate the locked selection and compare outlet histories over matching dates."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from score import (
    DAY_SECONDS,
    DAYS,
    TEST,
    TRAIN,
    compare,
    forest,
    forest_events,
    gauge,
    metrics,
    rust,
)

GAUGE_M2 = 7.93 * 1609.344**2
MODEL_M2 = 19_328_028
PERIODS = {"fit": TRAIN, "validation": TEST}


def write(work, name, rows):
    pd.DataFrame(rows).to_csv(work / f"{name}.csv", index=False, float_format="%.12g")


def duration(y):
    return pd.Series(
        np.sort(y)[::-1], index=100 * np.arange(1, len(y) + 1) / (len(y) + 1)
    )


def figure(work, Q):
    colors = ["#1e293b", "#b86520", "#007d78"]
    fig, axes = plt.subplots(
        2,
        2,
        figsize=(12, 6.7),
        layout="constrained",
        gridspec_kw={"width_ratios": [1.7, 1]},
    )
    for i, (period, span) in enumerate(PERIODS.items()):
        flows = Q.loc[span]
        month = flows.groupby(flows.index.month).mean()
        for (name, s), color in zip(flows.items(), colors):
            line = {
                "color": color,
                "label": name,
                "lw": 2.2 if name == "Observed" else 1.9,
                "ls": "--" if name == "Default" else "-",
            }
            axes[i, 0].plot(month.index, month[name], **line)
            f = duration(s)
            axes[i, 1].plot(f.index, f, **line)
        axes[i, 0].set(
            ylim=(0, 1.2 * month.to_numpy().max()),
            xticks=range(1, 13),
            xticklabels=list("JFMAMJJASOND"),
            ylabel="Mean discharge (m³/s)",
        )
        axes[i, 1].set(yscale="log", xlim=(0, 100), ylabel="Daily discharge (m³/s)")
        label = ["Calibration   1982–94", "Validation   1995–Sep 2003"][i]
        axes[i, 0].set_title(label, loc="left", weight="bold")
        axes[i, 1].set_title("Flow duration", loc="left", weight="bold")
    for ax in axes.flat:
        ax.grid(axis="y", color="#dfe5ec")
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.set_axisbelow(True)
    axes[0, 0].legend(frameon=False, loc="upper center", ncol=3, fontsize=9)
    axes[1, 1].set_xlabel("Time equaled or exceeded (%)")
    axes[1, 0].set_xlabel("Calendar month")
    fig.savefig(work / "flow.png", dpi=155)
    plt.close(fig)


def report(work):
    obs, estimated = gauge(work)
    chosen = (work / "selection.txt").read_text().strip()
    training = pd.read_csv(work / "training.csv")
    assert chosen == training.iloc[0]["case"]
    precipitation = pd.read_csv(
        work / "precip.csv", index_col="date", parse_dates=True
    ).p_mm
    assert precipitation.index.equals(DAYS)
    models = {"Default": "control", "Calibrated": chosen}
    Q = pd.DataFrame({label: rust(work / case) for label, case in models.items()})
    Q.insert(0, "Observed", obs)
    scores = []
    diagnostics = []
    for period, span in PERIODS.items():
        flows = Q.loc[span]
        p = precipitation.loc[span]
        assert not flows.isna().any().any()
        flags = estimated.loc[span]
        # One-day logarithmic decline on the second and subsequent dry days.
        dry = (p == 0) & (p.shift() == 0)
        for name, s in flows.items():
            area = GAUGE_M2 if name == "Observed" else MODEL_M2
            depth = s.sum() * DAY_SECONDS * 1000 / area
            falling = dry & (s > 0) & (s < s.shift())
            diagnostics.append(
                dict(
                    period=period,
                    series=name,
                    estimated_days=flags.sum(),
                    precip_mm=p.sum(),
                    yield_mm=depth,
                    p_minus_q_mm=p.sum() - depth,
                    dry_falls=falling.sum(),
                    median_log_fall_per_day=np.log(
                        s.shift()[falling] / s[falling]
                    ).median(),
                    **metrics(s, flows.Observed),
                )
            )
            if name == "Observed":
                continue
            for kind, series in [("all", flows), ("no_estimates", flows[~flags])]:
                scores.append(
                    dict(
                        period=period,
                        series=name,
                        sample=kind,
                        **metrics(series[name], series.Observed),
                    )
                )
            for freq in ["M", "Y"]:
                groups = flows.index.to_period(freq)
                means = flows.groupby(groups).mean()
                counts = flows.groupby(groups).size()
                complete = (
                    means.index.days_in_month
                    if freq == "M"
                    else 365 + means.index.is_leap_year.astype(int)
                )
                m = means[counts == complete]
                fit = metrics(m[name], m.Observed)
                scores.append(
                    dict(
                        period=period,
                        series=name,
                        sample=freq,
                        **{
                            k: fit[k]
                            for k in (
                                "kge",
                                "nse",
                                "r",
                                "sd_ratio",
                                "bias_pct",
                                "mae_cms",
                                "rmse_cms",
                            )
                        },
                        periods=len(m),
                    )
                )
    write(work, "fit", scores)
    write(work, "diagnostics", diagnostics)
    annual = []
    for year, flows in Q.loc[TRAIN.start : TEST.stop].groupby(lambda d: d.year):
        row = {
            "year": year,
            "days": len(flows),
            "precip_mm": precipitation.loc[flows.index].sum(),
        }
        for name, s in flows.items():
            area = GAUGE_M2 if name == "Observed" else MODEL_M2
            row[name + "_yield_mm"] = s.sum() * DAY_SECONDS * 1000 / area
            row[name + "_peak_cms"] = s.max()
            row[name + "_peak_date"] = s.idxmax().date()
        annual.append(row)
    write(work, "annual", annual)
    figure(work, Q)
    daily = Q.copy()
    daily["estimated"] = estimated.astype("Int8")
    daily["precip_mm"] = precipitation
    impacts = []
    for name, case in models.items():
        events = pd.read_csv(work / case / "routed/water_events.csv")
        daily[name + "_sediment_kg"] = events.outlet_sediment_kg.to_numpy()
    for qty in ["", "_sediment_kg"]:
        left = daily["Default" + qty]
        right = daily["Calibrated" + qty]
        if qty == "":
            left, right = left * DAY_SECONDS, right * DAY_SECONDS
        date = (right - left).abs().idxmax()
        impacts.append(
            {
                "quantity": qty.strip("_") or "water_m3",
                "default": left.sum(),
                "calibrated": right.sum(),
                "pct": 100 * (right.sum() / left.sum() - 1),
                "max_date": date.date(),
                "default_on_date": left[date],
                "calibrated_on_date": right[date],
            }
        )
    write(work, "impact", impacts)
    if "--rust-only" in sys.argv:
        daily.to_csv(work / "daily.csv", float_format="%.12g")
        return
    parity = []
    events = []
    for name, case in models.items():
        ref = forest(work / case)
        native = forest_events(work / case)
        routed = pd.read_csv(work / case / "routed/water_events.csv")
        routed.index = DAYS
        for quantity in native:
            x, y = native[quantity], routed[quantity]
            delta = y - x
            date = delta.abs().idxmax()
            events.append(
                {
                    "case": case,
                    "quantity": quantity,
                    "days": len(x),
                    "forest_total_kg": x.sum() if quantity.endswith("kg") else None,
                    "rust_total_kg": y.sum() if quantity.endswith("kg") else None,
                    "forest_max": x.max(),
                    "rust_max": y.max(),
                    "mae": delta.abs().mean(),
                    "worst_date": date.date(),
                    "forest_worst": x[date],
                    "rust_worst": y[date],
                    "delta_worst": delta[date],
                }
            )
            daily[name + "_native_" + quantity] = x
            if quantity == "peak_m3_s":
                daily[name + "_peak_m3_s"] = y
        daily[name + "_forest_router"] = ref
        for label, span in {"full": slice(None), **PERIODS}.items():
            parity.append(
                dict(
                    case=case, period=label, **compare(ref.loc[span], Q[name].loc[span])
                )
            )
    write(work, "parity", parity)
    write(work, "routed_events", events)
    daily.to_csv(work / "daily.csv", float_format="%.12g")


if __name__ == "__main__":
    report(Path(sys.argv[1]))
