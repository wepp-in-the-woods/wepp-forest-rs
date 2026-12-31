"""Separate source, temperature reconstruction and soil responses on four hills."""

import numpy as np
import pandas as pd
from check import here, load, sha, x
from observations import gauge, scores

out = x / "assessment"
weather = pd.read_csv(here / "results/weather.csv").set_index(["hill", "source"])
q = gauge()
events = scores.ref.peaks(q.rename(columns={"F": "sim"}), "blackwood", "full")
peaks = pd.to_datetime(events.query("pool=='all'").date)
assert len(peaks) == 50
runs = []
rows = []


def examine(hill, case, source, mode):
    original = mode == "text"
    cli = f"{case}-{source}-{mode}"
    folder = x / (case if original else cli) / str(hill)
    start = 1981 if source == "PRISM" else 1980
    idx = pd.date_range(f"{start}-01-01", "2025-12-31")
    rec, f, *_ = load(folder, hill, idx, trace=False)
    verified = np.ones(len(idx), bool)
    diagnostic = False
    if not original:
        meta = weather.loc[hill, source]
        diagnostic = bool(meta.overflow_days)
        if source == "Daymet":
            verified = idx.day_of_year < 366
        assert meta[mode] == sha(folder / "site.cli.parquet")
        assert len(idx) == meta.days and sum(verified) == meta.observed
    else:
        assert sha(folder / f"p{hill}.cli") == sha(x / "A" / str(hill) / f"p{hill}.cli")
    keys = {
        "hill": hill,
        "case": case,
        "source": source,
        "mode": mode,
        "diagnostic": diagnostic,
    }
    runs.append(dict(**keys, **{k: v for k, v in rec.items() if k != "hill"}))
    area = rec["area_m2"]
    data = pd.DataFrame(index=idx)
    for key in ["P", "RM", "SoilWaterTotal", "Snow-Water"]:
        data[key] = f[key] / area
    data["ET"] = (f.Es + f.Er + f.Ep) / area
    for field in ("surface", "lateral", "bottom_drainage"):
        data[field] = f[field + "_m3"] * 1000 / area
    data["kg"] = f.sediment_kg
    masks = {"history": np.ones(len(idx), bool), "common": idx.year >= 1981}
    if not original:
        masks["observed"] = verified
    for t in peaks:
        if t - pd.Timedelta(days=3) >= idx[0]:
            masks[str(t.date())] = abs(idx - t) <= pd.Timedelta(days=3)
    for period, mask in masks.items():
        panel = data[mask]
        years = (
            panel.index.year.nunique()
            if period in ("history", "common", "observed")
            else 1
        )
        assert len(panel) == 7 or years >= 45
        rows.append(
            dict(
                **keys,
                period=period,
                days=len(panel),
                years=years,
                soil=panel.SoilWaterTotal.mean(),
                swe=panel["Snow-Water"].mean(),
                **(
                    panel[
                        ["P", "RM", "ET", "surface", "lateral", "bottom_drainage", "kg"]
                    ].sum()
                    / years
                ).to_dict(),
            )
        )


if __name__ == "__main__":
    assert __debug__
    out.mkdir(exist_ok=True)
    for hill in sorted(weather.index.unique(0)):
        for case in ["A", "C"]:
            for src in ["Daymet", "gridMET", "PRISM"]:
                for mode in ["daily", "hourly"]:
                    examine(hill, case, src, mode)
            examine(hill, case, "archive", "text")
    tab = pd.DataFrame(rows)
    assert len(runs) == 56 and np.isfinite(tab.select_dtypes("number")).all().all()
    pd.DataFrame(runs).to_csv(out / "sentinels.csv", index=False)
    tab.to_csv(out / "weather_effects.csv", index=False, float_format="%.12g")
    panel = tab[tab.source != "archive"].set_index(
        ["hill", "source", "diagnostic", "period", "case", "mode"]
    )
    effects = panel.xs("hourly", level="mode") - panel.xs("daily", level="mode")
    assert not effects[["days", "years"]].to_numpy().any()
    interaction = effects.xs("C", level="case") - effects.xs("A", level="case")
    result = pd.concat(
        [effects.reset_index(), interaction.reset_index().assign(case="interaction")]
    )
    result.drop(columns=["days", "years"]).to_csv(
        out / "temperature.csv", index=False, float_format="%.12g"
    )
    print("histories", len(runs), "paired windows", len(interaction))
