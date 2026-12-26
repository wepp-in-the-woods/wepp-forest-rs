"""Evaluate daily VPD reconstructions. Run from the Forest repository root."""

import json
import re
import shutil
import subprocess
import sys
from hashlib import sha256
from io import StringIO
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SITES = {"TVL": -8, "RNO": -8, "MFR": -8, "BZN": -7, "SLC": -7, "BTV": -5}
IEM = (
    "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station={}"
    "&data=tmpc&data=dwpc&data=p01m&data=wxcodes&year1=2015&month1=1&day1=1"
    "&year2=2026&month2=1&day2=1&tz=Etc%2FUTC&format=onlycomma&latlon=yes"
    "&elev=no&missing=M&trace=T&direct=no&report_type=3"
)
PRISM = "https://prism.oregonstate.edu/explorer/dataexplorer/rpc.php"
POST = (
    "spares=4km&interp=idw&stats=ppt+tmin+tmean+tmax+tdmean+vpdmin+vpdmax"
    "&units=si&range=daily&start=20150101&end=20251231&stability=stable"
    "&lon={:.4f}&lat={:.4f}&call=pp%2Fdaily_timeseries&proc=gridserv"
)
METHODS = ["H4", "pressure", "linear", "measured_td"]


def inputs(tmp, site):
    csv, grid = tmp / f"{site}.csv", tmp / f"{site}.json"
    if not csv.exists():
        with urlopen(IEM.format(site), timeout=150) as response:
            csv.write_bytes(response.read())
    obs = pd.read_csv(csv, parse_dates=["valid"], na_values=["M", "T"])
    assert (
        obs.station.eq(site).all() and len(obs[["lon", "lat"]].drop_duplicates()) == 1
    )
    if not grid.exists():
        query = POST.format(obs.lon.iloc[0], obs.lat.iloc[0])
        with urlopen(PRISM, data=query.encode(), timeout=150) as response:
            grid.write_bytes(response.read())
    data = json.loads(grid.read_bytes())["result"]["data"]
    # Ignore transient export links and request IDs.
    digest = sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    print(site, sha256(csv.read_bytes()).hexdigest(), digest)
    daily = pd.DataFrame(data, index=pd.date_range("2015-01-01", "2025-12-31"))
    daily = daily[["tmin", "tmax", "vpdmin", "vpdmax"]].copy()
    daily[["vpdmin", "vpdmax"]] *= 100  # hPa to Pa
    obs = obs.dropna(subset=["tmpc", "dwpc"]).sort_values("valid")
    obs = obs[~obs.valid.dt.floor("h").duplicated(keep="last")].copy()
    assert (obs.dwpc <= obs.tmpc).all()
    obs["vpd"] = sat(obs.tmpc) - sat(obs.dwpc)
    obs["phase"] = obs.wxcodes.fillna("").map(classify)
    return obs, daily


def classify(code):
    types = [
        token
        for token in code.split()
        if re.search("SN|RA|DZ|PL|GR|GS|UP|IC|SG", token)
    ]
    if len(types) == 1 and re.fullmatch(r"[+-]?(?:SH|TS)?(?:RA|SN)", types[0]):
        return float(types[0].endswith("SN"))
    return np.nan


def sat(t):
    return 611 * np.exp(17.3 * t / (237.3 + t))


def invert(p):
    r = np.log(np.where(p > 0, p, np.nan) / 611)
    return 237.3 * r / (17.3 - r)


def probe(exe, columns):
    buf = StringIO()
    np.savetxt(buf, np.column_stack(columns))
    out = subprocess.check_output([exe], input=buf.getvalue(), text=True)
    return np.loadtxt(StringIO(out), ndmin=2)


def complete(obs, shift):
    x = obs.assign(day=(obs.valid + pd.Timedelta(hours=shift)).dt.normalize())
    x = x[x.groupby("day").valid.transform("size") == 24].copy()
    daily = x.groupby("day").agg(
        tmin=("tmpc", "min"),
        tmax=("tmpc", "max"),
        vpdmin=("vpd", "min"),
        vpdmax=("vpd", "max"),
    )
    return x.reset_index(drop=True), daily


