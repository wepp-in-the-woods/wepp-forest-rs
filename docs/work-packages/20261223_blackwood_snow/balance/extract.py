"""Read archived S12 daily snow states and check OFE water before averaging."""

import argparse
import hashlib
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PACKAGES = HERE.parents[1]
FIX = PACKAGES.parents[1] / "tests/fixtures/blackwood_snow"
S12 = PACKAGES / "20261223_blackwood_diagnosis/calibrated"
sys.path.insert(0, str(PACKAGES / "20261222_s8_blackwood/calibration"))
from turnover import DAY_INDEX, FIRST, SLOTS, YEAR_BLOCK, YEARS

DATES = pd.date_range("1980-01-01", "2025-12-31", name="date")


def snow_fields(data, n):
    """HBP 2.2, src/continuous/hbp.rs states(): fixed size state suffix."""
    assert data.startswith(b"WFPHBP01\x02\0\x02\0\x01")
    start = data.index(struct.pack("<IIiH", YEARS * SLOTS, 1, FIRST, 1))
    ix = np.frombuffer(data, DAY_INDEX, YEARS * SLOTS, start + 4).reshape(YEARS, SLOTS)
    result = []
    for i, days in enumerate(ix):
        fields = YEAR_BLOCK.unpack_from(
            data, start + 8 + ix.nbytes + i * YEAR_BLOCK.size
        )
        pos, size = fields[4:6]
        raw = zlib.decompress(data[pos : pos + size])
        assert len(raw) == fields[6]
        assert (days["calendar"] == FIRST + i).all()
        assert (days["slot"] == np.arange(1, SLOTS + 1)).all()
        days = days[: 366 if pd.Timestamp(FIRST + i, 1, 1).is_leap_year else 365]
        ends = days["offset"] + days["size"]
        buf = np.frombuffer(raw, "u1")
        values = []
        for key, rep, unit, dtype in [(200, 1, 2, "<i8"), (201, 2, 4, "<f8")]:
            header = struct.pack("<HIBBHBI", key, 9 + 8 * n, 1, rep, unit, 1, n)
            offset = ends[0] - raw.index(header, 0, ends[0])
            record = buf[(ends - offset)[:, None] + np.arange(len(header) + 8 * n)]
            assert (record[:, : len(header)] == np.frombuffer(header, "u1")).all()
            values.append(record[:, len(header) :].view(dtype))
        result.append(np.stack([values[0] * 1e-9, values[1]], axis=-1))
    return np.concatenate(result).reshape(-1, 2)


def hill_data(archive, mode, h, digest):
    base = archive / mode / "hills" / str(h)
    data = (base / f"H{h}.hbp").read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    path = base / "interchange/H.wat.parquet"
    if mode == "distributed":
        manifest = pd.read_csv(FIX / "reference/sources.csv", index_col="hill")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest.loc[h].iloc[0]
    columns = [
        "OFE",
        "year",
        "julian",
        "Area",
        "P",
        "RM",
        "Snow-Water",
        "frozwt",
        "Irr",
    ]
    df = pd.read_parquet(path, columns=columns)
    n = df.OFE.max()
    assert np.array_equal(df.OFE, np.tile(np.arange(1, n + 1), len(DATES)))
    assert np.array_equal(df.year, DATES.year.repeat(n))
    assert np.array_equal(df.julian, DATES.day_of_year.repeat(n))
    assert (df.frozwt == 0).all() and (df.Irr == 0).all()
    df.index = DATES.repeat(n)
    df = df.rename(columns={"P": "p", "RM": "rm", "Snow-Water": "swe"})
    df[["depth", "density"]] = snow_fields(data, n)
    df["hbp"] = df.depth * df.density
    df["hbp_minus_wat"] = df.hbp - df.swe
    # Worst case over three binary32 roundings (see README). The depth
    # field adds half a 1 nm quantum before multiplication by density.
    u = np.finfo(np.float32).eps.item() / 2
    error = (1 / (1 - u) ** 3 - 1) * df.swe + 0.5e-9 * df.density
    assert (df.hbp_minus_wat.abs() <= error).all()
    # The winter trace rule tests the source before any midnight split.
    cl = pd.read_csv(FIX / f"runs/p{h}.cli", sep=r"\s+", skiprows=15, header=None)
    assert np.array_equal(
        cl.iloc[:, :3], np.column_stack([DATES.day, DATES.month, DATES.year])
    )
    assert cl[3][cl[3] > 0].min() > 0.1
    df["omitted"] = 0.0
    df["opening"] = df.groupby("OFE").swe.shift(fill_value=0.0)
    df["balance"] = df.opening + df.p - df.omitted - df.rm - df.swe
    df["tail"] = clock(df, cl, mode)
    cols = ["p", "omitted", "swe", "rm", "depth", "hbp", "balance", "tail"]
    means = (
        df[cols]
        .mul(df.Area, axis=0)
        .groupby(level=0)
        .sum()
        .div(df.Area.groupby(level=0).sum(), axis=0)
    )
    means["density"] = means.hbp / means.depth
    return df, means, cl


