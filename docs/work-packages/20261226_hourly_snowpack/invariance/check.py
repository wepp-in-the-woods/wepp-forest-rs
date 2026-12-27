"""Check coupled ET under OFE regrouping and screen actual grid refinement separately."""

import hashlib
import sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from expand import ARMS, BASINS, HERE, SIDECARS, digest, expand
from extract import read
from planes import COUNTS

LIMIT_PCT = 0.1
SPACING = HERE.parent / "spacing"
AUDIT = pd.read_csv(SPACING / "audit.csv").set_index(["basin", "mode", "arm", "n"])


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def wat(home, dates, n):
    w = read(
        home / "hills/1/interchange/H.wat.parquet",
        ["Area", "OFE", "Ep", "Es", "Er"],
        dates,
    )
    assert np.all(w["OFE"] == np.arange(1, n + 1)) and np.all(w["Area"] == 12800 / n)
    et = sum(w[k].astype(float) for k in ("Ep", "Es", "Er"))
    assert np.isfinite(et).all()
    return et, w["Area"][0].astype(float)


def regroup(et, area, fractions):
    """Accumulate cell volumes within parents before recombining OFE depths."""
    overlap = fractions * area
    weights = overlap.sum(axis=1)
    depth = np.column_stack(
        [np.average(et[:, row > 0], weights=row[row > 0], axis=1) for row in overlap]
    )
    return np.average(depth, weights=weights, axis=1)


def pct(trial, ref):
    if ref == 0:
        return 0.0 if trial == 0 else np.inf
    return abs(trial - ref) * 100 / abs(ref)


def totals(series, last):
    scored = series.loc["1982" : str(last)]
    annual = scored.groupby(scored.index.year).sum()
    summer = scored[scored.index.month.isin([7, 8, 9])]
    return pd.Series(
        dict(
            full=series.sum(),
            evaluation=scored.sum(),
            **{f"year_{yr}": val for yr, val in annual.items()},
            **{
                f"jas_{yr}": val
                for yr, val in summer.groupby(summer.index.year).sum().items()
            },
        )
    )


def compare(meta, kind, n, ref_n, series, ref, last):
    a, b = totals(series, last), totals(ref, last)
    error = pd.Series({k: pct(a[k], b[k]) for k in a.index})
    year = error.filter(like="year_")
    jas = error.filter(like="jas_")
    worst = (series - ref).abs().idxmax()
    return dict(
        **meta,
        test=kind,
        n=n,
        reference=ref_n,
        full_mm=a.full,
        ref_full_mm=b.full,
        mean_mm_yr=a.evaluation / (last - 1981),
        ref_mm_yr=b.evaluation / (last - 1981),
        full_pct=error.full,
        evaluation_pct=error.evaluation,
        year_pct=year.max(),
        year=year.idxmax()[5:],
        years_over=(year > LIMIT_PCT).sum(),
        jas_pct=jas.max(),
        jas_year=jas.idxmax()[4:],
        jas_mm=a[jas.idxmax()],
        ref_jas_mm=b[jas.idxmax()],
        summers_over=(jas > LIMIT_PCT).sum(),
        max_date=worst.date(),
        day_mm=series[worst],
        ref_day_mm=ref[worst],
        day_delta_mm=series[worst] - ref[worst],
        passes=error.max() <= LIMIT_PCT,
    )


