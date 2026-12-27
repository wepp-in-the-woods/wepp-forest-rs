"""Compare depth and volume on nested physical intervals, upper edge x=0."""

import sys
from pathlib import Path
from trace import COUNTS, DAYS, prior

import numpy as np
import pandas as pd

J = 31 * 24


def collect(w, n, old):
    data = dict(np.load(w / f"{'event' if old else 'series'}{n}.npz"))

    def depth(values):
        return 1000 * values.reshape(
            len(values), min(80, n), max(1, n // 80), *values.shape[2:]
        ).mean(2)

    fields = {k: depth(data[k]) for k in ["intake", "returned", "basal"]}
    x = data["stock"]
    end = data["close"] - data["roots"]
    for k, y in [
        ("open", x),
        ("close", end),
        ("net", data["net"]),
        ("et", data["evap"] + data["roots"]),
        ("ice", data["ice"]),
    ]:
        fields[k] = depth(y.sum(2))
    # Use gross volumes from W and F independently of the layer reducer.
    area = 12800 / n
    got = data["W"][:, :, 2] / area
    sent = data["side"].sum(2)
    np.testing.assert_allclose(
        depth(sent - got), fields["net"], atol=1000 * 32 * np.finfo(float).eps, rtol=0
    )
    fields["inlet"] = 1000 * got[:, :: max(n // 80, 1)] / max(n // 80, 1)
    fields["outlet"] = (
        1000 * sent[:, max(n // 80, 1) - 1 :: max(n // 80, 1)] / max(n // 80, 1)
    )
    residual = (
        fields["open"]
        + fields["intake"]
        - fields["close"]
        - sum(fields[k] for k in ("net", "et", "basal", "returned"))
    )
    assert max(abs(residual).flat) < (8 * 32 + 64) * np.finfo(float).eps * 1000
    for z in range(6):
        fields[f"s{z + 1}"] = depth(x[:, :, z])
        fields[f"n{z + 1}"] = depth(data["net"][:, :, z])
    fields["room"] = depth(
        np.maximum(data["cap"][:, :, :2] - data["ice"][:, :, :2] - x[:, :, :2], 0).sum(
            2
        )
    )
    if old:
        return fields
    f = dict(np.load(w / f"forcing{n}.npz"))
    guard, room = f["guard"], f["room"]
    fields["mobile"] = (
        depth(
            np.clip(
                (x[:, :, 2] - guard[:, :, 2]) / (room[:, :, 2] - guard[:, :, 2]), 0, 1
            )
        )
        / 1000
    )
    fields["deficit"] = depth(np.maximum(room[:, :, 2] - x[:, :, 2], 0))
    fields["down2"] = depth(f["down"][:, :, 1])
    fields["down3"] = depth(f["down"][:, :, 2])
    fields["restricted"] = depth(f["binding"][:, :, 1]) / 8000
    fields["full3"] = depth((end[:, :, 2] >= room[:, :, 2]).astype(float)) / 1000
    fields["up3"] = depth(
        (x - end - data["roots"] - data["evap"] - data["net"])[:, :, 2:].sum(2)
        + f["down"][:, :, 1]
        - data["basal"]
    )
    _, water, _, _runon, m0, r0, m, r, t0, t, out, *_ = data["B"].transpose(2, 0, 1)
    budget = {
        "supply": depth(water),
        "routing": depth((out - prior(out)) / area),
        "pond": depth(m + r - m0 - r0),
        "transit": depth((t - t0) / area),
    }
    return fields, budget


def save(w, key, rows):
    pd.DataFrame(rows).to_csv(w / (key + ".csv"), index=False, float_format="%.10g")


def strips(w, profiles, start):
    rows = []
    for n in (80, 160):
        a = profiles[n]
        for h in range(24):
            rows.append(dict(n=n, h=h, **{k: x[start + h, 36] for k, x in a.items()}))
    save(w, "strip", rows)
    for n, y in zip(
        (80, 160),
        ([409.942, 170.817, 30.316, 550.422], [408.588, 158.805, 14.593, 552.779]),
    ):
        x = profiles[n]
        t = slice(start, start + 24)
        actual = [
            x["open"][start, 36],
            x["intake"][t, 36].sum(),
            x["net"][t, 36].sum(),
            x["close"][start + 23, 36],
        ]
        print(n, actual)
        np.testing.assert_allclose(actual, y, atol=0.0005, rtol=0)
    delta = {
        k: x[start : start + 24, 36] - profiles[80][k][start : start + 24, 36]
        for k, x in profiles[160].items()
    }
    print(
        pd.DataFrame(delta)[["open", "room", "net", "intake", "close", "s3"]]
        .head(14)
        .round(7)
    )
    print("opening layers", [float(delta[f"s{z}"][0]) for z in range(1, 7)])


def parts(w, profiles, budgets):
    rows = []
    for l, r in [(0, 31), (15, 16), (19, 20), (28, 29), (31, 32), (31, 38)]:
        sl = slice(l * 24, r * 24)
        for x, y in [
            (0, 80),
            *((i, i + 20) for i in range(0, 80, 20)),
            *((i, i + 1) for i in range(80) if l == 31 and r == 32),
        ]:

            def band(n, x=x, y=y, sl=sl, l=l, r=r):
                a = profiles[n]
                loc = slice(x, y)
                q = {
                    k: a[k][sl, loc].sum() / 80
                    for k in [
                        "intake",
                        "net",
                        "et",
                        "basal",
                        "returned",
                        "n3",
                        "down2",
                        "down3",
                        "up3",
                    ]
                }
                q.update({k: z[l:r, loc].sum() / 80 for k, z in budgets[n].items()})
                q["initial"] = a["open"][l * 24, loc].sum() / 80
                q["final"] = a["close"][r * 24 - 1, loc].sum() / 80
                q["external"] = (
                    q["final"]
                    - q["initial"]
                    - q["intake"]
                    + q["net"]
                    + q["et"]
                    + q["basal"]
                    + q["returned"]
                )
                return q

            c, f = band(80), band(160)
            rows.append(
                dict(
                    start=DAYS[l].date(),
                    end=DAYS[r - 1].date(),
                    x=x,
                    to=y,
                    **{k: f[k] - v for k, v in c.items()},
                )
            )
    save(w, "bands", rows)
    frame = pd.DataFrame(rows)
    print(
        frame[(frame.to - frame.x >= 20) & (frame.start == DAYS[31].date())][
            [
                "end",
                "x",
                "to",
                "initial",
                "net",
                "intake",
                "final",
                "routing",
                "pond",
                "transit",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )


def plot(w, a, b):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.dates as md
    import matplotlib.pyplot as plt

    for start, end, name in [(15 * 24, J, "december"), (J, J + 24, "january")]:
        fig, axes = plt.subplots(3, 3, figsize=(13, 9), layout="constrained")
        for ax, (k, title) in zip(
            axes.flat,
            [
                ("mobile", "Mobile fraction, 1 m grid"),
                ("deficit", "Free space, 200–400 mm"),
                ("n3", "Net lateral, 200–400 mm"),
                ("s1", "Liquid, 0–100 mm"),
                ("s2", "Liquid, 100–200 mm"),
                ("s3", "Liquid, 200–400 mm"),
                ("s4", "Liquid, 400–600 mm"),
                ("s5", "Liquid, 600–800 mm"),
                ("intake", "Surface intake"),
            ],
        ):
            z = (a[k] if k == "mobile" else b[k] - a[k])[start:end]
            scale = max(abs(z).max(), 1000 * np.finfo(float).eps)
            bounds = (0, 1) if k == "mobile" else (-scale, scale)
            y0, y1 = (
                (md.date2num(DAYS[15]), md.date2num(DAYS[31])) if start < J else (0, 24)
            )
            im = ax.imshow(
                z,
                extent=(0, 80, y1, y0),
                aspect="auto",
                interpolation="none",
                cmap="viridis" if k == "mobile" else "RdBu",
                vmin=bounds[0],
                vmax=bounds[1],
            )
            if start < J:
                ax.yaxis.set_major_locator(md.DayLocator(interval=4))
                ax.yaxis.set_major_formatter(md.DateFormatter("%d %b"))
            else:
                ax.set_yticks(range(0, 25, 4))
            ax.set_xticks([0, 20, 36, 60, 80])
            ax.axvline(36.5, c="black", lw=0.6, ls=":")
            ax.set_title(title, fontsize=11)
            fig.colorbar(im, ax=ax, shrink=0.8, format="%.2g")
        fig.supxlabel("Distance downslope (m) · dotted line at 36.5 m")
        fig.supylabel("December 1996" if start < J else "January 1, 1997 · hour index")
        fig.suptitle(
            "Blackwood   |   Opening states and hourly flows   |   Differences in mm (0.5 m minus 1 m), except mobile fraction"
        )
        fig.savefig(w / (name + ".png"), dpi=140)
        plt.close(fig)


if __name__ == "__main__":
    w = Path(sys.argv[1])
    if sys.argv[2] == "event":
        strips(w, {n: collect(w, n, True) for n in (80, 160)}, 0)
    else:
        p, b = {}, {}
        rows = []
        for n in COUNTS:
            p[n], b[n] = collect(w, n, False)
            a = p[n]
            for i, d in enumerate(DAYS):
                x = (np.arange(min(80, n)) + 0.5) * 80 / min(80, n)
                t = i * 24
                f = a["mobile"][t]
                rows.append(
                    dict(
                        n=n,
                        date=d.date(),
                        centroid_m=np.average(x, weights=f) if f.any() else np.nan,
                        fraction=f.mean(),
                        sat_hours=a["full3"][t : t + 24].sum() / len(f),
                        restricted_hours=a["restricted"][t : t + 24].sum() / len(f),
                        **{
                            k: a[k][t : t + 24].sum() / len(f)
                            for k in ["down2", "down3", "up3", "n3"]
                        },
                    )
                )
        save(w, "front", rows)
        strips(w, p, J)
        parts(w, p, b)
        save(w, "days", pd.concat([pd.read_csv(w / f"day{n}.csv") for n in COUNTS]))
        plot(w, p[80], p[160])
