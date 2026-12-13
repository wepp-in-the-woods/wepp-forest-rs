"""Diagnostic placement budgets, conditional on observed coarse C loss."""
import csv
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DRY = 13_800 / 6  # mg residue/kg of whole profile
C, N = DRY * 0.422, DRY * 0.0145
CONTROL = 6.3
DAYS = 63


def read(name):
    with (HERE / name).open() as f:
        return list(csv.DictReader(f))


def n_left(carbon, release):
    if release == "proportional":
        return carbon
    # Limiting case in which the selected fraction leaves first.
    # The rest retains its initial ratio. No new N is added to coarse residue.
    soluble_c, soluble_n = {"water_first": (.178, .472), "nds_first": (.39, .71)}[release]
    if carbon >= 1 - soluble_c:
        return 1 - (1 - carbon) * soluble_n / soluble_c
    return carbon * (1 - soluble_n) / (1 - soluble_c)


def inputs(rows, release, efficiency, turnover, opening, forcing):
    c0 = n0 = 1.
    day = 0
    for row in rows:
        c1 = carbon_left(row, forcing)
        assert int(row["day"]) == day + 21
        step = (c0 - c1) / 21
        for i in range(21):
            day += 1
            left = c1 + (20 - i) * step
            n1 = n_left(left, release)
            assert 0 <= n1 <= n0 <= 1
            yield day, opening, C * step, N * (n0 - n1), efficiency, turnover, CONTROL / DAYS
            n0 = n1
        c0 = c1


def carbon_left(row, forcing):
    if forcing == "measured_c":
        return float(row["coarse_c_pct"]) / 100
    # Independent of the carbon tracer trajectory. Fit a first-order curve
    # to the final dry mass, then interpolate linearly within each interval.
    final = {"surface": 0.64, "incorporated": 0.19}[row["placement"]]
    return final ** (int(row["day"]) / DAYS)


def score(observed, simulated):
    assert observed > 0
    error = abs(simulated / observed - 1)
    return [f"{x:.6f}" for x in (observed, simulated, error)] + [int(error <= .5)]


def run(forcing, writer, fits):
    columns = read("columns.csv")
    cases = []
    lines = []
    for placement in ("surface", "incorporated"):
        rows = [r for r in columns if r["placement"] == placement]
        for release in ("proportional", "water_first", "nds_first"):
            for efficiency, turnover in [(0., 0.)] + [(.4, k / 1000) for k in range(101)]:
                for opening in (0., 10., 20.):
                    cases.append((placement, release, efficiency, turnover, opening, rows))
                    lines.extend(" ".join(map(str, v)) for v in inputs(rows, release, efficiency, turnover, opening, forcing))
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "column"
        subprocess.run(["rustc", "--edition=2024", "-Adead_code", "-O", HERE / "column.rs", "-o", exe], check=True)
        result = subprocess.check_output([exe], input="\n".join(lines), text=True)
    out = iter(result.splitlines())
    scores = {}
    for placement, release, efficiency, turnover, opening, rows in cases:
        results = []
        for row in rows:
            respired, gain = map(float, next(out).split())
            assert math.isfinite(respired) and math.isfinite(gain)
            day = row["day"]
            n_pct = 100 * n_left(carbon_left(row, forcing), release)
            results.append([day, "coarse_n_pct"] + score(float(row["coarse_n_pct"]), n_pct))
            results.append([day, "mineralized_c_pct"] + score(float(row["mineralized_c_pct"]), 100 * respired / C))
            if row["nitrate_gain_mg_kg"]:
                results.append([day, "nitrate_gain_mg_kg"] + score(float(row["nitrate_gain_mg_kg"]), gain))
        assert len(results) == 7
        scores[placement, release, efficiency, turnover, opening] = results
    assert next(out, None) is None
    for release in ("proportional", "water_first", "nds_first"):
        # Fit only the incorporated nitrate endpoint at the middle opening inventory.
        rates = [k / 1000 for k in range(101)]
        if forcing == "measured_c":
            fits[release] = min(rates, key=lambda k: float(scores["incorporated", release, .4, k, 10.][-1][-2]))
        best = fits[release]
        for opening in (0., 10., 20.):
            feasible = [k for k in rates if all(r[-1] for placement in ("surface", "incorporated")
                        for r in scores[placement, release, .4, k, opening])]
            print(forcing, release, "initial", opening, "fit", best, "all pass", feasible, file=sys.stderr)
            if opening != 10.:  # Full grid feasibility is printed separately.
                continue
            for efficiency, turnover in [(0., 0.), (.4, 0.), (.4, .05), (.4, best)]:
                for placement in ("surface", "incorporated"):
                    key = placement, release, efficiency, turnover, opening
                    for row in scores[key]:
                        writer.writerow([forcing, *key, *row])


if __name__ == "__main__":
    fits = {}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("forcing,placement,release,efficiency,turnover,opening,day,quantity,observed,simulated,relative_error,pass".split(","))
    run("measured_c", writer, fits)
    run("dry_mass", writer, fits)
    for i, row in enumerate(read("wheat.csv")):
        initial = int(row["initial_n_lb_ac"])
        predicted = initial * int(row["buried_weight_lb_ac"]) / 3800
        writer.writerow(["observed_mass", "buried_wheat", "proportional", "", "", "", "", f"retained_n_lb_ac_{initial}_sample_{i%5+1}"]
                        + score(float(row["buried_n_lb_ac"]), predicted))
