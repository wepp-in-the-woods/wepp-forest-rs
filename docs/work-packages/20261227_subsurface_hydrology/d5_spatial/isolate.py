"""Prescribe hourly intake and thermal history independently of transport."""

import ctypes
import sys
import time
from pathlib import Path
from trace import DAYS, prior

import numpy as np
from localize import J, save


def get(w, n):
    a = dict(np.load(w / f"series{n}.npz"))
    f = dict(np.load(w / f"forcing{n}.npz"))
    start = a["stock"]
    terminal = a["close"] - a["roots"]
    change = np.zeros_like(start)
    change[1:] = start[1:] - terminal[:-1]
    assert abs(a["intake"].min()) <= np.finfo(float).eps
    entry = np.zeros_like(start)
    entry[:, :, 0] = a["intake"].clip(min=0)
    demand = np.zeros_like(start)
    r = f["rootrow"]
    root = r[:, :, 2].astype("f").astype(float)
    z = np.cumsum(f["dz"][23::24].astype("f").astype(float), axis=2)
    assert (z[:, :, -2] < root).all()
    potential = (r[:, :, 4] - r[:, :, 5]).clip(min=0)
    fraction = 1 - np.exp(-3.065 * np.minimum(z, root[:, :, None]) / root[:, :, None])
    demand[23::24] = fraction * potential[:, :, None] / 0.953346
    frames = np.stack(
        [
            start,
            *(f[k] for k in ["guard", "room", "kv", "kh", "v", "hh"]),
            change,
            a["evap"],
            demand,
            entry,
            a["cap"],
        ],
        axis=2,
    )
    return frames, a, terminal