def investigate(archive, work, b, m, arm, refine):
    key = f"{m}-{arm}"
    meta = {"basin": b, "mode": m, "arm": arm}
    last = 2002 if b == "cedar" else 2025
    dates = pd.date_range("1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31")
    old = {n: archive / b / f"{key}-{n}" for n in COUNTS}
    direct, fixed, rows = {}, {}, []
    target = old[40]
    expected = digest(target)
    cells, area = wat(target, dates, 40)
    for n, src in old.items():
        audit = AUDIT.loc[b, m, arm, n]
        assert audit.pass_sha256 == sha(src / "hills/1/H1.hbp")
        assert audit.cli_sha256 == sha(src / "runs/p1.cli")
        values, weights = wat(src, dates, n)
        direct[n] = pd.Series(np.average(values, weights=weights, axis=1), index=dates)
        with TemporaryDirectory(dir=work) as tmp:
            shares = expand(src, Path(tmp), 2)
            assert len(shares) == n and digest(Path(tmp)) == expected
            np.testing.assert_array_equal(shares @ area, weights)
            fixed[n] = pd.Series(regroup(cells, area, shares), index=dates)
        if n > 1:
            for kind, group in [("original", direct), ("fixed", fixed)]:
                rows.append(compare(meta, kind, n, 1, group[n], group[1], last))
    # Additional challenge after the six equal groupings.
    with TemporaryDirectory(dir=work) as tmp:
        base = Path(tmp)
        src = base / "input"
        runs = src / "runs"
        runs.mkdir(parents=True)
        for name in SIDECARS:
            (src / name).symlink_to(old[4] / name)
        for path in (old[4] / "runs").iterdir():
            if path.suffix != ".slp":
                (runs / path.name).symlink_to(path)
        lines = (old[4] / "runs/p1.slp").read_text().splitlines()
        lengths = [1.25, 18.75, 5.5, 54.5]
        lines[3::2] = [f"2 {x}" for x in lengths]
        (runs / "p1.slp").write_text("\n".join(lines) + "\n")
        shares = expand(src, base / "physical", 2)
        assert digest(base / "physical") == expected
        np.testing.assert_array_equal(shares @ area, np.array(lengths) * 160)
        irregular = pd.Series(regroup(cells, area, shares), index=dates)
        rows.append(compare(meta, "unequal", 4, 1, irregular, fixed[1], last))
        assert rows[-1]["passes"]
    for kind, group in [("original", direct), ("fixed", fixed)]:
        periods = pd.DataFrame({n: totals(series, last) for n, series in group.items()})
        worst = periods.apply(lambda r: pct(r.max(), r.min()), axis=1)
        for row in rows:
            if row["test"] == kind:
                row["all_groups_pct"] = worst.max()
                row["all_groups_period"] = worst.idxmax()
        if kind == "fixed":
            assert worst.max() <= LIMIT_PCT
    if refine:
        fresh = work / b / f"{key}-80"
        with TemporaryDirectory(dir=work) as tmp:
            expand(old[1], Path(tmp), 1)
            assert digest(Path(tmp)) == digest(fresh)
        values, weights = wat(fresh, dates, 80)
        direct[80] = pd.Series(np.average(values, weights=weights, axis=1), index=dates)
        for n in [20, 40]:
            rows.append(
                compare(meta, "refinement", n, 2 * n, direct[n], direct[2 * n], last)
            )
        if arm == "room":
            new = work / b / f"{key}-40"
            assert digest(new) == expected
            for file in [
                "H1.hbp",
                "interchange/H.wat.parquet",
                "interchange/H.pass.parquet",
            ]:
                assert sha(new / "hills/1" / file) == sha(target / "hills/1" / file), (
                    file
                )
    proof = dict(
        **meta,
        inputs_sha256=expected,
        pass_sha256=sha(target / "hills/1/H1.hbp"),
        wat_sha256=sha(target / "hills/1/interchange/H.wat.parquet"),
    )
    return rows, proof


def main(archive, work, refine):
    results = [
        investigate(archive, work, *args, refine)
        for args in product(BASINS, "DS", ARMS)
    ]
    table = pd.DataFrame(row for rows, _ in results for row in rows)
    print(table.groupby("test").passes.agg(["sum", "count"]))
    table.to_csv(work / "checks.csv", index=False, float_format="%.12g")
    pd.DataFrame(proof for _, proof in results).to_csv(work / "hashes.csv", index=False)


if __name__ == "__main__":
    main(
        Path(sys.argv[1]).resolve(),
        Path(sys.argv[2]).resolve(),
        sys.argv[3:] != ["--archive-only"],
    )
