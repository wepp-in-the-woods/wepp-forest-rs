"""Run the Rust litter experiment with the archived core and tracer forcings."""
import argparse
import csv
import math
from pathlib import Path
import subprocess
import tempfile

from replay_coupled import ARCHIVE, FOREST, ROOT, trajectory
from replay_residue_carbon import oxidation_rates, PACKAGE
from replay_straw import SCALE, write_csv


def check_baseline(name, rows, fields):
    with (PACKAGE/name).open() as source:
        old = [r for r in csv.DictReader(source) if
               [r[k] for k in ("model", "turnover", "retained", "oxidation")] == ["coupled", "0.05", "0.5", "1"]]
    for prior, current in zip(old, rows, strict=True):
        for key, value in zip(fields, current, strict=True):
            if key in prior:
                if key in ("arm", "phase"):
                    assert prior[key] == value
                else:
                    assert math.isclose(float(prior[key]), float(value), abs_tol=1e-8, rel_tol=1e-8), (key, prior, value)


def turnover_screen(folder, required, daily_rate):
    # Approximate high minus low straw differences read from Fig. 3b of
    # Qiu et al. (2015), doi:10.1080/00103624.2015.1044112. Shared day 0.
    points = [(0, 0), (1, 0), (3, 2), (7, 8), (14, 12), (21, 10),
              (28, 8), (42, 8), (56, 7)]
    write_csv(folder/"biomass.csv", ["day", "approx_high_minus_low"], points)
    openings = [lo + (hi-lo)*(day-start)/(end-start)
                for (start, lo), (end, hi) in zip(points, points[1:])
                for day in range(start, end)]
    assert len(openings) == 56
    rows = []
    for curve, mean in [("interpolated", sum(openings)/56), ("constant_peak", 12.)]:
        for retained in [.5, 1.]:
            amount = 56*mean*daily_rate*retained
            rows.append([curve, retained, mean, required/(56*daily_rate*retained),
                         required, amount, required-amount])
    write_csv(folder/"turnover.csv", ("curve retained mean_live needed_mean_live "
              "target_nonliving predicted_nonliving gap").split(), rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    folder = args.destination.resolve()
    folder.mkdir(parents=True)

    def archive(name):
        data = subprocess.check_output(["git", "-C", args.forest, "show",
                                        FOREST+":"+ARCHIVE+"oxygen/"+name+".csv"], text=True)
        return list(csv.reader(data.splitlines()))[1:]

    straw, tracer = archive("straw-phase"), archive("tracer-wheat")
    maize, wheat, contrasts, scarce = [], [], [], []
    common = "mode lignin".split()
    final = "remaining_c live_c live_n limited_days turnover_c".split()
    mf = common + ("arm phase observed_increment_c respiration_c observed_gas gas "
                   "observed_no3 no3 nh4 nh3 day13_no3").split() + final
    wf = common + ("dose observed_live14 live14 observed_live56 live56 observed_org org "
                   "observed_mineral mineral nh3").split() + final
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        rates = oxidation_rates(scratch)
        exe = scratch/"probe"
        cmd = ["rustc", "--edition=2024", "-Adead_code", ROOT/"tools/litter_probe.rs", "-o", exe]
        subprocess.run(cmd+["--test"], check=True)
        subprocess.run([exe], check=True)
        subprocess.run(cmd+["-O"], check=True)
        for mode in ["base", "limit", "split", "split_limit", "limit_net",
                     "split_limit_net", "limit_net_flex", "split_limit_net_flex"]:
            for lignin in ([.06, .12, .18] if "split" in mode else [0.]):
                def core(scale, soc, opening, temp, wet, count, mass, n, nh4, **flags):
                    with subprocess.Popen([exe, mode, str(lignin)], stdin=subprocess.PIPE,
                                          stdout=subprocess.PIPE, text=True) as probe:
                        days = trajectory(probe, None, scale, soc, opening, [(temp, wet)]*count,
                                          mass, n*mass, nh4, oxidation=rates(temp, 1, scale*80),
                                          litter=True, **flags)
                        probe.stdin.close()
                        assert probe.wait() == 0
                    return days, [*days[-1][8:11], sum(d[11] for d in days), days[-1][12]]

                for arm, mass in zip(["nitrate", "low", "medium", "high"], [0, 1000, 2500, 5000]):
                    days, stocks = core(SCALE, 1.8, 92, 20, .67, 30, mass, .0078, .5, sample=True)
                    obs = [r for r in straw if r[0] == arm]
                    for phase, ref in zip([days[:13], days[13:]], obs, strict=True):
                        baseline = next(r[2] for r in straw if r[0] == "nitrate" and r[1] == ref[1])
                        maize.append([mode, lignin, arm, ref[1], float(ref[2])-float(baseline),
                                      sum(d[5] for d in phase), ref[3], sum(d[0] for d in phase),
                                      ref[5], days[-1][1], days[-1][7], days[-1][6], days[12][1], *stocks])
                # Synthetic low-N counterpart at otherwise identical high straw.
                days, stocks = core(SCALE, 1.8, 5, 20, .67, 30, 5000, .0078, .5, sample=True)
                scarce.append([mode, lignin, sum(d[5] for d in days), days[-1][1], *stocks])
                histories = []
                for dose, d14, d56, org, _, mineral, _ in tracer:
                    days, stocks = core(1, 1.24, 92.9, 18, .5, 56, float(dose)/.44, .0095, 1.3, tracer=True)
                    histories.append(days)
                    wheat.append([mode, lignin, dose, d14, days[13][2], d56, days[-1][2], org,
                                  days[-1][3], mineral, days[-1][4], days[-1][6], *stocks])

                # The opening fertilizer label in living and organic pools
                # cancels only under a shared pre-incubation history.
                low, high = histories[0], histories[-1]
                live = [h[2] - l[2] for h, l in zip(high, low, strict=True)]
                organic = high[-1][3] - low[-1][3]
                mineral = high[-1][4] - low[-1][4]
                mean_live = sum(live[:-1])/56  # includes day-zero difference of zero
                turnover = .05 * 2**(-.2) * (.5/.6)
                assert abs(organic-live[-1] - .5*turnover*56*mean_live) < 1e-9
                contrasts.append([mode, lignin, live[13], live[-1], organic, mineral,
                                  organic-live[-1], mean_live, max(live),
                                  high[13][10]-low[13][10], high[-1][10]-low[-1][10]])

    def delta(i):
        return float(tracer[-1][i])-float(tracer[0][i])
    # Fig. 3a total microbial N, approximate high minus low at days 14 and 56.
    observed = ["observed", "", delta(1), delta(2), delta(3), delta(5), delta(3)-delta(2), "", "", 136-60, 93-59]
    write_csv(folder/"contrasts.csv", common + "live14 live56 organic56 mineral56 nonliving56 mean_open_live max_live total_live14 total_live56".split(),
              [observed, *contrasts])
    write_csv(folder/"scarce.csv", common + ["respired_c", "no3"] + final, scarce)
    assert scarce[1][-2] > 0 and scarce[1][4] > scarce[0][4]
    turnover_screen(folder, observed[6], turnover)
    for name, fields, rows in [("maize.csv", mf, maize), ("wheat.csv", wf, wheat)]:
        check_baseline(name, [r for r in rows if r[0] == "base"], fields)
        write_csv(folder/name, fields, rows)


if __name__ == "__main__":
    main()
