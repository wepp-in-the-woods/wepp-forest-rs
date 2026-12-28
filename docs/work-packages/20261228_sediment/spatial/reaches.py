"""Inspect D10 reach geometry and sediment inventory across the 36 windows."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def geometry(runs, out):
    files = ["width.slp", "pw0.str", "pw0.chn", "pw0.sol"]
    for name in files:
        print(name, hashlib.sha256((runs / name).read_bytes()).hexdigest())
    slp, network, channel, soil = [
        (runs / name).read_text().splitlines() for name in files
    ]
    assert len(slp) == 2 + 315 * 3 and len(network) == 316 and int(slp[1]) == 315
    info = []
    profiles = []
    for i in range(315):
        x = 2 + 3 * i
        width = float(slp[x].split()[1])
        count, length = slp[x + 1].split()
        points = np.fromstring(
            slp[x + 2].replace(",", " "), dtype=np.float32, sep=" "
        ).reshape(int(count), 2)
        pos, z = points.T
        mean = (
            sum(((pos[1:] - pos[:-1]) * (z[1:] + z[:-1]) / 2)[::-1], np.float32(0))
            / pos[-1]
        )
        code, *conn = map(int, network[i + 1].split())
        assert code == 2 and not any(conn[6:])
        rec = {
            "element": 602 + i,
            "length_m": float(length),
            "width_m": width,
            "mean_slope": mean,
            "min_slope": min(z),
            "max_slope": max(z),
            "hill_left": conn[0],
            "hill_right": conn[1],
            "hill_top": conn[2],
            "parent1": conn[3],
            "parent2": conn[4],
            "parent3": conn[5],
        }
        info.append(rec)
        if 602 + i in (739, 759, 812, 821, 826):
            profiles.append(
                f"{602 + i} {width} {length} {float(mean)} "
                + slp[x + 2].replace(",", "").strip()
            )
            assert list(map(float, channel[11 + i * 10].split())) == [19.99, 0.03]
            assert list(map(float, channel[12 + i * 10].split())) == [
                0.04,
                1e-6,
                19,
                900,
                0.0001,
            ]
            assert list(map(float, soil[4 + i * 4].split()[6:9])) == [66.8, 7, 3]
    (out / "profiles.txt").write_text("\n".join(profiles) + "\n")
    return pd.DataFrame(info).set_index("element")


def main(case, out):
    out.mkdir(exist_ok=True)
    geo = geometry(case / "runs", out)
    path = case / "out/interchange/sediment.channel.daily.parquet"
    digest = pd.read_csv(HERE.parent / "results/audit.csv", index_col="run").at[
        "D10", "bed_sha256"
    ]
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == digest
    end = pd.Timestamp("1992-09-29")
    dates = pd.date_range("1980-01-01", end)
    f = pd.read_parquet(path, filters=[("year", "<=", 1992)]).iloc[: len(dates) * 315]
    np.testing.assert_array_equal(f.year, dates.year.repeat(315))
    np.testing.assert_array_equal(f.julian, dates.day_of_year.repeat(315))
    np.testing.assert_array_equal(f.wepp_id, np.tile(geo.index, len(dates)))

    def matrix(name):
        return pd.DataFrame(
            f[name + "_kg"].to_numpy().reshape(-1, 315) / 1000,
            index=dates,
            columns=geo.index,
        )

    export = matrix("sediment_export")
    stock = matrix("bed_storage_end")
    dep = matrix("bed_deposition")
    rel = matrix("bed_remobilization")
    periods = pd.read_csv(
        HERE.parent / "results/storage.csv", parse_dates=["start", "end"]
    )
    rows = []
    for r in periods.itertuples():
        total = export.loc[r.start : r.end].sum()
        table = geo.copy()
        table["parent_export_t"] = sum(
            geo[c].map(total).fillna(0) for c in ("parent1", "parent2", "parent3")
        )
        table["export_t"] = total
        table["opening_t"] = stock.loc[r.start - pd.Timedelta(days=1)]
        table["change_t"] = stock.loc[r.end] - table.opening_t
        table["gross_dep_t"] = dep.loc[r.start : r.end].sum()
        table["gross_pickup_t"] = rel.loc[r.start : r.end].sum()
        np.testing.assert_allclose(
            table.gross_dep_t - table.gross_pickup_t,
            table.change_t,
            rtol=1e-9,
            atol=1e-7,
        )
        np.testing.assert_allclose(
            table.change_t.sum(), r.gains_t - r.losses_t, atol=1e-8
        )
        assert table.change_t.idxmax() == r.largest_gain_id
        table["local_plus_fresh_less_suspension_change_t"] = (
            total + table.change_t - table.parent_export_t
        )
        if r.period == "all":
            table.to_csv(out / "network.csv", float_format="%.12g")
        for element in [739, 759, 812, 821, 826, 916]:
            rows.append(
                {"period": r.period, "element": element, **table.loc[element].to_dict()}
            )
    pd.DataFrame(rows).to_csv(out / "windows.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