def estimate(exe, x, daily, air):
    lo, hi, dmin, dmax = daily.loc[x.day].to_numpy().T
    assert ((lo < hi) & (dmin >= 0) & (dmin <= dmax)).all()
    cold, warm, hour = sat(lo), sat(hi), sat(air)
    ec, ew = cold - dmin, warm - dmax
    assert ((ec > 0) & (ew > 0)).all()
    rmax, rmin = 100 * ec / cold, 100 * ew / warm
    f = np.clip((air - lo) / (hi - lo), 0, 1)
    g = np.clip((hour - cold) / (warm - cold), 0, 1)
    h4 = hour * (rmax + f * (rmin - rmax)) / 100
    pressure = np.minimum(hour, ec + g * (ew - ec))
    linear = hour - (dmin + f * (dmax - dmin))
    assert ((pressure > 0) & (pressure <= hour)).all()
    pred = np.column_stack([invert(h4), invert(pressure), invert(linear), x.dwpc])
    wet = x.p01m.gt(0).to_numpy()
    frac = np.full_like(pred, np.nan)
    frac[wet] = probe(
        exe, [col[wet] for col in [air, lo, hi, dmin, dmax, rmin, rmax, *pred.T]]
    )
    # A reversed RH pair is not a valid input to the H4 contract.
    pred[rmin > rmax, 0] = np.nan
    frac[rmin > rmax, 0] = np.nan
    result = x[["station", "day", "valid", "tmpc", "dwpc", "phase", "vpd"]].copy()
    result["wet"] = wet
    result["outside"] = (air < lo) | (air > hi)
    result["below"] = air < lo
    result["above"] = air > hi
    result["interior"] = (air > lo) & (air < hi) & (x.vpd > dmin) & (x.vpd < dmax)
    result["air"] = air
    for j, method in enumerate(METHODS):
        result[method] = pred[:, j]
        result[method + "_snow"] = frac[:, j]
    return result


def experiments(exe, site, obs, grid):
    # PRISM date label is the UTC day on which the window ends at 12 UTC.
    x, daily = complete(obs, 12)
    for name, forcing in [("station", daily), ("prism", grid)]:
        yield name, estimate(exe, x, forcing, x.tmpc.to_numpy())
    # Separate local standard day for WEPP's solar and receiving-hour clock.
    x, daily = complete(obs, SITES[site])
    dates = daily.index
    reset = dates.to_series().diff().ne(pd.Timedelta(days=1))
    air = probe(
        exe,
        [
            np.full(len(dates), x.lat.iloc[0]),
            dates.day_of_year,
            daily.tmin,
            daily.tmax,
            reset,
        ],
    ).ravel()
    yield "local", estimate(exe, x, daily, x.tmpc.to_numpy())
    yield "forest", estimate(exe, x, daily, air)


def summarize(x, method):
    td = x[method].to_numpy()
    diff = td - x.dwpc.to_numpy()
    e = sat(td)
    target = x.phase.to_numpy()
    prob = x[method + "_snow"].to_numpy()
    rain, snow = target == 0, target == 1
    hit = (prob >= 0.5) == snow
    labeled = (rain | snow) & x.wet.to_numpy()
    return {
        "n": len(x),
        "air_mae_c": abs(x.air - x.tmpc).mean(),
        "bias_c": diff.mean(),
        "mae_c": abs(diff).mean(),
        "vp_mae_pa": abs(e - sat(x.dwpc)).mean(),
        "vpd_mae_pa": abs(sat(x.air) - e - x.vpd).mean(),
        "labels": labeled.sum(),
        "snow": (snow & labeled).sum(),
        "rain": (rain & labeled).sum(),
        "snow_hit": (snow & hit & labeled).sum(),
        "rain_hit": (rain & hit & labeled).sum(),
        "accuracy": hit[labeled].mean(),
        "mse": ((prob[labeled] - target[labeled]) ** 2).mean(),
        "mean_snow": prob[labeled].mean(),
    }


