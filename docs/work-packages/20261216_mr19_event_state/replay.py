"""Run from the repository root after cargo build --release --locked."""

import csv
import subprocess
import sys
import tempfile
from pathlib import Path

binary = Path("target/release/wepp-forest-rs").resolve()
case = Path("examples/run-files").resolve()
fixture = Path("tests/fixtures/climate/midnight.cli").read_text().splitlines()


def run(*args):
    return subprocess.check_output([binary, *args])


def replay(root, observed):
    root.mkdir()
    # Channel weather is identical and dry. Vary only hillslope rain.
    hill = (case / "p1.run.toml").read_text()
    channel = (case / "pw0.run.toml").read_text()
    hill = hill.replace("../delicate-game", str(case.parent / "delicate-game"))
    channel = channel.replace("../delicate-game", str(case.parent / "delicate-game"))
    channel = channel.replace("../../tests", str(Path("tests").resolve()))
    for name in ("pw0.str", "pw0.chn", "pw0.slp", "chan.inp"):
        (root / name).write_bytes((case / name).read_bytes())

    dry = fixture[:15]
    dry[1] = "1 0 0"
    points = fixture.copy()
    dates = (case / "p1.cli").read_text().splitlines()[15:]
    for j, row in enumerate(dates, 1):
        date = " ".join(row.split()[:3])
        dry.append(f"{date} 0 0 0 0 11 1 180 2 170 -2")
        if j > 2:
            # A stronger pulse exercises both the hourly HBP and reach.
            rain = {59: ["23.5 0", "24 40"], 60: ["0 0", "0.5 40"]}.get(j, [])
            points.append(f"{date} {len(rain)} 11 1 180 2 170 -2")
            points.extend(rain)
    (root / "p1.cli").write_text("\n".join(dry) + "\n")
    if observed:
        (root / "observed.cli").write_text("\n".join(points) + "\n")
        hill = hill.replace("p1.cli", "observed.cli")
    else:
        for day, start, duration, depth in [
            (1, 84600, 3600, 7.2),
            (2, 2700, 900, 2),
            (59, 84600, 3600, 80),
        ]:
            hill += f"""
[[inputs.rain_events]]
start_day = {day}
start_s = {start}
duration_s = {duration}
depth_mm = {depth}
"""
    h, w, out = root / "p1.run.toml", root / "pw0.run.toml", root / "output"
    h.write_text(hill)
    w.write_text(channel)
    daily = run("run", h)
    run("hillslopes", out, h)
    boundary = run("pass-boundary", w)
    run("watershed", w, out)
    return {
        "daily": daily,
        "boundary": boundary,
        **{p.name: p.read_bytes() for p in out.glob("*.csv")},
    }


with tempfile.TemporaryDirectory() as work:
    actual = replay(Path(work) / "events", False)
    reference = replay(Path(work) / "observations", True)
    assert actual.keys() == reference.keys()
    for name, data in actual.items():
        assert data == reference[name], name
        print(name, len(data.splitlines()) - 1, "matching rows")
    for name, fields in [
        ("daily", ("precipitation_mm", "runoff_mm")),
        ("boundary", ("surface_m3", "sediment_kg")),
        ("sediment_budget.csv", ("outlet_kg", "water_residual_m3")),
    ]:
        rows = list(csv.DictReader(actual[name].decode().splitlines()))
        assert len(rows) == 365
        for field in fields:
            values = [float(r[field]) for r in rows]
            print(field, "days 59 and 60", values[58:60], "total", sum(values))
            if field != "water_residual_m3":
                assert min(values[58:60]) > 0
    steps = csv.DictReader(actual["sediment_steps.csv"].decode().splitlines())
    first = next(r for r in steps if any(float(r[f"class{i}_kg"]) > 0 for i in range(1, 6)))
    print("First outlet sediment", first)
    if len(sys.argv) == 2:
        # Isolate channel behavior by giving the parent the same hourly pass.
        old = Path(work) / "parent"
        subprocess.run([sys.argv[1], "watershed", Path(work) / "events/pw0.run.toml", old],
                       check=True)
        for name in ("sediment_steps.csv", "bed_storage.csv", "sediment_budget.csv"):
            assert (old / name).read_bytes() == actual[name], name
            print("Same pass matches parent routing", name)
