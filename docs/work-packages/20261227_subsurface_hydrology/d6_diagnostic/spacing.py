"""Use identical surface counts at three soil spacings to check January contraction."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from replay import case, run
from results import load, save


def launch(w, n):
    run(w, f"fine{n}", "blackwood", 101, "flux" if n == 1 else "half", 8, 0.25)


def reduce(w):
    rows = []
    records = []
    for n in [1, 2, 4]:
        g = f"fine{n}"
        p = case(w, g, "blackwood", 101)
        assert (p / "exit").read_text().strip() == "0"
        rec = load(p, "1997-12-31")
        strips = sum(
            int(r.split(",")[2])
            for r in (p / "err").read_text().splitlines()
            if r.startswith("GRID,")
        )
        assert strips == 104 and rec["columns"] == 26 * n
        records.append(dict(**rec, strips=strips))
        df = pd.read_parquet(p / "daily.parquet")
        for period in [1, 2, 7]:
            event = df.loc["1997-01-01":].iloc[:period]
            peak = event.peak.idxmax()
            rows.append(
                {
                    "trial": g,
                    "spacing": 25.9 / (26 * n),
                    "days": period,
                    "opening": df.loc["1996-12-31", "stock"],
                    "surface": event.surface.sum(),
                    "peak": event.peak.max(),
                    "peak_day": peak.date(),
                    "peak_hour": event.at[peak, "hour"],
                    "lateral": event.lateral.sum(),
                    "closing": event.stock.iloc[-1],
                }
            )
    save(pd.DataFrame(rows), w / "spacing.csv")
    save(pd.DataFrame(records), w / "fine_runs.csv")


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 2:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda i: launch(w, i), [1, 2, 4]))
    reduce(w)