def clock(df, cl, mode):
    """Independently place the untimed CLIGEN storms, solar.rs + winter.rs."""
    j = DATES.day_of_year.to_numpy()
    a = 3 * j
    b = a + a // 1000
    c = 4 * j + b // 100
    d = 4 * j + c // 1000
    seed = (
        (np.float32(a % 1000) * 0.001 + np.float32(b % 100)) * 0.01
        + np.float32(c % 1000)
    ) * 0.001 + np.float32(d % 100)
    start = np.maximum(1, np.floor(seed * 0.01 * 24)).astype(int)
    # The openWEPP climate runtime adapter caps untimed storms at
    # 23.999 h. STMTIM converts seconds back to hours at REAL precision.
    seconds = np.float32(np.minimum(cl[4].values, 23.999) * 3600)
    duration = np.clip(np.floor(seconds * 0.00027778 + 0.5).astype(int), 1, 24)
    start[duration == 24] = 1
    # Only storms able to cross midnight need the dispatch check. A tail
    # on entry forces winter even if the OFE has since become warm and bare.
    n = df.OFE.max()
    delay = (duration + start - 25).clip(0)
    delay[cl[3] == 0] = 0
    tails = np.zeros((len(DATES), n), dtype=int)
    packed = df.opening.to_numpy().reshape(-1, n) > 0
    cold = cl[8].to_numpy() <= 0
    for i in np.flatnonzero(delay):
        tails[i] = delay[i] * (cold[i] | packed[i] | (tails[i - 1] > 0))
    fp = np.float64 if mode == "distributed" else np.float32
    source = fp(cl[3].to_numpy()[:, None] * 0.001 * 1000)
    fraction = fp(tails) / fp(duration[:, None])
    prev = np.roll(source * fraction, 1, axis=0)
    prev[0] = 0
    arrived = source * (fp(duration[:, None] - tails) / fp(duration[:, None])) + prev
    np.testing.assert_array_equal(np.float32(arrived.ravel()), df.p)
    return (source * fraction).ravel()


def maxima(h, tag, df):
    for key in ["balance", "hbp_minus_wat"]:
        item = df.iloc[df[key].abs().argmax()]
        yield dict(
            hill=h,
            mode=tag,
            maximum=key,
            date=item.name.date(),
            ofe=int(item.OFE),
            **item[
                [
                    "opening",
                    "p",
                    "omitted",
                    "rm",
                    "swe",
                    "balance",
                    "depth",
                    "density",
                    "hbp",
                    "hbp_minus_wat",
                ]
            ].to_dict(),
        )


def mode_gaps(h, d, s):
    for key in ["p", "swe", "rm", "depth", "density"]:
        gap = d[key] - s[key]
        i = gap.abs().idxmax()
        yield {
            "hill": h,
            "quantity": key,
            "date": i.date(),
            "different_presence": ((d[key] > 0) != (s[key] > 0)).sum(),
            "D": d.at[i, key],
            "S": s.at[i, key],
            "delta": gap[i],
            "total_D": d[key].sum() if key in {"p", "rm"} else None,
            "total_S": s[key].sum() if key in {"p", "rm"} else None,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    totals, extremes, paired, events = [], [], [], []
    for h in pd.read_csv(FIX / "hills.csv").wepp_id:
        for mode, tag in [("distributed", "D"), ("standard", "S")]:
            hashes = pd.read_csv(S12 / f"{mode}-passes.csv", index_col="hill")
            df, means, cl = hill_data(args.archive, mode, h, hashes.at[h, "hbp_sha256"])
            means[["p", "omitted", "swe", "rm", "depth", "density"]].to_csv(
                args.out / f"{tag}{h}.csv"
            )
            if tag == "D":
                distributed = means
            else:
                paired.extend(mode_gaps(h, distributed, means))
            extremes.extend(maxima(h, tag, df))
            tail = means["tail"]
            totals.append(
                {
                    "hill": h,
                    "mode": tag,
                    "ofe_days": len(df),
                    "source": cl[3].sum(),
                    "min_positive_source": cl[3][cl[3] > 0].min(),
                    "tail_days": (tail > 0).sum(),
                    "sum_outgoing_tails": tail.sum(),
                    "last_tail": tail.iloc[-1],
                    "max_tail_date": tail.idxmax().date(),
                    "max_tail": tail.max(),
                    "source_that_day": cl[3].iloc[tail.argmax()],
                    "incoming_that_day": tail.shift().at[tail.idxmax()],
                    "received_that_day": means.p.at[tail.idxmax()],
                    "received": means.p.sum(),
                    "omitted": means.omitted.sum(),
                    "opening": 0.0,
                    "rm": means.rm.sum(),
                    "closing": means.swe.iloc[-1],
                    "balance": means.balance.sum(),
                    "balance_over_received": means.balance.sum() / means.p.sum(),
                    "absolute_balance_sum": means.balance.abs().sum(),
                }
            )
            event = means.assign(
                hill=h,
                mode=tag,
                tmin=cl[8].values,
                tmax=cl[7].values,
                opening=means.swe.shift(),
                opening_depth=means.depth.shift(),
                opening_density=means.density.shift(),
                source=cl[3].values,
            )
            event = event[
                [
                    "hill",
                    "mode",
                    "tmin",
                    "tmax",
                    "source",
                    "tail",
                    "p",
                    "opening",
                    "rm",
                    "swe",
                    "balance",
                    "opening_depth",
                    "depth",
                    "opening_density",
                    "density",
                ]
            ]
            events.extend(
                [
                    event.loc["1996-12-29":"1997-01-04"],
                    event.loc["2017-01-07":"2017-01-10"],
                ]
            )
    for name, table in [
        ("totals", totals),
        ("extremes", extremes),
        ("paired", paired),
        ("retention", pd.concat(events).reset_index()),
    ]:
        pd.DataFrame(table).to_csv(
            args.out / f"{name}.csv", index=False, float_format="%.15g"
        )


if __name__ == "__main__":
    main()
