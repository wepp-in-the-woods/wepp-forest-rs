"""Run from the repo root using Python with PyArrow and a new output directory."""

import argparse
import csv
import math
import os
from pathlib import Path
import subprocess
import sys

import pyarrow.parquet as pq

sys.path.insert(0, str(Path("tools").resolve()))
from replay_wq import FOREST, stage, stage_control

ENV = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def event(day, start, duration, depth):
    return f"""
[[inputs.rain_events]]
start_day = {day}
start_s = {start}
duration_s = {duration}
depth_mm = {depth}
"""


def quality(binary, folder, stem, label, pulses, trace_day, *, harvest=False, config=None):
    runs = folder / "runs"
    out = folder / label
    out.mkdir()
    deck = runs / f"{label}.run.toml"
    deck.write_text(stage_control(runs / f"{stem}.run").read_text() + pulses)
    shard = f"H{stem[1:]}.hbp"
    commands = {
        "daily.csv": ["run", deck, "--trace", "1", str(trace_day)],
        shard: ["write-pass", deck, stem[1:]],
    }
    if label == "late":
        commands["recovery.csv"] = ["run", deck, "--trace", "1", str(trace_day + 1)]
    if harvest:
        commands["harvest.csv"] = ["run", deck, "--output", "harvest"]
    for name, cmd in commands.items():
        budget = out / (name + ".ledger")
        env = dict(ENV, WEPP_WQ_CONFIG=config or stem + ".wq", WEPP_WQ_BUDGET_FILE=str(budget))
        with (out / name).open("wb") as stream, (out / (name + ".log")).open("wb") as log:
            subprocess.run([binary, *cmd], stdout=stream, stderr=log, cwd=runs, env=env, check=True)
        if budget.read_bytes() != (out / "daily.csv.ledger").read_bytes():
            raise ValueError(f"{label}: chemistry depends on output mode {name}")
    with (out / shard).open("rb") as stream:
        header = stream.read(12)
    if header != b"WFPHBP01\x02\x00\x02\x00":
        raise ValueError("expected regenerated HBP 2.2")
    ledger = rows(out / "daily.csv.ledger")
    print(label, len(ledger), "species rows, maximum absolute residual kg/ha",
          max(abs(float(r["residual"])) for r in ledger))
    return out, ledger


def grain(binary, folder):
    schedule = folder / "runs/manage"
    original = schedule.read_text()
    if original.count("2007 2 28 ") != 3:
        raise ValueError("expected three operations")
    crossing = event(236, 84600, 3600, 80)
    split = event(236, 84600, 1800, 40) + event(237, 0, 1800, 40)
    schedule.write_text(original.replace("2007 2 28 ", "2005 8 25 "))
    main, ledger = quality(binary, folder, "p1", "harvest", crossing, 237, harvest=True)
    other, _ = quality(binary, folder, "p1", "split", split, 237, harvest=True)
    for name in ["daily.csv", "daily.csv.ledger", "harvest.csv"]:
        if (main / name).read_bytes() != (other / name).read_bytes():
            raise ValueError(f"split changed {name}")
    harvests = [r for r in rows(main / "harvest.csv")
                if (r["simulation_year"], r["julian_day"]) == ("1", "237")]
    if len(harvests) != 1 or harvests[0]["operation"] != "grain":
        raise ValueError(harvests)
    print("grain kg/m2", harvests[0]["harvested_kg_m2"])
    runs = folder / "runs"
    (runs / "later-manage").write_text(original.replace("2007 2 28 ", "2005 8 26 "))
    (runs / "later.wq").write_text((runs / "p1.wq").read_text().replace('"manage"', '"later-manage"'))
    _, control = quality(binary, folder, "p1", "later", crossing, 237,
                         harvest=True, config="later.wq")
    if len(ledger) != 1095 * 3 or len(control) != len(ledger) or ledger[:236*3] != control[:236*3]:
        raise ValueError("unexpected history or future operation changed earlier stocks")
    treatment = [(1, 2, 4.), (2, 2, 1.), (3, 1, 1.)]
    quiet = [(s, 0, 0.) for s in (1, 2, 3)]
    for day in (237, 238):
        for label, data, applied_on in [("harvest", ledger, 237), ("later", control, 238)]:
            values = [(int(r["species"]), int(r["operations"]), float(r["applied"]))
                      for r in data if r["year"] == "2005" and int(r["julian_day"]) == day]
            expected = treatment if day == applied_on else quiet
            if sorted(values) != expected:
                raise ValueError((label, day, values))


