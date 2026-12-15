"""Full-history tile checks. Run after cargo build --release --locked."""
from convert_run import stage_control
import argparse
import math
import os
from pathlib import Path
import shutil
import subprocess

from replay_wq import ROOT, audit, read_rows, stage

BINARY = ROOT / "target/release/wepp-forest-rs"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}


def run(folder, stem="p2", quality=False, passes=False):
    runs = folder / "runs"
    env = ENV.copy()
    if quality:
        env.update(WEPP_WQ_CONFIG=str(runs / (stem + ".wq")))
    control = stage_control(runs / (stem + ".run"))
    for output, args in [("daily.csv", ["run", control]),
                         ("port.hbp", ["write-pass", control, stem[1:]]),
                         ("boundary.csv", ["run", control, "--output", "boundary"])]:
        if quality:
            ledger = "ledger.csv" if output == "daily.csv" else output + ".ledger"
            env.update(WEPP_WQ_BUDGET_FILE=str(folder / ledger))
        with (folder / output).open("xb") as stream:
            subprocess.run([BINARY, *args], cwd=runs, env=env, stdout=stream, check=True)
        if quality and output != "daily.csv":
            assert (folder / ledger).read_bytes() == (folder / "ledger.csv").read_bytes()
        if not passes:
            break
    rows = list(read_rows(folder / "daily.csv"))
    if passes:
        volumes = {}
        for row in rows:
            area = 90000 if stem == "p2" else [7.2, 3.6, 3.6][int(row["ofe"])-1]*33.8
            key = row["simulation_year"] + (2013 if stem == "p2" else 1999), row["julian_day"]
            volumes[key] = volumes.get(key, 0) + row["tile_mm"] * area / 1000
        for row in read_rows(folder / "boundary.csv"):
            assert math.isclose(volumes.pop((row["year"], row["day"])), row["tile_m3"], rel_tol=4e-7)
        assert not volumes
    return rows


def tile_pairs(folder, rows):
    with (folder / "output/H2.wat.dat").open() as stream:
        header = next(line.split() for line in stream if line.split()[:3] == ["OFE", "J", "Y"])
        native = {(int(v[0]), int(v[2]), int(v[1])): float(v[header.index("Tile")])
                  for line in stream if (v := line.split())[:1] == ["1"]}
    assert len(rows) == len(native) == 1826
    pairs = []
    for row in rows:
        key = int(row["ofe"]), int(row["simulation_year"])+2013, int(row["julian_day"])
        a, b = native.pop(key), row.get("tile_mm", 0)
        pairs.append((abs(a-b), key, a, b))
        assert 0 <= b <= 20.00001
    assert not native
    return pairs


def compare(folder, rows):
    pairs = tile_pairs(folder, rows)
    print(folder.name, "tile mm first", next((p for p in pairs if p[0]), None),
          "peak", max(pairs), "totals", *(math.fsum(p[i] for p in pairs) for i in (2, 3)))
    assert max(pairs)[0] <= 0.00501


def balance_errors(rows):
    errors = []
    traces = []
    for r in rows:
        supply = sum(r[k+"_mm"] for k in ("precipitation", "surface_runon", "subsurface_runon"))
        losses = sum(r[k+"_mm"] for k in ("qofe", "lateral_flow", "tile", "transpiration",
                                          "evaporation", "deep_percolation"))
        traces.append(r["winter_trace_mm"])
        errors.append(supply-losses-r["storage_change_mm"]-traces[-1])
    return errors, traces


def water(rows):
    errors, traces = balance_errors(rows)
    print("water mm peak and sum", max(map(abs, errors)), math.fsum(errors), "trace", math.fsum(traces))
    assert max(map(abs, errors)) < 0.001 and abs(math.fsum(errors)) < 0.05