def paired(x):
    # Sample whole years jointly across all sites to retain storm dependence.
    y = x[x.phase.notna()]
    z = pd.DataFrame(
        {
            "n": 1,
            "mae": abs(x.pressure - x.dwpc) - abs(x.H4 - x.dwpc),
            "labels": x.phase.notna().astype(int),
            "accuracy": ((y.pressure_snow >= 0.5) == y.phase).astype(int)
            - ((y.H4_snow >= 0.5) == y.phase).astype(int),
            "mse": (y.pressure_snow - y.phase) ** 2 - (y.H4_snow - y.phase) ** 2,
        }
    )
    totals = z.groupby(x.day.dt.year).sum().to_numpy()
    sample = np.random.default_rng(20261225).choice(len(totals), (10000, len(totals)))
    n, mae, k, hit, mse = totals[sample].sum(axis=1).T
    row = {}
    for key, diff in [("mae_c", mae / n), ("accuracy", hit / k), ("mse", mse / k)]:
        row[key + "_lo"], row[key + "_hi"] = np.quantile(diff, [0.025, 0.975])
    # H4 rain to pressure snow, restricted to reported snow hours.
    recovered = y[(y.phase == 1) & (y.H4_snow < 0.5) & (y.pressure_snow >= 0.5)]
    row["snow_recovered"] = len(recovered)
    row["air_bias_recovered_c"] = (recovered.air - recovered.tmpc).mean()
    row["pressure_bias_recovered_c"] = (recovered.pressure - recovered.dwpc).mean()
    return row


def main(tmp):
    tmp.mkdir(parents=True, exist_ok=True)
    for module in ["phase", "portable", "solar"]:
        shutil.copy(Path("src/continuous") / f"{module}.rs", tmp)
    exe = tmp / "probe"
    shutil.copy(HERE / "probe.rs", tmp)
    subprocess.run(
        ["rustc", "--edition=2024", "-O", tmp / "probe.rs", "-o", exe], check=True
    )
    sets = {}
    for site in SITES:
        obs, grid = inputs(tmp, site)
        for name, result in experiments(exe, site, obs, grid):
            sets.setdefault(name, []).append(result)
    scores, coverage, intervals = [], [], []
    for name, parts in sets.items():
        full = pd.concat(parts, ignore_index=True)
        full[full.wet].to_csv(tmp / f"hourly-{name}.csv", index=False)
        for site, block in [*zip(SITES, parts), ("ALL", full)]:
            wet = block.wet
            near = wet & block.tmpc.between(-3, 5)
            valid = block[["H4", "pressure"]].notna().all(axis=1)
            masks = {"all": np.ones(len(block), bool), "wet": wet, "transition": near}
            if name == "station":
                masks["interior"] = near & block.interior
            if name == "prism":
                for bound in ("outside", "below", "above"):
                    masks[bound] = near & block[bound]
            for sample, mask in masks.items():
                key = {"forcing": name, "site": site, "sample": sample}
                raw = block[mask]
                coverage.append(
                    dict(
                        **key,
                        n=len(raw),
                        outside=raw.outside.sum(),
                        **{m: raw[m].isna().sum() for m in METHODS[:3]},
                    )
                )
                fit = block[mask & valid]
                if sample == "transition":
                    intervals.append(dict(**key, **paired(fit)))
                for method in METHODS:
                    # Linear VPD is reported on its own finite subset. Keep the two candidates paired.
                    common = fit[fit[method].notna()] if method == "linear" else fit
                    if sample == "all":
                        scores.append(
                            dict(
                                **key,
                                method=method,
                                n=len(common),
                                mae_c=abs(common[method] - common.dwpc).mean(),
                                bias_c=(common[method] - common.dwpc).mean(),
                            )
                        )
                    elif len(common) and common.phase.notna().any():
                        scores.append(
                            dict(**key, method=method, **summarize(common, method))
                        )
    for label, rows in [
        ("scores", scores),
        ("invalid", coverage),
        ("paired", intervals),
    ]:
        pd.DataFrame(rows).to_csv(
            tmp / f"{label}.csv", index=False, float_format="%.8g"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
