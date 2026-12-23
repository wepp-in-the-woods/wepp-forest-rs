"""Read 600-second surface inflows in verified S8 HBP 2.2 archives."""

import argparse
import struct
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
from turnover import DAY_INDEX, FIRST, SLOTS, VOLUME, YEAR_BLOCK, YEARS


def snow(buf, offset, areas):
    count = struct.unpack_from("<H", buf, offset + 13)[0]
    kind = buf[offset + 10]
    # Daily header, optional storm payload and the groundwater pair.
    pos = (
        offset
        + 15
        + {0: 0, 1: 32, 2: 184 + 2 * (4 + 24 * 8) + 4 + 144 * 6 * 8}[kind]
        + 16
    )
    values = {}
    for _ in range(count):
        field, size = struct.unpack_from("<HI", buf, pos)
        pos += 6
        if field in (200, 201):
            assert size == 9 + len(areas) * 8
            values[field] = np.frombuffer(
                buf, "<i8" if field == 200 else "<f8", len(areas), pos + 9
            )
        pos += size
    return np.dot(areas, values[200] * 1e-9 * values[201])


def extract(folder, dates, area, by_hill):
    offsets = {}
    for i, day in enumerate(dates):
        offsets.setdefault(day.year - FIRST, []).append((day.day_of_year - 1, i))
    # The flow and sediment hourly arrays follow surface, lateral, peak,
    # detachment/deposition, concentrations and fractions (hbp.rs).
    hour = VOLUME + struct.calcsize("<5qdqqI5dI5d")
    interval = hour + 2 * struct.calcsize("<I24d")
    result = np.zeros((len(dates), 144))
    weather = np.zeros((len(dates), 2))
    lines = (dates - pd.Timestamp("1980-01-01")).days + 15
    for hill in range(1, 602):
        weights = area.loc[area.hill == hill, "area_m2"].to_numpy()
        climate = (folder / f"runs/p{hill}.cli").read_bytes().splitlines()
        weather[:, 0] += (
            np.array([float(climate[k].split()[3]) for k in lines]) * weights.sum()
        )
        data = (folder / "output" / f"H{hill}.hbp").read_bytes()
        assert data.startswith(b"WFPHBP01\x02\0\x02\0\x01")
        start = data.index(struct.pack("<IIiH", YEARS * SLOTS, 1, FIRST, 1))
        index = np.frombuffer(data, DAY_INDEX, YEARS * SLOTS, start + 4).reshape(
            YEARS, SLOTS
        )
        table = start + 4 + index.nbytes
        for y, days in offsets.items():
            record = YEAR_BLOCK.unpack_from(data, table + 4 + y * YEAR_BLOCK.size)
            n, year, count, _, pos, size, raw, codec, _, _ = record
            assert (n, year, count, codec) == (y, y + 1, SLOTS, 1)
            decoded = zlib.decompress(memoryview(data)[pos : pos + size])
            assert len(decoded) == raw
            for slot, i in days:
                row = index[y, slot]
                assert row["calendar"] == y + FIRST and row["slot"] == slot + 1
                weather[i, 1] += snow(decoded, int(row["offset"]), weights)
                if row["kind"] != 2:
                    continue
                j = int(row["offset"])
                assert struct.unpack_from("<I", decoded, j + hour)[0] == 24
                assert struct.unpack_from("<I", decoded, j + interval)[0] == 144 * 6
                flow = np.frombuffer(decoded, "<f8", 144 * 6, j + interval + 4)[::6]
                volume = struct.unpack_from("<q", decoded, j + VOLUME)[0] * 1e-9
                assert abs(flow.sum() - volume) <= 1e-9 + 1e-7 * volume
                result[i] += flow
                by_hill[hill - 1, i] = flow
    return result, weather / area.area_m2.sum()


def synchrony(key, windows, indices, by_hill):
    for d, index in zip(windows.date, indices):
        surface = by_hill[:, index, :].reshape(601, -1)
        rates = surface.sum(axis=0) / 600
        peaks = surface.max(axis=1) / 600
        if not peaks.sum():
            continue
        # Ratio of the actual combined peak to the maximum possible
        # if each hill supplied its own largest bin at the same time.
        i = rates.argmax()
        at_crest = surface[:, i] / 600
        offset = abs(surface.argmax(axis=1) - i)
        share = np.sort(at_crest)[::-1].cumsum() / rates[i]
        # Find the shortest contiguous span covering half the surface mass.
        v = np.r_[0.0, np.cumsum(rates)]
        ends = np.searchsorted(v, v + v[-1] / 2)
        starts = np.where(ends < len(v))[0]
        yield {
            "case": key,
            "date": d,
            "active_hills": int((peaks > 0).sum()),
            "peak_end": d + pd.Timedelta(minutes=int((i + 1) * 10 - 3 * 1440)),
            "peak_m3_s": rates[i],
            "sum_peaks_m3_s": peaks.sum(),
            "coincidence": rates[i] / peaks.sum(),
            "hills_for_half": int(np.searchsorted(share, 0.5) + 1),
            "fraction_from_hills_peaking_within_30min": at_crest[offset <= 3].sum()
            / rates[i],
            "half_volume_h": (ends[starts] - starts).min() / 6,
            "equivalent_h": v[-1] / rates[i] / 6,
        }


def run(capture, out):
    water = pd.read_csv(
        Path(__file__).with_name("attribution.csv"), parse_dates=["date"]
    )
    windows = pd.read_csv(Path(__file__).with_name("windows.csv"), parse_dates=["date"])
    assert windows.date.head(50).equals(water.date)
    area = pd.read_csv(Path(__file__).with_name("areas.csv"))
    days = np.array([np.arange(-3, 4) + np.datetime64(d.date()) for d in windows.date])
    dates = pd.DatetimeIndex(
        np.unique(np.column_stack([days[:, 0] - np.timedelta64(1, "D"), days]))
    )
    indices = dates.get_indexer(pd.DatetimeIndex(days.ravel())).reshape(days.shape)
    assert (indices > 0).all()
    source = capture / "final"
    result = pd.DataFrame(
        {
            "date": dates.repeat(144),
            "interval_end_s": np.tile(np.arange(1, 145) * 600, len(dates)),
        }
    )
    survey = []
    for key in ("p120_t15", "p100_t0"):
        by_hill = np.zeros((601, len(dates), 144))
        rows, climate = extract(source / key, dates, area, by_hill)
        survey.extend(synchrony(key, windows, indices, by_hill))
        del by_hill
        week = rows[indices].reshape(len(windows), -1)
        windows[key + "_p_mm"] = climate[indices, 0].sum(axis=1)
        windows[key + "_dswe_mm"] = (
            climate[indices[:, -1], 1] - climate[indices[:, 0] - 1, 1]
        )
        windows[key + "_surface_m3"] = week.sum(axis=1)
        windows[key + "_surface_peak_m3_s"] = week.max(axis=1) / 600
        windows[key + "_surface_peak_end_min"] = (week.argmax(axis=1) + 1) * 10
        if key == "p120_t15":
            for col, target in [
                ("p_mm", "p_mm"),
                ("dswe_mm", "s7_swe_change_mm"),
                ("surface_m3", "s7_surface_m3"),
            ]:
                np.testing.assert_allclose(
                    windows[key + "_" + col].head(50), water[target], atol=0.001
                )
        result[key] = rows.reshape(-1) / 600
        print(key, windows.iloc[0].to_dict(), flush=True)
    pd.DataFrame(survey).to_csv(out / "synchrony.csv", index=False)
    result.to_csv(out / "arrivals.csv", index=False)
    windows.to_csv(out / "drivers.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.capture, args.out)
