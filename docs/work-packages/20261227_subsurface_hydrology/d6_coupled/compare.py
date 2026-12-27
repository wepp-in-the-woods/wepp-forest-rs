"""Reduce coupled histories, verifying hydrographs before measuring contrasts."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))

import pandas as pd
from evidence import selected
from layers import reduce_one
from results import DATES, FLUX, STOCK, load, save
from run import CASES, variants


def verify(job):
    folder, short, steps = job
    assert (folder / "exit").read_text().strip() == "0", folder
    g = folder.parts[-5]
    with (folder / "err").open() as f:
        assert (
            f.readline().strip()
            == "DISCHARGE," + str(g not in ("equal", "halfequal")).lower()
        )
        strips = [int(r.split(",")[2]) for r in f if r.startswith("GRID,")]
    z = load(folder, "1980-12-31" if short else None)
    assert len(strips) == z["columns"] and z["steps"] == steps
    z.update(strips=sum(strips), opening_only=short)
    return z


def main(w, partial):
    jobs = []
    for b, h in CASES:
        short = h == 61
        src = w / "first_year" if short else w
        for g, steps in variants(b, h):
            path = src / g / b / str(h) / "D/candidate"
            if partial and not (path / "exit").exists():
                continue
            jobs.append((path, short, steps))
    with ThreadPoolExecutor(4) as pool:
        inv = pd.DataFrame(pool.map(verify, jobs))
    save(inv, w / "records.csv")
    summary = []
    periods = []
    extremes = []
    years = []
    for (basin, hill), data in inv.groupby(["basin", "hill"]):
        tests = {}
        short = hill == 61
        src = w / "first_year" if short else w
        for g in data.grid:
            tests[g] = pd.read_parquet(
                src / g / basin / str(hill) / "D/candidate/daily.parquet"
            )
        if "flux" not in tests:
            continue
        for g, x in tests.items():
            keys = {"basin": basin, "hill": hill, "trial": g}
            sample = (
                x if short else x.loc["1982" : "2002" if basin == "cedar" else "2025"]
            )
            annual = sample[FLUX].groupby(sample.index.year).sum()
            summer = sample[sample.index.month.isin([7, 8, 9])]
            annual["summer_et"] = summer.et.groupby(summer.index.year).sum()
            annual["sept_stock"] = summer.stock.groupby(summer.index.year).last()
            annual["peak"] = sample.peak.groupby(sample.index.year).max()
            for year, v in annual.iterrows():
                years.append(dict(**keys, year=year, **v.to_dict()))
            summary.append(dict(**keys, **annual.mean().to_dict()))
            windows = (
                DATES[basin] if not short else [("1980-01-14", 1), ("1980-01-01", 366)]
            )
            for day, count in windows:
                sub = x.loc[day:].iloc[:count]
                head = x.loc[:day].iloc[:-1]
                periods.append(
                    dict(
                        **keys,
                        start=day,
                        days=count,
                        opening=head.stock.iloc[-1] if len(head) else None,
                        closing=sub.stock.iloc[-1],
                        **sub[FLUX].sum().to_dict(),
                        peak=sub.peak.max(),
                        when=sub.peak.idxmax().date() if sub.peak.max() else None,
                        hour=sub.hour.loc[sub.peak.idxmax()],
                    )
                )
            if g == "flux":
                continue
            for k in FLUX + STOCK + ["peak"]:
                ref = tests["flux"][k]
                delta = ref - x[k]
                pos = delta.abs().idxmax()
                changed = delta[delta != 0]
                extremes.append(
                    dict(
                        **keys,
                        field=k,
                        first=changed.index[0].date() if len(changed) else None,
                        worst=pos.date(),
                        flux=ref[pos],
                        other=x.loc[pos, k],
                        delta=delta[pos],
                        total=delta.sum() if k in FLUX else None,
                        mean_abs=delta.abs().mean(),
                    )
                )
        if not partial:
            counts = data.set_index("grid").strips
            if not short:
                assert (
                    counts.flux
                    == counts.half
                    == counts.halfequal
                    == counts.halfclock
                    == counts.clock
                )
            if "repeat" in tests:
                for k in ["pass", "wat", "hbp"]:
                    assert (
                        data.set_index("grid").at["repeat", k]
                        == data.set_index("grid").at["flux", k]
                    )
    for name, rows in [
        ("means", summary),
        ("windows", periods),
        ("changes", extremes),
        ("annual", years),
    ]:
        save(pd.DataFrame(rows), w / (name + ".csv"))


def audit(w):
    parts = []
    for b, h in CASES:
        if h == 61:
            continue
        for g in ["equal", "flux"]:
            base = w / g / b / str(h) / "D/candidate"
            parts.append(reduce_one(base)[1])
    save(pd.DataFrame(parts), w / "closure.csv")
    selected(w)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    main(w, len(sys.argv) > 2)
    if len(sys.argv) == 2:
        audit(w)