def chemistry(folder, first, years, planes):
    ledger = audit(folder, first, years, planes, 3)
    chemical = [r for k, r in ledger.items() if k[-1] == 3]
    assert all(r["opening"] == 0 for r in chemical[:planes])
    assert sum(r["applied"] for r in chemical) == (1 if planes == 3 else 0.75)
    assert all(r["tile"] == 0 for r in chemical if (r["year"], r["julian_day"]) <
               ((2000, 44) if planes == 3 else (2017, 159)))
    for i in range(1, planes+1):
        loads = [math.fsum(r["tile"]*r["area_ha"] for k, r in ledger.items()
                           if k[0] == i and k[-1] == s) for s in (1, 2, 3)]
        print(folder.name, i, "kg N P pesticide", loads)
        assert min(loads[:2]) > 0 and (i != 1 or loads[2] > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    root = args.dest.resolve()
    root.mkdir()
    fixtures = args.forest / "docs/ablation/20261207_tile_drain_hydraulics/artifacts/repro/inputs"
    for name in ("daily", "hourly", "disabled", "rotation"):
        folder = root / name
        runs = folder / "runs"
        shutil.copytree(fixtures, runs)
        (folder / "output").mkdir()
        if name == "hourly":
            (runs / "wepp_ui.txt").touch()
        if name in ("disabled", "rotation"):
            man = runs / "p2.man"
            lines = man.read_text().splitlines()
            for phase in range(1, 11):
                idx = lines.index("Phase"+str(phase))+8
                assert lines[idx] == "1"
                if name == "disabled" or phase in (3, 4):
                    lines[idx] = "0"
                elif phase in (5, 6):
                    lines[idx] = "2"
            if name == "rotation":
                start = lines.index("Tile")
                lines[start-1] = "2"
                lines[start+6:start+6] = ["Slow", "Limited", "-", "-", "1", "1.0 0.0002 0.10 10.0"]
            man.write_text("\n".join(lines)+"\n")
        with (folder / "forest.log").open("x") as log:
            subprocess.run([args.native.resolve()], cwd=runs, env=ENV, stdout=log,
                           input=(runs / "p2.run").read_text(), text=True, check=True)
        assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (folder / "forest.log").read_text()
        rows = run(folder, passes=name != "disabled")
        compare(folder, rows)
        if name == "rotation":
            limited = max(r["tile_mm"] for r in rows if r["simulation_year"] == 3)
            assert math.isclose(limited, 0.2, rel_tol=1e-6)
        if name == "disabled":
            assert all("tile_mm" not in r for r in rows)
        else:
            water(rows)
            active = {r["simulation_year"] for r in rows if r["tile_mm"] > 0}
            assert active == ({1, 3, 4, 5} if name == "rotation" else {1, 2, 3, 4, 5}), active

    stage(root / "controls", args.forest)
    multi = root / "multi"
    shutil.copytree(root / "controls/multi", multi)
    man = multi / "runs/p11.man"
    text = man.read_text().replace("0 # ndrain", "1 # ndrain\nTile\nFree drainage\n-\n-\n1\n0.35 0.02 0.10 5.0")
    man.write_text(text.replace("0 \t# Drainage Scenario index (drset)", "1"))
    # The original tracer fixture starts with pesticide in foliage and soil.
    # Empty both pools so the dated application is the sole source.
    upstream = multi / "runs/up.chm"
    upstream.write_text(upstream.read_text().replace("foliage_kg_ha = 1", "foliage_kg_ha = 0")
                        .replace("soil_kg_ha = [1, 1, 1, 1, 1]", "soil_kg_ha = [0, 0, 0, 0, 0]"))
    water(run(multi, "p11", quality=True, passes=True))
    chemistry(multi, 2000, 3, 3)
    spray = root / "spray"
    runs = spray / "runs"
    shutil.copytree(root / "hourly/runs", runs)
    for file in ("p2.wq", "p2.chm", "p2.chmmgt", "crop", "pest", "fert", "palouse.air"):
        shutil.copy(root / "controls/indian_spray/runs" / file, runs)
    (runs / "cropReferenceNumbers.dat").write_text("'Corn' 19\n'soybean2' 33\n'WHEATSD' 28\n")
    config = runs / "p2.wq"
    config.write_text(config.read_text().replace(", 0, 0]", "]"))
    daily = root / "daily_spray"
    shutil.copytree(spray, daily)
    (daily / "runs/wepp_ui.txt").unlink()
    for case in (spray, daily):
        water(run(case, quality=True))
        chemistry(case, 2014, 5, 1)
    subprocess.run(["cargo", "test", "--release", "--locked", "--test", "tile_pass",
                    "--", "--ignored", "--nocapture"], cwd=ROOT, check=True,
                   env=dict(ENV, WEPP_TILE_HISTORY=str(root)))


if __name__ == "__main__":
    main()
