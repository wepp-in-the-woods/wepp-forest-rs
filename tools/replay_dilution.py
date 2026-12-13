"""Trace nitrate, fertilizer isotope dilution and repeated microbial uptake."""
import argparse
import csv
import math
from itertools import groupby
from pathlib import Path
import subprocess
import tempfile

from replay_residue_carbon import oxidation_rates
from replay_straw import write_csv
from replay_wq import ROOT

DATA = ROOT/"docs/work-packages/20261212_nitrate_dilution"
KEY = "mode opening rate delay native dose".split()
ARMS = {1000: "low", 2500: "medium", 5000: "high"}
BACKGROUND, FERTILIZER = .35, 60.21


def fraction(atom):
    return (atom-BACKGROUND)/(FERTILIZER-BACKGROUND)


def atom(n, label):
    assert n > 0 and 0 <= label <= n+1e-9
    return BACKGROUND+(FERTILIZER-BACKGROUND)*label/n


def observations():
    with (DATA/"qiu.csv").open() as f:
        return {int(r["day"]): {k: float(v) for k, v in r.items()} for r in csv.DictReader(f)}


def check_balances(rows, route):
    no3 = 92.9
    nitrate = no3*fraction(48.59)
    ammonium = 1.3*(1.18-.69)/(FERTILIZER-.69)
    for r in rows:
        no3 += (r["native_n"] if route == "no3" else 0) + r["straw_no3"] + r["oxidized"]
        no3 -= r["uptake_no3"] + r["gas"]
        nitrate += r["oxidized_label"] - r["uptake_no3_label"] - r["gas_label"]
        ammonium += r["returned_label"] - r["oxidized_label"] - r["uptake_nh4_label"] - r["ammonia_label"]
        assert abs(no3-r["no3"]) < 1e-9
        assert abs(nitrate-r["no3_label"]) < 1e-9 and abs(ammonium-r["nh4_label"]) < 1e-9
        assert r["recaptured_label"] <= r["uptake_nh4_label"]+r["uptake_no3_label"]+1e-9


def summarize(folder, obs):
    samples, windows, scores = [], [], []
    ranges = {}
    with (folder/"daily.csv").open() as f:
        rows = ({k: v if k in ("mode", "opening", "native") else float(v) for k, v in r.items()}
                for r in csv.DictReader(f))
        for key, series in groupby(rows, lambda r: tuple(r[k] for k in KEY)):
            mode, opening, rate, delay, route, dose = key
            arm = ARMS[dose]
            days = list(series)
            assert [r["day"] for r in days] == list(range(1, 57))
            check_balances(days, route)
            display = opening == "dissolved" and rate == .05 and delay == 0
            if mode == "base" and route == "off" and display and dose == 5000:
                # With no oxidized inflow in week 1, the only new nitrate is
                # fresh straw. Independently verify the dilution inequality.
                assert all(r["oxidized"] == 0 for r in days[:7])
                inflow = sum(r["straw_no3"] for r in days[:7])
                p = days[6]["no3_label"]/days[6]["no3"]
                p0 = fraction(obs[0]["high_atom"])
                assert days[6]["no3"]*(1-p/p0) <= inflow <= obs[0]["high_n"]*(p0/p-1)
            errors = []
            for d, measured in obs.items():
                if not d:
                    continue
                n, abundance = measured[arm+"_n"], measured[arm+"_atom"]
                label = n*fraction(abundance)
                r = days[d-1]
                predicted = atom(r["no3"], r["no3_label"])
                ranges.setdefault((mode, dose, d), []).append((r["no3"], predicted, r["no3_label"]))
                errors.append([abs(r["no3"]-n), abs(predicted-abundance), abs(r["no3_label"]-label)])
                if display:
                    samples.append([mode, route, dose, d, n, r["no3"], abundance, predicted, label,
                                    r["no3_label"], r["nh4"], r["live_label"]])
            scores.append([*key, *[sum(col)/len(col) for col in zip(*errors)], days[-1]["no3"],
                           days[-1]["no3_label"], days[13]["live_label"]])
            if display:
                for start, end in [(0, 7), (7, 14), (14, 28), (28, 56), (0, 56)]:
                    def total(k):
                        return sum(r[k] for r in days[start:end])
                    recaptured = total("recaptured_label")
                    first = total("uptake_no3_label")+total("uptake_nh4_label")-recaptured
                    windows.append([mode, route, dose, start, end, total("native_n"), total("straw_no3"),
                                    total("straw_nh4"), total("oxidized"), total("oxidized_label"),
                                    total("uptake_no3"), total("uptake_no3_label"), total("uptake_nh4"), total("gas"),
                                    total("gas_label"), first, recaptured, total("returned_label")])
    assert len(scores) == 1296 and len(samples) == 432
    bounds = []
    for (mode, dose, day), series in ranges.items():
        assert len(series) == 72
        arm = ARMS[dose]
        bounds.append([mode, dose, day, obs[day][arm+"_n"], obs[day][arm+"_atom"],
                       *[v for col in zip(*series) for v in (min(col), max(col))]])
    write_csv(folder/"ranges.csv", ("mode dose day observed_no3 observed_atom no3_min no3_max "
              "atom_min atom_max nitrate_label_min nitrate_label_max").split(), bounds)
    write_csv(folder/"scores.csv", KEY + "mae_no3 mae_atom mae_label no3_56 nitrate_label56 live_label14".split(), scores)
    write_csv(folder/"samples.csv", ("mode native dose day observed_no3 no3 observed_atom atom "
              "observed_nitrate_label nitrate_label nh4 live_label").split(), samples)
    write_csv(folder/"windows.csv", ("mode native dose start end native_n straw_no3 straw_nh4 oxidized "
              "oxidized_label uptake_no3 uptake_no3_label uptake_nh4 gas gas_label first_mineral_label "
              "recaptured_label returned_label").split(), windows)


