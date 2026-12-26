"""Build the offline report from verified daily and hourly station outputs."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from measure_heat import HERE, MAIN, SITES, storage

# isort: split
from measure_load import EVAL

MODELS = ["creep_zero", "thermal_zero", "thermal_pore"]
FIELDS = ["s", "r", "melt_mm", "frozen", "rain", "snow", "liq", "temp", "d"]
EVENTS = [*storage.EVENTS[:4], ("2022-01-08", "2022-02-13")]


def encode(x):
    data = x.to_json(orient="values", date_format="iso", double_precision=6)
    return base64.b64encode(gzip.compress(data.encode(), mtime=0)).decode()


def payload(work, site):
    out = {}
    df = pd.read_parquet(work / f"{site}-{MAIN}.parquet").loc[EVAL]
    series = pd.concat([df.obs[["s", "d"]], *[df[m][FIELDS] for m in MODELS]], axis=1)
    for year, g in series.groupby(series.index.year + (series.index.month >= 10)):
        out[str(year)] = encode(g)
    for a, b in EVENTS:
        day = pd.date_range(a, b)
        stamp = pd.date_range(day[0], day[-1] + pd.Timedelta(days=1), freq="h")[1:]
        block = series.iloc[:, :2].reindex(day)
        block.index += pd.Timedelta(days=1)
        fields = [block.reindex(stamp)]
        for name in MODELS:
            data = pd.read_parquet(
                work / f"{site}-{name.replace('_', '-')}.parquet",
                filters=[
                    ("code", ">=", int(day[0].strftime("%Y%j"))),
                    ("code", "<=", int(day[-1].strftime("%Y%j"))),
                ],
            )
            data.index = pd.to_datetime(
                data.code.astype(str), format="%Y%j"
            ) + pd.to_timedelta(data.hour, unit="h")
            assert data.index.equals(stamp)
            data["s"] = data.ice + data.liq
            data = data.rename(columns={"melt": "melt_mm", "release": "r"})
            data[FIELDS[:7]] *= 1000.0
            data.loc[data.s == 0, "temp"] = None
            data["d"] = None
            fields.append(data[FIELDS])
        out[a] = encode(pd.concat(fields, axis=1))
    return out


def records(name):
    return pd.read_csv(HERE / (name + ".csv"))


def render(work):
    met = (
        records("metrics")
        .query("mode=='D'")
        .groupby(["case", "law", "arm"], as_index=False)
        .mean(numeric_only=True)
    )
    seas = (
        records("seasons")
        .pivot(index=["site", "year"], columns="test", values="mae")
        .reset_index()
    )
    study = records("contrasts").query(
        "site=='all' and sample in ['daily','wet','dry'] and test!='reset'"
    )
    attr = (
        records("attribution")
        .drop(columns=["site", "weather"])
        .groupby("month", as_index=False)
        .sum()
    )
    attr["release"] /= seas.shape[0]
    doc = (HERE / "viewer.html").read_text()
    values = {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE.parent / "air/air.css").read_text(),
        "SITES": json.dumps(SITES.name.to_dict()),
        "EVENTS": json.dumps(EVENTS),
        "HISTORY": json.dumps({site: payload(work, site) for site in SITES.index}),
        "FIELDS": json.dumps(FIELDS),
    }
    for tag, v in [
        ("SCORES", met),
        ("GRID", seas),
        ("TESTS", study),
        ("MONTHS", attr[["month", "release"]]),
    ]:
        values[tag] = v.to_json(orient="records", double_precision=6)
    for tag, v in values.items():
        doc = doc.replace("@@" + tag + "@@", v)
    assert "@@" not in doc
    (HERE / "enthalpy.html").write_text(doc)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
