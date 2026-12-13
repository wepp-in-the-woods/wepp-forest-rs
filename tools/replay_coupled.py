"""Check daily production N transfers against the pinned incubation archive."""
import argparse
import csv
import math
from pathlib import Path
import subprocess
import tempfile
from collections import defaultdict
from replay_wq import FOREST, ROOT

ARCHIVE = "docs/work-packages/20261206_weppwq_measured_fields/process/"
# Substitutions only in temporary copies. Keep the supply and immobilization
# equations fixed for the rate and moisture controls.
VARIANTS = {
    "coupled": [],
    "initial": [("wet.powi(6) + (wet.powi(3) - wet.powi(6)) * pressure", "wet.powi(4) + (wet - wet.powi(4)) * pressure")],
    "no_uptake": [("p.efficiency * carbon / p.microbial_cn", "0.0_f64")],
    "no_respiration": [("(carbon - p.microbial_cn * (from_nh4 + from_no3)).max(0.)", "0.0_f64")],
    "no_aeration": [("wet.powi(6) + (wet.powi(3) - wet.powi(6)) * pressure", "1.0_f64")],
    "power4": [("wet.powi(6) + (wet.powi(3) - wet.powi(6)) * pressure", "wet.powi(4)"),
               ("potential.min((14. / 15.) * (basal + respiration) * reduction)", "potential")],
}
VARIANTS["rate_only"] = VARIANTS["no_aeration"] + VARIANTS["power4"][1:]


def build(folder, name, edits=None):
    source = (ROOT/"src/continuous/wq/coupled.rs").read_text()
    for old, new in (VARIANTS[name] if edits is None else edits):
        assert source.count(old) == 1
        source = source.replace(old, new)
    (folder/"coupled.rs").write_text(source)
    driver = folder/"probe.rs"
    driver.write_bytes((ROOT/"tools/coupled_probe.rs").read_bytes())
    exe = folder/name
    subprocess.run(["rustc", "--edition=2024", "-Aunused_variables", "-Adead_code", "-O", driver, "-o", exe], check=True)
    return exe


def trajectory(probe, vectors, scale, soc, opening, forcing, residue=0., fresh=0.,
               nh4=0., tracer=False, sample=False, decay=.05, record=True,
               returned=.5, oxidation=(0., 0.), access=False, litter=False):
    """Mirror host pool transfers and track proportional fertilizer label.

    returned must match the scratch probe's turnover partition. Oxidation
    contains the nitrified and volatilized shares of remaining ammonium.
    """
    no3 = opening * scale
    residue, fresh, nh4 = residue*scale, fresh*scale, nh4*scale
    total = no3 + fresh + nh4
    live = active = lost = 0.
    tn = no3*(48.59-.35)/(60.21-.35) if tracer else 0.
    ta = nh4*(1.18-.69)/(60.21-.69) if tracer else 0.
    label = tn + ta
    tl = tr = tg = 0.
    initial_c = .44*residue
    respired = dead_c = ammonia = 0.
    capacity = .02 * scale*1e6 * soc / 100
    days = []
    sat = scale*80*.283*1.25/.67
    for day, (temp, wet) in enumerate(forcing, 1):
        rate = decay*capacity/(capacity+.44*residue) if access and residue else decay
        inputs = [temp, wet*sat, sat, soc, scale*1e6, rate, residue, fresh, live, nh4, no3]
        print(*inputs, file=probe.stdin, flush=True)
        flux = list(map(float, probe.stdout.readline().split()))
        if vectors and record:
            print(*inputs, *flux, file=vectors)
        frac, dead, release, a, n, gas = flux[:6]
        assert 0 <= frac <= 1 and 0 <= dead <= live and 0 <= release <= fresh
        if litter:
            direct, excess, retained, mineral, respiratory_c, live_c, turnover_c, limited = flux[6:]
            assert all(math.isfinite(x) and x >= 0 for x in flux)
            assert abs(direct + excess + retained + mineral - release) < 1e-10
            assert excess == 0 or a == n == 0
        else:
            assert len(flux) == 6
            direct = excess = 0.
            retained, mineral = .2*release, .8*release
            respiratory_c = .44*frac*residue - 8*(a+n)
            turnover_c = 8*dead
        residue *= 1-frac
        fresh -= release
        active += retained + (1-returned)*dead
        no3 += mineral
        nh4 += returned*dead + excess
        dt = tl*dead/live if live else 0.
        tr += (1-returned)*dt
        ta += returned*dt
        da = ta*a/nh4 if nh4 else 0.
        dn = tn*n/no3 if no3 else 0.
        tl += da+dn-dt
        ta -= da
        tn -= dn
        live = live-dead+a+n+direct
        nh4 -= a
        no3 -= n
        dg = tn*gas/no3 if no3 else 0.
        tg += dg
        tn -= dg
        no3 -= gas
        lost += gas
        nitrified, volatile = oxidation
        no3 += nh4*nitrified
        tn += ta*nitrified
        ammonia += nh4*volatile
        lost += nh4*volatile
        tg += ta*volatile
        nh4 *= 1-nitrified-volatile
        ta *= 1-nitrified-volatile
        if sample and day == 13:
            removal = no3*15/283
            tracer_loss = tn*15/283
            tg += tracer_loss
            tn -= tracer_loss
            no3 -= removal
            lost += removal
        respired += respiratory_c
        dead_c += turnover_c
        if not litter:
            live_c = 8*live
        assert abs(initial_c - (.44*residue + live_c + dead_c + respired)) < 1e-9
        assert min(no3, nh4, fresh, live, gas, a, n) >= 0
        assert abs(total-(no3+nh4+fresh+live+active+lost)) < 1e-9
        assert abs(label-(tl+tr+tn+ta+tg)) < 1e-9
        assert all(-1e-10 <= x <= y+1e-10 for x, y in
                   [(tl, live), (tr, active), (tn, no3), (ta, nh4), (tg, lost)])
        days.append((gas, no3/scale, tl, tr+tl, tn+ta, respiratory_c, ammonia, nh4/scale))
        if litter:
            days[-1] += (.44*residue, live_c, live, limited, dead_c)
    return days