def remap(x, n):
    old = x.shape[1]
    if old <= n:
        return np.repeat(x, n // old, axis=1)
    return x.reshape(len(x), n, old // n, *x.shape[2:]).mean(2)


def uptake(s, target, ul):
    used = np.zeros(s.shape[:2])
    draw = []
    for x, t, l in zip(
        s.transpose(2, 0, 1), target.transpose(2, 0, 1), ul.transpose(2, 0, 1)
    ):
        d = np.minimum((t - used) * np.minimum(x / (0.1 * l), 1.0), x)
        d[d < 1e-10] = 0
        used += d
        draw.append(d)
    return np.stack(draw, axis=2)


def averaging(w, f, a):
    t = f[23::24, :, 9]
    ul = f[23::24, :, 11]
    x = a["close"][23::24]
    d = uptake(x, t, ul)
    np.testing.assert_allclose(
        d, a["roots"][23::24], atol=32 * np.finfo(float).eps, rtol=0
    )
    rows = []
    for n in [40, 80]:
        g = uptake(*(remap(y, n) for y in [x, t, ul]))
        diff = 1000 * (g - remap(d, n))
        for i, date in enumerate(DAYS):
            rows.append(
                {
                    "date": date.date(),
                    "n": n,
                    "mean_minus_local": diff[i].sum() / n,
                    "largest_layer": abs(diff[i]).max(),
                    "largest_cell": abs(diff[i].sum(1)).max(),
                    "uptake": d[i].sum() * 1000 / 160,
                }
            )
    save(w, "uptake", rows)


def one(kernel, src, source, n, start, mode, method, steps, entry=None, swap=None):
    f, a, terminal = src
    last = min(
        len(f),
        J + 7 * 24
        if source == n and mode == 3 and not method and not entry and swap is None
        else J + 24,
    )
    sl = slice(start * 24, last)
    x = remap(f[sl], n)
    if swap is not None:
        x[0, :, 0][:, swap[1]] = remap(swap[0][sl][:1], n)[0, :, 0][:, swap[1]]
    if entry is not None:
        x[:, :, 10, 0] = remap(entry[1]["intake"][sl], n).clip(min=0)
    x[:, :, [4, 6]] *= n / source
    if mode == 2:
        x[:, :, 9] = remap(a["roots"][sl], n)
    if mode == 0:
        x[:, :, 10, 0] = 0
    x = np.ascontiguousarray(x)
    assert x.shape == (last - start * 24, n, 12, 6) and x.dtype == np.float64
    assert not method or x[:, :, 4].max() / steps <= 0.5
    result = np.zeros((len(x), n, 7, 6))
    t = time.monotonic()
    kernel(x.ctypes.data, result.ctypes.data, n, len(x), steps, mode, method)
    elapsed = time.monotonic() - t
    y, side, down, ev, up, change, root = result.transpose(2, 0, 1, 3)
    net = side - prior(side)
    supply = np.zeros_like(y)
    supply[:, :, :2] = x[:, :, 10, :1] / 2
    opening = np.concatenate([x[:1, :, 0], y[:-1]])
    incoming = np.zeros_like(y)
    incoming[:, :, 1:] = down[:, :, :-1]
    incoming[:, :, :-1] += up[:, :, 1:]
    err = opening + change + supply - net + incoming - down - up - ev - root - y
    scale = opening + y + side + prior(side) + down + incoming + up + x[:, :, 11]
    assert (abs(err) < np.finfo(float).eps * (32 * steps + 36) * scale).all(), abs(
        err
    ).max()
    assert (y >= 0).all() and ((y[:, :, 0] - x[:, :, 2, 0]) <= 1e-6).all()
    assert (y[:, :, 1:] <= np.maximum(opening + change, x[:, :, 2])[:, :, 1:]).all()
    monthly = J - start * 24
    identity = source == n and mode == 3 and not method and entry is None and steps == 8
    mismatch = abs(y - remap(terminal[sl], n))
    if identity and swap is None:
        print(
            "own",
            n,
            mismatch.max(),
            np.unravel_index(mismatch.argmax(), y.shape),
            abs(root - a["roots"][sl]).max(),
            flush=True,
        )
        # Differences accumulate from casts, bin-volume normalization, and
        # sub-ulp negative surface withdrawals. Check at each elapsed hour.
        bounds = (
            np.arange(1, len(y) + 1)[:, None, None]
            * (32 * steps + 36)
            * np.finfo(float).eps
        )
        assert (mismatch <= bounds).all(), (mismatch / bounds).max()
    for period, t0, t1 in [("pre", 0, monthly), ("storm", monthly, monthly + 24)]:
        if t0 >= t1:
            continue
        z = slice(t0, t1)

        def mm(v, z=z):
            return v[z].sum() * 1000 / n

        def band(v, l, r, z=z):
            return v[z, int(n * l / 80) : int(n * r / 80)].sum() * 1000 / n

        actual_net = remap(a["net"][sl], n)
        label = "own" if entry is None else str(entry[0].shape[1])
        # targets for active SWU are cumulative. Last target is full demand.
        demand = (
            mm(x[:, :, 9, -1])
            if mode == 3
            else mm(x[:, :, 9].sum(2))
            if mode == 2
            else 0.0
        )
        pre = opening[t0] + change[t0]
        row = {
            "source": source,
            "n": n,
            "start": DAYS[start].date(),
            "mode": mode,
            "limited": method,
            "steps": steps,
            "entry": label,
            "window": period,
            "opening": pre.sum() * 1000 / n,
            "change": mm(change) - change[t0].sum() * 1000 / n,
            "unfunded": mm(change - x[:, :, 7])
            - (change[0] - x[0, :, 7]).sum() * 1000 / n * (t0 == 0),
            "intake": mm(supply),
            "lateral": mm(net),
            "third": mm(net[:, :, 2]),
            "basal": mm(down[:, :, -1]),
            "vertical": mm(down[:, :, 2]),
            "returned": mm(up[:, :, 0]),
            "evap": mm(ev),
            "uptake": mm(root),
            "unmet": demand - mm(root),
            "end": y[t1 - 1].sum() * 1000 / n,
            "band20": band(net, 20, 40),
            "band40": band(net, 40, 60),
            "max_error": abs(err[z]).max(),
            "drift": mm(err),
            "stock_diff": 1000 * mismatch[z].max(),
            "net_diff": mm(net - actual_net),
            "elapsed": elapsed,
        }
        residual = (
            row["opening"]
            + row["change"]
            + row["intake"]
            - sum(
                row[k]
                for k in ("lateral", "basal", "returned", "evap", "uptake", "end")
            )
        )
        assert (
            abs(residual) < (len(y) * steps * 32 + 2 * n) * 1000 * np.finfo(float).eps
        ), residual
        yield row


if __name__ == "__main__":
    w = Path(sys.argv[1])
    kernel = ctypes.CDLL(str(w / "replay.so")).replay
    kernel.argtypes = (
        [ctypes.c_void_p] * 2 + [ctypes.c_size_t] * 3 + [ctypes.c_uint] * 2
    )
    kernel.restype = None
    data = {n: get(w, n) for n in (40, 80, 160)}
    averaging(w, *data[160][:2])
    rows = []
    for n, src in data.items():
        rows.extend(one(kernel, src, n, n, 0, 3, 0, 8))
    for source, start in [(40, 15), (80, 0), (80, 15), (80, 28), (80, 31), (160, 15)]:
        for n in [40, 80, 160, 320]:
            for mode in [0, 1, 2, 3, 4]:
                if mode == 4 and (source, start) != (80, 15):
                    continue
                if start == 31 and mode != 3:
                    continue
                for method in [0, 1]:
                    if mode == 2 and method:
                        continue
                    for steps in (
                        [8, 16, 32]
                        if start == 15 and mode == 3 and source == 80
                        else [8]
                    ):
                        rows.extend(
                            one(
                                kernel,
                                data[source],
                                source,
                                n,
                                start,
                                mode,
                                method,
                                steps,
                            )
                        )
    for source in [80, 160]:
        for n in [80, 160]:
            rows.extend(
                one(kernel, data[source], source, n, 31, 3, 0, 8, data[240 - source])
            )
    save(w, "matched", rows)
    crossed = []
    for start in (15, 28, 31):
        for mask in range(8):
            use = [i for i, g in enumerate([1, 1, 2, 4, 4, 4]) if mask & g]
            for row in one(
                kernel, data[160], 160, 160, start, 3, 0, 8, swap=(data[80][0], use)
            ):
                crossed.append(dict(mask=mask, **row))
    save(w, "depths", crossed)
