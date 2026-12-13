"""Audit the Qiu wheat core with alternative starting inventories and soluble N lag."""
import argparse
import csv
from itertools import groupby
from pathlib import Path
import subprocess
import tempfile

from replay_residue_carbon import oxidation_rates
from replay_straw import write_csv
from replay_wq import ROOT

PRIOR = ROOT/"docs/work-packages/20261212_litter_supply"
KEY = "mode opening rate delay".split()
# Shindo and Nishio 2005, doi:10.1016/j.soilbio.2004.07.027.
# Source-specific remineralization in a different wheat incubation.
RETURN = {7: .71, 28: .55, 54: .29}


def check_history(rows):
    assert list(range(57)) == [r["day"] for r in rows]
    for prev, cur in zip(rows, rows[1:]):
        # Independent carrier identities. Fresh straw has no fertilizer label.
        live = prev["live_label"] + cur["uptake_label"] - cur["turned_label"]
        assert abs(live - cur["live_label"]) < 1e-9
        don = prev["don_label"] + .5*cur["turned_label"] - cur["returned_label"]
        assert abs(don - cur["don_label"]) < 1e-9
        retained = prev["washed_excl_live"] + .5*cur["turned_label"]
        assert abs(retained - cur["washed_excl_live"]) < 1e-9
        assert abs(cur["unassigned"] - prev["unassigned"]) < 1e-12


def summarize(folder):
    with (PRIOR/"wheat.csv").open() as source:
        prior = {(r["mode"], int(r["dose"])): r for r in csv.DictReader(source)
                 if r["mode"] == "base" or (r["mode"] == "split_limit_net" and r["lignin"] == "0.12")}
    endpoints, contrasts, starts, profiles = [], [], [], []
    with (folder/"daily.csv").open() as stream:
        raw = csv.DictReader(stream)
        histories = ({k: v if k in KEY[:2] else float(v) for k, v in row.items()} for row in raw)
        for key, group in groupby(histories, lambda r: tuple(r[k] for k in KEY)):
            mode, opening, rate, delay = key
            arms = {}
            for dose, trajectory in groupby(group, lambda r: int(r["dose"])):
                days = list(trajectory)
                check_history(days)
                arms[dose] = days
                start, end = days[0], days[56]
                if (mode, rate, delay) == ("base", .05, 0) and dose == 1000:
                    starts.append([opening, *[start[k] for k in
                                   ("mineral_label", "washed_excl_live", "live", "live_label", "don",
                                    "don_label", "unassigned")]])
                ref = prior["base" if mode == "base" else "split_limit_net", dose]
                upper = end["washed_excl_live"] + end["live_label"]
                if (opening, rate, delay) == ("empty", .05, 0):
                    for old, current in [("live14", days[14]["live_label"]), ("live56", end["live_label"]),
                                         ("org", upper-start["washed_excl_live"]),
                                         ("mineral", end["mineral_label"])]:
                        assert abs(float(ref[old])-current) < 1e-6
                endpoints.append([*key, dose, days[1]["live_label"], days[14]["live_label"],
                                  end["live_label"], end["washed_excl_live"], upper, ref["observed_org"],
                                  end["mineral_label"], ref["observed_mineral"], end["don"], end["don_label"],
                                  end["loss_label"], *[days[d]["returned_label"] for d in RETURN]])
                if opening == "dissolved" and rate == .05 and dose == 5000:
                    for day in (1, 3, 7, 14, 21, 28, 42, 54, 56):
                        profiles.append([mode, delay, day, *[days[day][k] for k in
                            ("live_label", "don", "don_label", "turned_label", "returned_label")],
                            RETURN.get(day, "")])
            assert list(arms) == [1000, 2500, 5000]
            def delta(field, day=56):
                return arms[5000][day][field] - arms[1000][day][field]
            dead = delta("washed_excl_live")
            contrasts.append([*key, delta("live_label", 14), delta("live_label"),
                              delta("mineral_label"), dead, dead+delta("live_label"),
                              dead+arms[5000][56]["live_label"], delta("don_label")])
    assert len(endpoints) == 144 and len(contrasts) == 48 and len(starts) == 4
    write_csv(folder/"openings.csv", "opening mineral_label washed_excl_live live live_label don don_label unassigned".split(), starts)
    write_csv(folder/"endpoints.csv", KEY + ("dose live_label1 live_label14 live_label56 washed_min washed_max "
              "observed_washed mineral_label observed_mineral don don_label loss_label return7 return28 return54").split(), endpoints)
    write_csv(folder/"contrasts.csv", KEY + ("live14 live56 mineral56 washed_no_live washed_all_live "
              "washed_high_live_only don56").split(), contrasts)
    write_csv(folder/"profiles.csv", ("mode delay day live_label don don_label turned_label returned_label "
              "external_return").split(), profiles)

    # Test the turnover-only explanation using actual differences in live
    # label. Both treatments begin with the same history. No modeled forcing
    # of live biomass is used to reconstruct this upper sensitivity.
    with (PRIOR/"biomass.csv").open() as source:
        points = [(int(r["day"]), float(r["approx_high_minus_low"])) for r in csv.DictReader(source)]
    area = sum(lo+(hi-lo)*(d-a)/(b-a) for (a, lo), (b, hi) in zip(points, points[1:]) for d in range(a,b))
    # Table 3. Compare the raw difference with a common-recovery
    # sensitivity. These means come from separate destructive samples.
    raw = float(prior["base", 5000]["observed_org"])-float(prior["base", 1000]["observed_org"])
    normalized = 94.6*(float(prior["base", 5000]["observed_org"])/99.
                       - float(prior["base", 1000]["observed_org"])/95.1)
    high = float(prior["base", 5000]["observed_live56"])
    bounds = []
    for rate in (.05, .10):
        for retain in (.5, 1.):
            retained = area * rate * 2**(-.2) * (.5/.6) * retain
            for basis, target in [("reported", raw), ("equal_total", normalized)]:
                bounds.append([basis, rate, retain, target, retained, retained+points[-1][1],
                               retained+high, target-retained-high])
    write_csv(folder/"recovery.csv", ("basis rate retained target no_live all_live high_live_only "
              "gap_even_with_high_live_only").split(), bounds)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    folder = parser.parse_args().destination.resolve()
    folder.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        exe = scratch/"probe"
        cmd = ["rustc", "--edition=2024", "-Adead_code", ROOT/"tools/preincubation.rs", "-o", exe]
        subprocess.run(cmd+["--test"], check=True)
        subprocess.run([exe], check=True)
        subprocess.run(cmd+["-O"], check=True)
        oxidation = oxidation_rates(scratch)(18, 1, 80)
        with (folder/"daily.csv").open("w") as stream:
            subprocess.run([exe, *map(str, oxidation)], stdout=stream, check=True)
    summarize(folder)


if __name__ == "__main__":
    main()