def receiver(binary, folder):
    out, ledger = quality(binary, folder, "p11", "late", event(180, 82800, 3600, 72), 180)
    daily = rows(out / "daily.csv")
    if len(ledger) != 1096 * 3 * 3 or len(daily) != 1096 * 3:
        raise ValueError("incomplete connected history")
    # The first two tokens in the fixture are the id and name. Value 6 is mg/L.
    limit = float((folder / "runs/pest").read_text().splitlines()[10].split()[7])
    if (out / "daily.csv").read_bytes() != (out / "recovery.csv").read_bytes():
        raise ValueError("changing trace day changed daily results")
    valid = True
    sent_total = received_total = 0.
    for j in ("180", "181"):
        sites = {r["ofe"]: r for r in ledger if r["year"] == "2000" and r["julian_day"] == j
                 and r["species"] == "3"}
        source, dest = sites["1"], sites["2"]
        water, = [r for r in daily if r["simulation_year"] == "1" and r["julian_day"] == j
                  and r["ofe"] == "2"]
        sent = float(source["runoff"]) * float(source["area_ha"])
        mass = float(dest["surface_in"]) * float(dest["area_ha"])
        volume = float(water["surface_runon_mm"]) * 10 * float(dest["area_ha"])
        sent_total += sent
        received_total += mass
        bound = limit * volume / 1000
        print(j, "sent kg", sent, "received kg", mass, "accepted m3", volume,
              "maximum dissolved kg", bound)
        # Allow f32 rounding of accepted depth and its conversion to mm in WAT.
        valid &= 0 <= mass <= bound * (1 + 2 * 2**-23)
    # The link opens and ends empty. The sending and receiving areas differ.
    # Use the existing relative link tolerance from tools/replay_wq.py.
    if sent_total <= 0 or not math.isclose(sent_total, received_total, rel_tol=1e-12):
        raise ValueError(("unreconciled two-day transfer", sent_total, received_total))
    return valid


def thaw(binary, folder):
    archived = "agriculture/corn-soybean-wheat-alfalfa-4yrs-consv-till/p2.run"
    subprocess.run([sys.executable, "-B", "tools/stage_hillslope.py", archived, folder], check=True)
    deck = stage_control(folder / "runs/p2.run")
    for name, forcing in [("dry", ""), ("thaw", event(4, 82800, 7200, 6))]:
        path = folder / f"runs/{name}.toml"
        path.write_text(deck.read_text() + forcing)
        out = folder / name
        with (folder / f"{name}.log").open("wb") as log:
            subprocess.run([binary, "hillslopes", out, "--write-pass", "2", path],
                           env=ENV, stderr=log, check=True)
        cols = ["year", "julian", "P", "RM", "Snow-Water", "frozwt", "Total-Soil Water", "QOFE"]
        data = pq.read_table(out / "interchange/H.wat.parquet", columns=cols).to_pylist()
        if len(data) != 2556:
            raise ValueError("incomplete frost history")
        print(name, "days 4–6 mm", [(r["P"], r["RM"], r["Snow-Water"], r["frozwt"])
                                   for r in data[3:6]])
        if name == "thaw" and not (data[3]["P"] == data[4]["P"] == 3
                                   and data[3]["frozwt"] > data[4]["frozwt"] > 0):
            raise ValueError("expected a crossing with thaw")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--forest", type=Path, default=Path("/workdir/wepp-forest"))
    parser.add_argument("--binary", type=Path, default=Path("target/release/wepp-forest-rs"))
    parser.add_argument("--verify", action="store_true", help="enforce the receiving solubility bound")
    args = parser.parse_args()
    binary, root = args.binary.resolve(), args.output.resolve()
    root.mkdir()
    print("WQ fixture revision", FOREST)
    stage(root / "cases", args.forest.resolve())
    grain(binary, root / "cases/annual")
    ok = receiver(binary, root / "cases/multi")
    thaw(binary, root / "ice")
    if not ok:
        print("OFE 2 dissolved pesticide exceeds the solubility bound on accepted water")
        if args.verify:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
