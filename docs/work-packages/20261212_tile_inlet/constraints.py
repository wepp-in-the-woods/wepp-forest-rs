"""B2 free-drain geometry comparisons and outlet-state sensitivity."""
import csv
from datetime import date, timedelta
from itertools import product
from math import fsum, isclose
from pathlib import Path
import shutil
import subprocess
import sys

from b2_steps import check
from ceiling import bound, full_rate

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
from replay_tile import ENV, balance_errors, run, tile_pairs


def replay(forest, native, steps, case, mode, depth, spacing):
    folder = case / mode
    runs = folder / "runs"
    shutil.copytree(forest / "docs/ablation/20261207_tile_drain_hydraulics/artifacts/repro/inputs", runs)
    (folder / "output").mkdir()
    if mode == "hourly":
        (runs / "wepp_ui.txt").touch()
    man = runs / "p2.man"
    original = "1.0 0.02 0.10 10.0"
    text = man.read_text()
    assert text.count(original) == 1
    man.write_text(text.replace(original, f"{depth} 0.02 0.10 {spacing}"))
    with (folder / "forest.log").open("x") as log:
        subprocess.run([native], cwd=runs, env=ENV, stdout=log,
                       input=(runs / "p2.run").read_text(), text=True, check=True)
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (folder / "forest.log").read_text()
    rows = run(folder)
    check(mode, case, case, ENV, depth, spacing, steps)
    maximum = bound(case, mode, depth, spacing, steps / "reference")
    assert 0 < max(r["tile_mm"] for r in rows) <= maximum + 1e-5
    return rows, maximum


def diagnostics(folder, rows):
    # Preserve both integration limits. Record failures for investigation
    # while still checking every independent geometry and identical-input step.
    pairs = tile_pairs(folder, rows)
    first = next(p for p in pairs if p[0])
    peak = max(pairs)
    errors, _ = balance_errors(rows)
    worst = max(map(abs, errors))
    total = fsum(errors)
    wat_ok = peak[0] <= .00501
    water_ok = worst < .001 and abs(total) < .05
    print(folder.parent.name, folder.name, "WAT", "PASS" if wat_ok else "FAIL",
          "water", "PASS" if water_ok else "FAIL")
    return [*first[1][1:], *first[2:], *peak[1][1:], *peak[2:], round(peak[0], 9),
            *(round(fsum(p[i] for p in pairs), 8) for i in (2, 3)),
            round(worst, 9), round(total, 9), wat_ok, water_ok]


def interior(states, setting, buffer):
    """Keep dates with the same recorded setting throughout ±buffer days."""
    for i in range(buffer, len(states)-buffer):
        if all(s == setting for s in states[i-buffer:i+buffer+1]):
            yield i


def score(rows, targets, groups, maximum):
    series = {}
    for i, r in enumerate(rows):
        day = date(2014, 1, 1) + timedelta(days=i)
        assert (r["ofe"], r["simulation_year"]+2013, r["julian_day"]) == (
            1, day.year, day.timetuple().tm_yday)
        series[day.isoformat()] = r
    pairs = []
    for t in targets:
        r = series[t["date"]]
        assert abs(float(t["precip_mm"]) - r["precipitation_mm"]) < .0051
        pairs.append((t["date"], float(t["tile_mm"]), r["tile_mm"]))
    for name, indices in groups.items():
        subset = [pairs[i] for i in indices]
        positive = [(obs, sim) for _, obs, sim in subset if obs > 0]
        low = sum(sim < .5*obs for obs, sim in positive)
        high = sum(sim > 1.5*obs for obs, sim in positive)
        first = next(row for row in subset if row[1] != row[2])
        peak = max(subset, key=lambda row: abs(row[1]-row[2]))
        yield [name, len(subset), *(round(fsum(r[i] for r in subset), 6) for i in (1, 2)),
               len(positive), low, len(positive)-low-high, high, sum(sim == 0 for _, sim in positive),
               sum(obs > maximum for obs, _ in positive), sum(obs > 2*maximum for obs, _ in positive),
               *first, *peak]


def main():
    forest, native, steps, dest = (Path(x).resolve() for x in sys.argv[1:])
    dest.mkdir()
    region = forest / "docs/work-packages/20261206_weppwq_measured_fields/regional/eastern-corn-belt"
    with (region / "daily-targets.csv").open() as stream:
        targets = list(csv.DictReader(stream))
    assert len(targets) == 1096
    assert all(t["date"] == (date(2015, 10, 1)+timedelta(days=i)).isoformat()
               for i, t in enumerate(targets))
    states = [t["inferred_drain_state"] for t in targets]
    groups = {"all": range(len(states)), "change": list(interior(states, "change", 0))}
    for setting in ("open", "closed"):
        for buffer in (0, 7, 30):
            groups[f"{setting}_{buffer}"] = list(interior(states, setting, buffer))
    assert [len(groups[g]) for g in ("open_0", "closed_0", "change")] == [642, 446, 8]
    peak = max(float(targets[i]["tile_mm"]) for i in groups["open_0"])
    assert peak < 20
    with (dest / "scores.csv").open("x") as out, (dest / "checks.csv").open("x") as log:
        checks = csv.writer(log, lineterminator="\n")
        checks.writerow("depth_m spacing_m mode first_year first_day first_wat_mm first_rust_mm "
                        "peak_year peak_day peak_wat_mm peak_rust_mm gap_mm wat_mm rust_mm "
                        "max_abs_balance_mm total_balance_mm wat_pass water_pass".split())
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("depth_m spacing_m mode max_mm_day group days obs_mm sim_mm positive low within high "
                        "missed over_max over_twice first first_obs_mm first_sim_mm peak peak_obs_mm peak_sim_mm".split())
        for depth, spacing in product((1.0, .9), (10.0, 15.2)):
            case = dest / f"{depth}-{spacing}"
            # Effective full-column conductivity required under sustained saturation.
            needed = peak / full_rate(1., depth, spacing)
            print(case.name, "K mm/h at half and full open peak", needed/2, needed)
            rates = []
            for mode in ("daily", "hourly"):
                rows, maximum = replay(forest, native, steps, case, mode, depth, spacing)
                checks.writerow([depth, spacing, mode, *diagnostics(case / mode, rows)])
                log.flush()
                rates.append(maximum)
                for row in score(rows, targets, groups, maximum):
                    writer.writerow([depth, spacing, mode, round(maximum, 6), *row])
                out.flush()
            assert isclose(*rates, abs_tol=1e-5)


if __name__ == "__main__":
    main()
