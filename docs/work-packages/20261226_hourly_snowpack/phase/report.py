"""Recompute published counts and render a standalone study from wet-hour rows."""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REFERENCE = HERE.parents[1] / "20261225_climate_v2/hourly/airports.csv"


def samples():
    df = pd.read_csv(HERE / "wet.csv")
    hours = pd.to_datetime(df.utc, format="%Y-%m-%dT%HZ", utc=True)
    assert not df.duplicated(["station", "utc"]).any()
    df["spell"] = (
        df.station.ne(df.station.shift()) | hours.diff().ne(pd.Timedelta(hours=1))
    ).cumsum()
    df["snow"] = df.observed.eq("snow")
    df["known"] = df.observed.ne("unknown")
    for key in ["scalar", "h4", "measured"]:
        df[key] = df[key + "_fraction"] >= 0.5
    for air, suffix in [("smoothed_c", "daily"), ("air_c", "hourly")]:
        for t in [0, -1.5, -2]:
            df[f"rst{t}_{suffix}"] = df[air] <= t
    wet = df[df.known]
    complete = df.groupby("spell").known.all()
    print(
        len(df), "wet hours,", len(complete), "spells,", complete.sum(), "fully labeled"
    )
    yield "event", wet[wet.spell.map(complete)].groupby("spell").max()
    yield "transition", wet[wet.air_c.between(-3, 5)]
    yield "hour", wet
    yield "available", wet.groupby("spell").max()


def counts():
    for sample, data in samples():
        for site, s in [("ALL", data), *data.groupby("station")]:
            for method in ["scalar", "h4", "measured"]:
                suffix = "hourly" if method == "measured" else "daily"
                for rule in ["HP", "rst0", "rst-1.5", "rst-2"]:
                    p = s[method if rule == "HP" else rule + "_" + suffix]
                    y = s.snow
                    yield {
                        "sample": sample,
                        "station": site,
                        "weather": method,
                        "rule": rule,
                        "tp": (p & y).sum(),
                        "fn": (~p & y).sum(),
                        "fp": (p & ~y).sum(),
                        "tn": (~p & ~y).sum(),
                    }


def check(scores):
    ref = pd.read_csv(REFERENCE).query("method=='daily'").set_index("site")
    test = scores.query("sample=='transition' and weather=='h4'").set_index(
        ["station", "rule"]
    )
    for site, r in ref.iterrows():
        hp = test.loc[(site, "HP")]
        assert (hp.tp, hp.tn, hp.tp + hp.fn, hp.fp + hp.tn) == (
            r.snow_hit,
            r.rain_hit,
            r.snow,
            r.rain,
        )
        for key, total in [("rst0", r.rst0_correct), ("rst-1.5", r.rst_s12_correct)]:
            x = test.loc[(site, key)]
            assert x.tp + x.tn == total
    print("Matched the earlier daily H4 and RST scores at all six sites.")


if __name__ == "__main__":
    scores = pd.DataFrame(counts())
    check(scores)
    scores.to_csv(HERE / "counts.csv", index=False)
    template = (HERE / "phase-viewer.html").read_text()
    html = template.replace("@@THEME@@", (ROOT / "tools/pages/theme.css").read_text())
    rows = (HERE / "wet.csv").read_text().strip()
    assert "<" not in rows
    (HERE / "phase.html").write_text(html.replace("@@ROWS@@", rows))
