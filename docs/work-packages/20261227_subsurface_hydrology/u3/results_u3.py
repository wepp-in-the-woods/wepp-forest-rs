"""Reduce scratch replays to publication tables. Read only completed jobs."""

import io
import math
import sys
from pathlib import Path

import pandas as pd
from replay import PROFILES, digest, directory, fingerprint

# SHA256 of FIXED, SOURCE and WAVE lines in U2 trial order.
PINS = {
    "original": "af26479bd86874911c3d1bb64e75de6d6cd6510dda4ee44d1135eac8192d85d7",
    "bound": "a240551d7627be7a8f22803b1e6d1d9c0ee78c74223300a8b76c8275546519dd",
}
KEY = ["year", "day", "cell", "hour"]


def subset(log, tag, fields):
    return pd.read_csv(
        io.StringIO("".join(x for x in log if x.startswith(tag + ","))),
        names=["tag", *fields.split()],
    ).drop(columns="tag")


def worst(x):
    return x.loc[x.abs().idxmax()]


def costs(name, p):
    wall, cpu, system, rss = p.read_text().splitlines()[-1].split()[-4:]
    return {
        "run": name,
        "wall_s": float(wall),
        "cpu_s": float(cpu) + float(system),
        "rss_kib": int(rss),
    }


def read(root, b, h):
    work = root / "first" / f"{b}-{h}"
    x = pd.read_csv(work / "hour.csv")
    log = (work / "audit").read_text().splitlines(keepends=True)
    day = subset(
        log, "day", "year day cell midnight_direct_m3 midnight_return_m3 tail_m3 rows"
    )
    window = subset(
        log,
        "window",
        "year day cell hour fixed_steps entry_mm direct_mm stock_mm fixed_residual_m3",
    )
    assert window[KEY].equals(x[KEY])
    x = x.join(window.drop(columns=KEY))
    assert x[KEY].iloc[::24, :3].reset_index(drop=True).equals(day[KEY[:3]])
    assert len(day) == 21 * x.cell.max() and len(day) * 24 == len(x)
    assert x[KEY].drop_duplicates().shape[0] == len(x)
    assert x.groupby(KEY[:3]).size().eq(24).all()
    date = pd.to_datetime(
        day.year.astype(str) + day.day.astype(str).str.zfill(3), format="%Y%j"
    )
    carry = day.midnight_direct_m3 + day.midnight_return_m3
    paired = (date + pd.Timedelta(days=1)).isin(date)
    stats = {
        "basin": b,
        "hill": h,
        "cell_days": len(day),
        "hours": len(x),
        "advances": x.steps.sum(),
        "consumer_steps": x.kept.sum(),
        "rows": day.rows.sum(),
        "arrivals": x.arrivals.sum(),
        "departures": x.sent.sum(),
        "interior_departures": x.loc[x.cell < x.cell.max(), "sent"].sum(),
        "midnight": (carry > 0).sum(),
        "paired_carries": ((carry > 0) & paired).sum(),
        "direct_m3": day.midnight_direct_m3.sum(),
        "return_m3": day.midnight_return_m3.sum(),
        "worst_m3": worst(x.residual_m3),
        "signed_m3": math.fsum(x.residual_m3),
        "queue_worst_m3": worst(x.queue_m3),
    }
    changes = {
        "basin": b,
        "hill": h,
        "advances": x.fixed_steps.sum(),
        "entry_mm": worst(x.entry_mm),
        "direct_mm": worst(x.direct_mm),
        "stock_mm": worst(x.stock_mm),
        "worst_m3": worst(x.fixed_residual_m3),
        "signed_m3": math.fsum(x.fixed_residual_m3),
    }
    extremes = []
    for metric in [
        "entry_mm",
        "direct_mm",
        "stock_mm",
        "residual_m3",
        "fixed_residual_m3",
        "queue_m3",
    ]:
        i = x[metric].abs().idxmax()
        extremes.append(
            dict(
                basin=b,
                hill=h,
                metric=metric,
                **{k: int(x.at[i, k]) for k in KEY},
                value=x.at[i, metric],
            )
        )
    return x, stats, changes, extremes


def tables(root):
    out = root / "tables"
    out.mkdir(exist_ok=True)
    budget = []
    changes = []
    extremes = []
    identities = []
    cost = []

    def save(name, rows):
        pd.DataFrame(rows).to_csv(
            out / (name + ".csv"), index=False, float_format="%.12g"
        )

    for b, h in PROFILES:
        home = directory(root, b, h)
        x, stats, delta, peaks = read(root, b, h)
        budget.append(stats)
        changes.append(delta)
        extremes.extend(peaks)
        files = list((home / "hills").rglob("*"))
        identities.append(
            {
                "run": f"{b}-{h}",
                "tapes": fingerprint(home, home.glob("*.bin")),
                "archive_outputs": fingerprint(home, [p for p in files if p.is_file()]),
            }
        )
        cost.append(costs(f"record-{b}-{h}", home / "err"))
        if (b, h) == ("blackwood", 101):
            save("blackwood", x[(x.year == 1997) & (x.day == 2) & (x.cell == 17)])
        if (b, h) == ("blackwood", 561):
            save("storage", x[(x.year == 1996) & (x.day == 366) & (x.cell == 51)])
    for name, value in PINS.items():
        assert digest(root / "first" / name / "audit") == value
    for item in [
        *identities,
        {"run": "synthetic"},
        {"run": "original"},
        {"run": "bound"},
    ]:
        name = item["run"]
        for file in ["hour.csv", "audit"]:
            item[file] = digest(root / "first" / name / file)
            assert digest(root / "repeat" / name / file) == item[file]
        cost.append(costs(name, root / "first" / name / "cost"))
        if name in ["original", "bound", "synthetic"]:
            identities.append(item)
    save("parity", budget)
    save("sensitivity", changes)
    save("extremes", extremes)
    save("identity", identities)
    save("cost", cost)
    save(
        "synthetic",
        pd.read_csv(root / "first/synthetic/hour.csv"),
    )
    inputs = []
    for model in [root / "model", root / "bench/model"]:
        src = model / "src/continuous"
        for p in [
            model / "target/release/wepp-forest-rs",
            model / "Cargo.lock",
            model / "src/main.rs",
            *[
                src / (k + ".rs")
                for k in ["hourly", "wave", "mod", "scheduled", "coupled_soil"]
            ],
            model / "src/event.rs",
            model / "src/event/ponding.rs",
        ]:
            inputs.append(f"{digest(p)}  {p.relative_to(root)}\n")
    (out / "builds.sha256").write_text("".join(inputs))


if __name__ == "__main__":
    tables(Path(sys.argv[1]).resolve())
