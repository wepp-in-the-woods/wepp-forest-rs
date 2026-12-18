"""Reduce observer.patch records. Run manually with SCRATCH and optional case names."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from profiles import parse, real

DATES = pd.date_range("1980-01-01", "1986-12-31")
IDS = np.arange(626, 951)
WINDOWS = {
    "period": ("19800101", "19861231"),
    "crest": ("19821025", "19821025"),
    "feb": ("19860213", "19860222"),
    "mar": ("19860306", "19860311"),
    "melt": ("19860606", "19860630"),
}
FIELDS = [
    "year",
    "day",
    "element",
    "routing",
    "soil",
    "inlet",
    "local",
    "loss",
    "volume",
    "water",
    "balance",
    "peak",
    "seconds",
    "previous",
    "duration",
    "cut",
]
CLASSES = [
    "pa",
    "reject",
    "dry",
    "hill",
    "ih",
    "ic",
    "fresh",
    "rh",
    "rc",
    "dh",
    "dc",
    "oh",
    "oc",
    "bh",
    "bc",
    "sh",
    "sc",
]


def change(x):
    return np.diff(x, axis=0, prepend=np.zeros_like(x[:1]))


def largest(x):
    return np.abs(x).max()


def read(root, name, geo, *, routing_minimum=False):
    case = root / name
    a = np.memmap(case / "reach.bin", dtype="<f8", mode="r").reshape(
        len(DATES), len(IDS), -1
    )
    assert np.isfinite(a).all()
    w = dict(zip(FIELDS, a[:, :, : len(FIELDS)].transpose(2, 0, 1), strict=True))
    m = a[:, :, len(FIELDS) :].reshape(len(DATES), len(IDS), 5, len(CLASSES))
    c = {k: m[:, :, :, i] for i, k in enumerate(CLASSES)}
    assert (w["year"] == DATES.year.to_numpy()[:, None]).all()
    assert (w["day"] == DATES.dayofyear.to_numpy()[:, None]).all()
    assert (w["element"] == IDS).all()
    lines = (case / "runs/pw0.slp").read_text().splitlines()
    for i, e in enumerate(IDS):
        length, x, s = parse(lines, i)
        assert length == geo.at[e, "deck_m"]
        g = real(x, s)
        limit = float(np.float32(0.0001))
        routing = max(g, limit) if routing_minimum else (g if g > 0 else limit)
        assert (w["routing"][:, i] == routing).all()
        assert (w["soil"][:, i] == (g if g > 0 else float(np.float32(0.000001)))).all()

    # Water storage is MC4 carryover. Infer external inlet from reported
    # inlet minus the sum of routed parent volumes (REAL addition error included).
    incoming = w["inlet"].copy()
    for e, link in geo.down.items():
        if link:
            incoming[:, link - 626] -= w["volume"][:, e - 626]
    net = (
        incoming.sum(1)
        + w["local"].sum(1)
        - w["loss"].sum(1)
        - w["volume"][:, -1]
        - change(w["water"].sum(1))
    )
    reach = w["inlet"] + w["local"] - w["loss"] - w["volume"] - change(w["water"])
    checks = {
        "case": name,
        "water_reach": largest(reach),
        "water_net": largest(net),
        "water_sum": net.sum(),
        "printed_balance": largest(w["balance"]),
        "external": incoming.sum(),
        "cut_error": largest(c["fresh"].sum((0, 2)) - w["cut"][-1]),
    }
    scale = (
        w["inlet"]
        + abs(w["local"])
        + abs(w["loss"])
        + w["volume"]
        + w["water"]
        + abs(change(w["water"]))
    )
    checks["water_eps"] = (
        largest(np.divide(reach, scale, out=np.zeros_like(reach), where=scale > 0))
        / np.finfo("f").eps
    )
    assert checks["water_eps"] < 144 * 6  # 144 intervals, head, sides and exchange
    # Compare printed element zero and outlet to observer ledgers.
    b = pd.read_csv(case / "reports/bed_storage.csv", float_precision="round_trip")
    totals = b[b.element == 0]
    assert len(totals) == len(DATES) * 5
    assert np.array_equal(totals.year, np.repeat(DATES.year, 5))
    assert np.array_equal(totals.day, np.repeat(DATES.dayofyear, 5))
    assert np.array_equal(totals["class"], np.tile(np.arange(1, 6), len(DATES)))
    checks.update(link=0.0, source=0.0, bed=0.0, network=0.0, report=0.0)
    for tag, origin in [("h", "hill"), ("c", "channel")]:
        local = c["hill"] if tag == "h" else np.zeros_like(c["hill"])
        cut = c["fresh"] if tag == "c" else 0
        export = c["o" + tag]
        arrived = c["i" + tag]
        routed = local.copy()
        for e, link in geo.down.items():
            if link:
                routed[:, link - 626] += export[:, e - 626]
        checks["link"] = max(checks["link"], largest(arrived - routed))
        bed = c["b" + tag]
        suspend = c["s" + tag]
        gain = c["d" + tag] - c["r" + tag]
        checks["bed"] = max(checks["bed"], largest(change(bed) - gain))
        checks["source"] = max(
            checks["source"],
            largest(arrived + cut - export - change(bed) - change(suspend)),
        )
        for key, ref in [
            ("closing", bed.sum(1)),
            ("closing_suspended", suspend.sum(1)),
            ("out", export[:, -1]),
            ("in", local.sum(1)),
        ]:
            value = totals[f"{key}_{origin}_kg"].to_numpy().reshape(-1, 5)
            checks["report"] = max(checks["report"], largest(value - ref))

        def mass(key, origin=origin):
            return totals[f"{key}_{origin}_kg"].to_numpy()

        err = mass("in") - mass("out") + mass("opening") - mass("closing")
        err += mass("opening_suspended") - mass("closing_suspended")
        if tag == "c":
            err += totals.fresh_kg.to_numpy()
        bed_err = (
            mass("opening") + mass("deposited") - mass("released") - mass("closing")
        )
        checks["network"] = max(checks["network"], largest(err), largest(bed_err))
    bound = (2 * 144 * 32 + len(IDS)) * np.finfo(float).eps
    assert (
        max(checks[k] for k in ["source", "bed", "network", "report", "link"])
        <= bound
        * (
            totals.closing_hill_kg
            + totals.closing_channel_kg
            + totals.fresh_kg
            + totals.local_hill_kg
        ).max()
    )
    v = {
        k: w[k]
        for k in [
            "inlet",
            "local",
            "loss",
            "volume",
            "water",
            "peak",
            "seconds",
            "previous",
        ]
    }
    for k in ["hill", "fresh", "reject", "dry"]:
        v[k] = c[k].sum(2)
    for key, prefix in [
        ("load", "i"),
        ("pickup", "r"),
        ("dep", "d"),
        ("out", "o"),
        ("bed", "b"),
        ("susp", "s"),
    ]:
        v[key] = (c[prefix + "h"] + c[prefix + "c"]).sum(2)
    v["settle"] = v["dep"] - v["dry"] - v["reject"]
    v["pa"] = c["pa"].max(2)
    v["gain"] = change(v["bed"])
    v["bed_hill"] = c["bh"].sum(2)
    v["bed_channel"] = c["bc"].sum(2)
    water = pd.read_csv(case / "reports/water_events.csv", float_precision="round_trip")
    for k, col in [("volume", "volume_m3"), ("peak", "peak_m3_s")]:
        np.testing.assert_array_equal(v[k][:, -1], water[col].astype("f"))
    times = pd.read_csv(case / "reports/chan.out", sep=r"\s+")
    np.testing.assert_array_equal(v["seconds"][:, -1], times.Seconds)
    np.testing.assert_allclose(v["out"][:, -1], water.outlet_sediment_kg, rtol=bound)
    return v, checks, w["routing"][0].copy()


def network(v):
    a = {k: x.sum(1) for k, x in v.items()}
    for k in ["volume", "peak", "seconds", "out"]:
        a[k] = v[k][:, -1]
    a["load"] = a["hill"]
    a["inlet"] -= v["volume"][:, :-1].sum(1)
    a["pa"] = v["pa"].max(1)
    return a


def total(k, x):
    if k in ["water", "bed", "susp", "bed_hill", "bed_channel"]:
        return x[-1]
    if k in ["peak", "pa"]:
        return x.max()
    return x.sum()


def report(root, cases, *, minimum_cases=()):
    geo = pd.read_csv(root / "audit.csv").set_index("element")
    assert np.array_equal(geo.index, IDS)
    rows, checks, extremes, off, moved = [], [], [], [], []
    classes = []
    base = base_net = None
    for name in cases:
        v, check, routing = read(root, name, geo, routing_minimum=name in minimum_cases)
        lines = (root / name / "runs/pw0.slp").read_text().splitlines()
        checks.append(check)
        print(check, flush=True)
        net = network(v)
        if base is not None:
            np.testing.assert_array_equal(v["hill"], base["hill"])
        if base is None:
            orig, initial_routing = lines, routing
            base, base_net = v, net
        check["peak_time_changes"] = np.count_nonzero(
            net["seconds"] != base_net["seconds"]
        )
        record = pd.read_csv(
            root / name / "reports/bed_storage.csv", float_precision="round_trip"
        )
        for k, block in record[record.element == 0].groupby("class"):
            for origin in ["hill", "channel"]:
                summary = {"case": name, "class": k, "source": origin}
                for field in ["in", "released", "deposited", "out"]:
                    summary[field] = block[f"{field}_{origin}_kg"].sum()
                summary["fresh"] = block.fresh_kg.sum() if origin == "channel" else 0
                summary["bed"] = block[f"closing_{origin}_kg"].iloc[-1]
                summary["susp"] = block[f"closing_suspended_{origin}_kg"].iloc[-1]
                summary["residual"] = (
                    summary["in"]
                    + summary["fresh"]
                    - summary["out"]
                    - summary["bed"]
                    - summary["susp"]
                )
                classes.append(summary)
        path = set()
        for j, e in enumerate(IDS):
            i = 4 + 3 * j
            if lines[i] != orig[i] or routing[j] != initial_routing[j] or e in path:
                path.add(e)
                if geo.at[e, "down"]:
                    path.add(geo.at[e, "down"])
        delta = v["bed"][-1] - base["bed"][-1]
        for e in IDS:
            j = e - 626
            if e not in path and any(
                (x[:, j] != base[k][:, j]).any() for k, x in v.items()
            ):
                mask = np.logical_or.reduce(
                    [x[:, j] != base[k][:, j] for k, x in v.items()]
                )
                t = np.argmax(abs(v["peak"][:, j] - base["peak"][:, j]))
                off.append(
                    {
                        "case": name,
                        "element": e,
                        "first": DATES[mask.argmax()].date(),
                        "duration": largest(
                            v["previous"][:, j] - base["previous"][:, j]
                        ),
                        "date": DATES[t].date(),
                        "before": base["peak"][t, j],
                        "after": v["peak"][t, j],
                        "fresh_a": base["fresh"][:, j].sum(),
                        "fresh_b": v["fresh"][:, j].sum(),
                    }
                )
        if name == "held":
            assert not any(row["case"] == name for row in off)
        for i in np.argsort(-abs(delta))[:10]:
            if delta[i]:
                moved.append(
                    {
                        "case": name,
                        "element": IDS[i],
                        "before": base["bed"][-1, i],
                        "after": v["bed"][-1, i],
                        "delta": delta[i],
                    }
                )
        for e in [0, 840, 858, 910, 912, 950]:
            a, b = (
                (base_net, net)
                if not e
                else [{k: x[:, e - 626] for k, x in d.items()} for d in (base, v)]
            )
            for window, (lo, hi) in WINDOWS.items():
                sl = DATES.slice_indexer(lo, hi)
                t = sl.start + b["peak"][sl].argmax()
                row = {
                    "case": name,
                    "element": e,
                    "window": window,
                    "date": DATES[t].date(),
                    "seconds": b["seconds"][t],
                    "opening": b["bed"][sl.start] - b["gain"][sl.start],
                }
                row.update(
                    {
                        k: total(k, x[sl])
                        for k, x in b.items()
                        if k not in ["seconds", "previous"]
                    }
                )
                rows.append(row)
            if name == cases[0] or e not in [0, 910]:
                continue
            for k in b:
                if k in ["previous", "bed_hill", "bed_channel", "dry"]:
                    continue
                i = np.argmax(abs(b[k] - a[k]))
                extremes.append(
                    {
                        "case": name,
                        "element": e,
                        "quantity": k,
                        "date": DATES[i].date(),
                        "before": a[k][i],
                        "after": b[k][i],
                        "delta": b[k][i] - a[k][i],
                        "period_a": total(k, a[k]) if k != "seconds" else None,
                        "period_b": total(k, b[k]) if k != "seconds" else None,
                    }
                )
    for file, records in [
        ("classes", classes),
        ("budgets", rows),
        ("checks", checks),
        ("extremes", extremes),
        ("offpath", off),
        ("displacement", moved),
    ]:
        pd.DataFrame(records).to_csv(
            root / (file + ".csv"), index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    report(
        Path(sys.argv[1]),
        sys.argv[2:]
        or ["noop", "precision", "single", "joined", "all15", "all30", "held"],
    )
