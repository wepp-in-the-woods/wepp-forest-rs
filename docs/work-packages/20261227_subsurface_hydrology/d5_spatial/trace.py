"""Layer and surface ledgers for the 38-day Blackwood window."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from instrument import PANEL, sha

DAYS = pd.date_range("1996-12-01", "1997-01-07")
DATES = {(d.year, d.day_of_year): i for i, d in enumerate(DAYS)}
COUNTS = [40, 80, 160]


def read(path, n, archive=False):
    dates = [pd.Timestamp("1997-01-01")] if archive else DAYS
    codes = {"W": 33, "K": 37, "P": 7, "G": 8, "F": 14}
    daily = {}
    if not archive:
        codes["V"] = 54
        daily = {"B": 25, "X": 7}
    daily["ROOT"] = 51
    arrays = {
        k: np.full((len(dates) * (24 if k in codes else 1), n, size), np.nan)
        for k, size in (codes | daily).items()
    }
    times = set()
    with path.open("rb") as f:
        for line in f:
            if line.startswith(b"ROOT,"):
                if not line.startswith((b"ROOT,1996,", b"ROOT,1997,")):
                    continue
            elif line[:2] not in (
                b"W,",
                b"P,",
                b"G,",
                b"K,",
                b"F,",
                b"V,",
                b"B,",
                b"X,",
            ):
                continue
            tag, y, j, i, rest = line.split(b",", 4)
            key = int(y), int(j)
            k = tag.decode()
            if k == "W":
                times.add(key)
            if key not in DATES or (archive and key != (1997, 1)):
                continue
            day = 0 if archive else DATES[key]
            if k in codes:
                h, rest = rest.split(b",", 1)
                day = day * 24 + int(h)
            if k in ("B", "X"):
                rest = rest.strip()[1:-1]
            arrays[k][day, int(i) - 1] = np.fromstring(rest, sep=",")
    for k, x in arrays.items():
        assert np.isfinite(x).all(), (k, n)
    target = (
        {(1997, 1), (1994, 299), (1994, 300), (1999, 329)} if archive else set(DATES)
    )
    assert times == target, (n, times)
    return arrays


def prior(x):
    return np.pad(x[:, :-1], [(0, 0), (1, 0)] + [(0, 0)] * (x.ndim - 2))


def parse(work, n, archive=False):
    root = (PANEL / "blackwood" if archive else work / "control") / f"D-room-{n}"
    data = read(root / "1.err", n, archive)
    w, k, p, g, f, rootrow = (data[z] for z in ["W", "K", "P", "G", "F", "ROOT"])

    def layers(x, skip):
        return x[:, :, skip:].reshape(len(x), n, 6, -1).transpose(3, 0, 1, 2)

    stock, ice, fc, _, cap = layers(w, 3)
    fc, cap = (x.astype("f").astype(float) for x in [fc, cap])
    start, dz, *_ = layers(k, 1)
    assert np.array_equal(stock, start)
    np.testing.assert_array_equal(
        dz, np.broadcast_to([0.1, 0.1, 0.2, 0.20000002, 0.19999999, 0.17], dz.shape)
    )
    close, side = layers(f, 2)
    _, pre, post, ice_end, *_ = layers(rootrow, 9)
    area = w[:, :, 0]
    assert (area == 12800 / n).all()
    draw = side * area[:, :, None]
    inflow = prior(draw)
    intake = k[:, :, 0]
    evap = p[:, :, 1:] - g[:, :, 2:]
    roots = np.zeros_like(close)
    roots[23::24] = pre - post
    net = (draw - inflow) / area[:, :, None]
    assert np.array_equal(close[23::24], pre)
    assert np.array_equal(ice[23::24], ice_end)
    result = {"columns": n, "archive": archive, "hours": len(w) * n}

    def check(key, r, scale, ops):
        limit = np.finfo(float).eps * ops * scale
        if (abs(r) > limit).any():
            loc = tuple(np.argwhere(abs(r) > limit)[0])
            raise ValueError(key, loc, r[loc], np.broadcast_to(limit, r.shape)[loc])
        result[key + "_max"] = r.ravel()[np.argmax(abs(r))]
        result[key + "_drift"] = r.sum()

    check("link_m3", inflow.sum(2) - w[:, :, 2], inflow.sum(2) + w[:, :, 2], 16)
    scale = (stock + close + cap + abs(net)).sum(2) + abs(intake)
    check(
        "column_m",
        (stock - close - net - evap).sum(2) + intake - p[:, :, 0] - f[:, :, 1],
        scale,
        8 * 32 + 8 * 6,
    )
    check(
        "uptake_m",
        roots[23::24].sum(2) - rootrow[:, :, 6] - rootrow[:, :, 7] + rootrow[:, :, 5],
        scale[23::24],
        32,
    )
    result["min_liquid"] = min(close.min(), stock.min(), post.min())
    assert result["min_liquid"] >= 0
    if not archive:
        guard, room, kv, kh, v, hh, recv, down, binding = layers(data["V"], 0)
        supply = inflow / area[:, :, None]
        supply[:, :, :2] += intake[:, :, None] / 2
        check("receipt_m", recv - supply, scale[:, :, None], 32)
        check(
            "layer_m",
            stock
            + recv
            + np.pad(down[:, :, :-1], ((0, 0), (0, 0), (1, 0)))
            - down
            - side
            - p[:, :, 1:],
            scale[:, :, None],
            8 * 32,
        )
        check("basal_m", p[:, :, 0] - down[:, :, -1], scale, 16)
        (
            a,
            water,
            entry,
            runon,
            m0,
            r0,
            m,
            r,
            t0,
            t,
            out,
            returned,
            incoming,
            lateral,
            deep,
            tile,
            et,
            s0,
            s1,
            steps,
            cells,
            ep,
            es,
            er,
            missing,
        ) = data["B"].transpose(2, 0, 1)
        opened, rain, canopy, swe, tail, pending, thaw = data["X"].transpose(2, 0, 1)
        assert (a == 12800 / n).all() and (cells * n == 160).all()
        assert not tile.any()

        def day(z):
            return z.reshape(len(DAYS), 24, n).sum(1)

        check(
            "soil_m3",
            (s0 + entry - s1 - et - deep) * a + incoming - lateral - returned,
            (s0 + s1 + abs(et) + entry + deep) * a + incoming + lateral + returned,
            24 * 8 + 28,
        )
        check("et_m", day((roots + evap).sum(2)) - et, s0 + s1 + abs(et), 128)
        check(
            "surface_m3",
            (water - entry + m0 + r0 - m - r) * a + runon + returned - out,
            (abs(water) + entry + m0 + r0 + m + r) * a + runon + returned + out,
            (steps + 24) * (cells + 32),
        )
        check(
            "transit_m3",
            prior(out) + t0 - t - runon,
            prior(out) + t0 + t + runon,
            (steps + 24) * (cells + 32),
        )
        end = (s1 + m + r + canopy + swe + tail + pending + thaw) * a + t
        check("midnight_m3", end[:-1] - opened[1:], end[:-1] + opened[1:], 12)
        check(
            "hill_m3",
            (opened + rain * a - end - (ep + es + er + missing + deep) * a).sum(1)
            - out[:, -1]
            - lateral[:, -1],
            (opened + abs(rain) * a + end).sum(1),
            (steps.max(1) + 24) * (cells[:, 0] + 32) + 24 * 32 + 2 * n,
        )

        def depth(x):
            return x.sum(1) * 1000 / 12800

        table = pd.DataFrame(
            {
                "date": DAYS,
                "columns": n,
                "intake": depth(entry * a),
                "lateral": lateral[:, -1] * 1000 / 12800,
                "surface": out[:, -1] * 1000 / 12800,
                "returned": depth(returned),
                "basal": depth(deep * a),
                "soil_et": depth(et * a),
                "et": depth((ep + es + er) * a),
                "liquid": post.sum(2).mean(1) * 1000,
                "ice": ice_end.sum(2).mean(1) * 1000,
                "pond": depth((m + r) * a),
                "transit": depth(t),
                "pending": depth((pending + tail) * a),
                "snow": depth(swe * a),
                "binding": day(binding.sum(2)).sum(1),
            }
        )
        history = pd.read_parquet(
            PANEL / "blackwood" / root.name / "summary.parquet"
        ).loc[DAYS]
        for name in ["lateral", "surface", "basal", "et"]:
            np.testing.assert_allclose(
                table[name], history[name], rtol=12 * np.finfo("f").eps, atol=0
            )
        table.to_csv(work / f"day{n}.csv", index=False)
        np.savez(
            work / f"forcing{n}",
            guard=guard,
            room=room,
            kv=kv,
            kh=kh,
            v=v,
            hh=hh,
            recv=recv,
            down=down,
            binding=binding,
            dz=dz,
            rootrow=rootrow,
        )
        base = np.load(work / f"event{n}.npz")
        for name in ["W", "K", "P", "G", "F"]:
            assert np.array_equal(base[name], data[name][31 * 24 : 32 * 24])
        for path in [
            "H1.hbp",
            "interchange/H.wat.parquet",
            "interchange/H.pass.parquet",
        ]:
            assert sha(root / "hills/1" / path) == sha(
                PANEL / "blackwood" / root.name / "hills/1" / path
            )
    np.savez(
        work / f"{'event' if archive else 'series'}{n}",
        **(data if archive else {"W": w, "B": data["B"]}),
        stock=stock,
        ice=ice,
        cap=cap,
        fc=fc,
        close=close,
        side=side,
        net=net,
        intake=intake,
        evap=evap,
        roots=roots,
        basal=p[:, :, 0],
        returned=f[:, :, 1],
    )
    return result


def job(x):
    return parse(*x)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    old = sys.argv[2] == "event"
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(job, [(work, n, old) for n in COUNTS]))
    pd.DataFrame(rows).to_csv(
        work / (sys.argv[2] + "_audit.csv"), index=False, float_format="%.12g"
    )
