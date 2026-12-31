"""Post hoc diagnostic. Omit peak dates from scoring only, leaving model history intact."""

from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def analyze(basin):
    root = HERE / basin
    q = pd.read_csv(root / "daily.csv", parse_dates=["date"], index_col="date")
    storms = pd.read_csv(root / "events.csv", parse_dates=["date"])
    results = []
    for pool, start, end in (
        [("all", "1980", "2025")]
        if basin == "blackwood"
        else [("fit", "1982", "1994"), ("validation", "1995", "2003-09-29")]
    ):
        series = q.loc[start:end]
        subset = storms[storms.pool == pool]
        dates = subset.loc[subset.model == "Rule", "date"]
        assert len(dates) == 50
        top = dates.iloc[0]
        assert top == series.obs.idxmax()

        def week(days, series=series):
            return series.index.isin(
                {date + pd.Timedelta(days=d) for date in days for d in range(-3, 4)}
            )

        for label in subset.model.unique():
            errors = (series[label] - series.obs) ** 2
            peaks = subset[subset.model == label]
            for exclusion, omit in [
                ("No exclusions", series.index.isna()),
                ("Largest day", series.index == top),
                ("Largest week", week([top])),
                ("50 flood weeks", week(dates)),
            ]:
                obs = series.obs[~omit]
                sse = errors[~omit].sum()
                results.append(
                    {
                        "pool": pool,
                        "model": label,
                        "largest": top.date(),
                        "exclusion": exclusion,
                        "omitted": omit.sum(),
                        "n": len(obs),
                        "sse": sse,
                        "nse": 1 - sse / ((obs - obs.mean()) ** 2).sum(),
                        "peak_mae_50": (peaks.best - peaks.obs).abs().mean(),
                    }
                )
    pd.DataFrame(results).to_csv(
        root / "influence.csv", index=False, float_format="%.12g"
    )


if __name__ == "__main__":
    for name in ("blackwood", "cedar"):
        analyze(name)