def run(probe, report, vectors, archive, carbon_report):
    def core(*args, **kw):
        return trajectory(probe, vectors, *args, **kw)

    straw = archive("oxygen/straw-phase")
    scale = .01/(math.pi*.07**2)
    for opening in [80, 92, 105]:
        for name, mass in zip(["nitrate", "low", "medium", "high"], [0, 1000, 2500, 5000]):
            days = core(scale, 1.8, opening, [(20,.67)]*30, mass, mass*.0078, .5, sample=True)
            early, late = [r for r in straw if r[0] == name]
            key = f"{opening}-{name}"
            report("Fuhrberg", key, "early_kg_ha", early[3], sum(d[0] for d in days[:13]))
            report("Fuhrberg", key, "late_kg_ha", late[3], sum(d[0] for d in days[13:]))
            report("Fuhrberg", key, "NO3_mg_kg", late[-1], days[-1][1])
    # Carbon allocation check using the same production transfers. Slower
    # decay is a sensitivity, separate from the identical-input vectors.
    if carbon_report:
        for decay in (.05, .01):
            for name, mass in zip(["nitrate", "low", "medium", "high"], [0, 1000, 2500, 5000]):
                days = core(scale, 1.8, 92, [(20,.67)]*30, mass, mass*.0078, .5, sample=True, decay=decay, record=False)
                obs = [r for r in straw if r[0] == name]
                for window, ref in zip([days[:13], days[13:]], obs, strict=True):
                    carbon_report.writerow([name, decay, ref[1], ref[2], round(sum(d[5] for d in window),6),
                                            ref[3], round(sum(d[0] for d in window),6), ref[-1], round(days[-1][1],6)])
    for dose, d14, d56, org, _, mineral, _ in archive("oxygen/tracer-wheat"):
        mass = float(dose)/.44
        days = core(1, 1.24, 92.9, [(18,.5)]*56, mass, mass*.0095, 1.3, tracer=True)
        for field, obs, sim in zip(["live14", "live56", "organic56", "mineral56"],
                                   [d14,d56,org,mineral], [days[13][2], *days[-1][2:5]]):
            report("Qiu", dose, field+"_mg_kg", obs, sim)
    for name, wet, bd, added, obs, *_ in archive("denitrification/hattorf"):
        forcing = [(t,float(wet)/100) for t in [10]*7+[6]*7+[2]*7+[6]*7+[10]*6]
        for bg in (0,14):
            days = core(float(bd)*2.5,1.1,float(added)+bg,forcing)
            report("Hattorf", f"{name}+{bg}", "gas_mg_m2_d", obs, sum(days[i-1][0] for i in (1,8,16,29,34))*20)
    ends = defaultdict(list)
    for soil, wet, start, end, _, _, _, first, rewet in archive("denitrification/scheyern"):
        bd, soc = {"ridge":(1.02,1.63),"interrow":(1.24,1.43),"compacted":(1.65,1.48)}[soil]
        moist = [(14,float(wet)/100)]
        days = core(bd*.5,soc,float(start),moist*42+[(30,0)]*13+moist*17)
        ends[soil,end].append(days[-1][1])
        for name, obs, window in [("first", first, days[:15]), ("rewet", rewet, days[55:70])]:
            report("Scheyern", soil+wet, name+"_N2O_floor_kg_ha", obs, sum(d[0] for d in window))
    for (soil,end), values in ends.items():
        report("Scheyern",soil,"NO3_mg_kg",end,sum(values)/len(values))
    for soil, size, wet, _, obs, *_ in archive("oxygen/rohe"):
        if obs:
            bd, som = {"GI":(1.,4.46),"RM":(1.3,1.21)}[soil]
            for opening in (50,84):
                days = core(bd,som/1.73,opening,[(20,float(wet))]*8)
                report("Rohe",f"{soil}-{size}-{wet}-{opening}","gas_ug_kg_h",obs,
                       sum(d[0] for d in days[1:])*1000/24/7/bd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest",type=Path)
    parser.add_argument("destination",type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True)
    def archive(name):
        content = subprocess.check_output(["git","-C",args.forest,"show",FOREST+":"+ARCHIVE+name+".csv"],text=True)
        return list(csv.reader(content.splitlines()))[1:]

    with tempfile.TemporaryDirectory() as folder, (args.destination/"assays.csv").open("w") as out, \
            (args.destination/"carbon.csv").open("w") as carbon, (args.destination/"vectors.txt").open("w") as vectors:
        carbon_report = csv.writer(carbon,lineterminator="\n")
        carbon_report.writerow("treatment decay days observed_total_CO2_C fresh_respiration_C observed_gas gas observed_final_NO3 final_NO3".split())
        writer = csv.writer(out,lineterminator="\n")
        writer.writerow("model study case quantity observed predicted".split())
        for name in VARIANTS:
            def report(study,case,quantity,observed,predicted):
                writer.writerow([name,study,case,quantity,observed,round(predicted,6)])
            with subprocess.Popen([build(Path(folder),name)],stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE,text=True) as probe:
                run(probe, report, vectors if name == "coupled" else None, archive,
                    carbon_report if name == "coupled" else None)
                probe.stdin.close()
                assert probe.wait() == 0


if __name__ == "__main__":
    main()