def source_bounds(folder, obs):
    # Under proportional removal and no enriched input, adding everything
    # before any loss minimizes dilution. Sum of unlabeled additions can
    # therefore be at most opening N times (initial excess/final excess - 1).
    rows = []
    for dose, arm in ARMS.items():
        for d in (7, 14, 28, 56):
            initial = obs[0][arm+"_n"]
            p0 = fraction(obs[0][arm+"_atom"])
            n = obs[d][arm+"_n"]
            value = obs[d][arm+"_atom"]
            activity = 2**(-.2)*(.5/.6)
            release = .8 * dose/.44 * .0095 * (1-(1-.05*activity)**d)
            for shift in (-1, 0, 1):
                p = fraction(value+shift)
                decrease = initial*p0 - n*p
                feasible = decrease >= 0 and p <= p0
                rows.append([dose, d, shift, decrease, int(feasible), n*(1-p/p0) if feasible else "",
                             initial*(p0/p-1) if feasible else "", release])
    write_csv(folder/"bounds.csv", ("dose day atom_shift label_decrease feasible min_unlabeled "
              "max_unlabeled base_straw_no3").split(), rows)


def intervals(folder, obs):
    # A constant-flux counterfactual, separate from the timing-independent
    # bounds. A rise in fertilizer mass requires labeled inflow or error.
    rows = []
    for dose, arm in ARMS.items():
        for (start, a), (end, b) in zip(obs.items(), list(obs.items())[1:]):
            m0, m1 = a[arm+"_n"], b[arm+"_n"]
            p0, p1 = fraction(a[arm+"_atom"]), fraction(b[arm+"_atom"])
            diff = m0*p0 - m1*p1
            lower = upper = addition = removal = ""
            if diff >= 0 and p1 <= p0:
                lower, upper = m1*(1-p1/p0), m0*(p0/p1-1)
                avg = m0 if m0 == m1 else (m0-m1)/math.log(m0/m1)
                addition = avg * math.log(p0/p1)
                removal = m0+addition-m1
                assert lower-1e-9 <= addition <= upper+1e-9 and removal >= -1e-9
            decay = 1-.05*2**(-.2)*(.5/.6)
            released = .8*dose/.44*.0095*(decay**start-decay**end)
            rows.append([dose, start, end, diff, lower, upper, addition, removal, released])
    write_csv(folder/"intervals.csv", ("dose start end label_decrease min_unlabeled max_unlabeled "
              "constant_input constant_removal base_straw_no3").split(), rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    folder = parser.parse_args().destination.resolve()
    folder.mkdir(parents=True)
    obs = observations()
    proxy = (obs[56]["control"] - obs[0]["control"])/56
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        exe = scratch/"probe"
        cmd = ["rustc", "--edition=2024", "-Adead_code", ROOT/"tools/preincubation.rs", "-o", exe]
        subprocess.run(cmd+["--test"], check=True)
        subprocess.run([exe], check=True)
        subprocess.run(cmd+["-O"], check=True)
        rates = oxidation_rates(scratch)(18, 1, 80)
        with (folder/"daily.csv").open("w") as out:
            subprocess.run([exe, "--dilution", *map(str, rates), str(proxy)], stdout=out, check=True)
    summarize(folder, obs)
    source_bounds(folder, obs)
    intervals(folder, obs)


if __name__ == "__main__":
    main()
