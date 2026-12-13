"""Test carbon and N constraints with isolated Rust production transfers."""
import argparse
import csv
from functools import lru_cache
import hashlib
from zipfile import ZipFile
from itertools import product
import math
from pathlib import Path
import subprocess
import tempfile

from replay_coupled import ARCHIVE, FOREST, ROOT, build, trajectory
from replay_straw import SCALE, write_csv

PACKAGE = ROOT/"docs/work-packages/20261212_residue_carbon"
# Forest measured-fields residue-carbon/scores.csv, fitted to medium straw.
RATES = {"coupled": .05, "slow": .008, "access": .0292}
# Half, then three quarters of microbial turnover retained as organic N.
PARTITIONS = [(0.05, .5), (0.1, .5), (0.05, .75), (0.1, .75)]


def oxidation_rates(folder):
    # Extract the actual stock calculation. It is linear in opening NH4
    # at fixed forcing. Only the coefficient on nitrification is varied.
    source = (ROOT/"src/continuous/wq/reaction.rs").read_text()
    def function(name):
        start = source.index("fn "+name+"(")
        return source[start:source.index("\n}", start)+2]
    src = """
    struct Pool { mobile: f64, ammonium: f64 }
    #[derive(Default)]
    struct Flux { volatile: f64, nitrified: f64 }
    """ + function("response") + "\n" + function("oxidize") + """
    fn main() {
        let v: Vec<f64> = std::env::args().skip(1).map(|s| s.parse().unwrap()).collect();
        let mut p = Pool { mobile: 0., ammonium: 1. };
        let mut f = Flux::default();
        oxidize(&mut p, &mut f, v[0], v[1], v[2]/2.);
        assert!((p.ammonium + p.mobile + f.volatile - 1.).abs() < 1e-12);
        println!("{} {}", f.nitrified, f.volatile);
    }
    """
    path = folder/"oxidation.rs"
    path.write_text(src)
    exe = folder/"oxidation"
    subprocess.run(["rustc","--edition=2024",path,"-o",exe],check=True)

    @lru_cache(None)
    def rates(temp, multiplier, depth):
        result = subprocess.check_output([exe,str(temp),str(multiplier),str(depth)],text=True)
        return tuple(map(float,result.split()))
    return rates


def verify_archive(path):
    """Verify the 12-row derivative against Bolin data version 1."""
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "f480db3f5b487b6e8ce0ca6304cceb4be1e64f91b49e88cd99749fd9cd507466")
    with ZipFile(path) as z:
        def table(name):
            data = z.read("manzoni-2024-residue-stabilization-1/"+name+".csv")
            return csv.DictReader(data.decode("utf-8-sig").splitlines())
        labels = {r["treatment or site ID"]: r["treatment or site"].split()[0]
                  for r in table("Metadata") if r["source ID"] == "28"}
        rows = [[labels[r["treatment or site ID"]],r["time"],r["litter C"],r["POC"],r["MAOC"]]
                for r in table("Data") if r["source ID"] == "28"]
    assert rows == list(csv.reader((PACKAGE/"kou.csv").read_text().splitlines()))[1:]


def check_fractions(folder):
    # All fractions relative to the same added residue C. Never turn
    # unrecovered label into a measurement of atmospheric loss.
    rows = []
    for r in csv.DictReader((PACKAGE/"kou.csv").read_text().splitlines()):
        litter, poc, maoc = (float(r[k]) for k in ("litter","poc","maoc"))
        other = 1-litter-poc-maoc
        assert 0 <= other <= 1
        # If ALL missing litter had been processed biologically, at
        # least 60% of the processed C would leave as respiration.
        minimum = .6*(1-litter)
        day = int(r["day"])
        rows.append([*r.values(),other,minimum,max(0.,1-litter-other/.6),
                     1-litter**(1/day), .95**day])
    assert len(rows) == 12
    write_csv(folder/"fractions.csv",
              "dose day litter poc maoc unaccounted minimum_respired minimum_bypass apparent_daily_loss remaining_at_5pct".split(),rows)


def oxidation_controls(folder, archive, rates):
    rows = []
    for depth, multiplier in product([30,100],[1, 1/32]):
        def predict(t, day, nh4, no3):
            n, v = rates(t,multiplier,depth)
            loss = nh4*(1-(1-n-v)**day)
            return nh4-loss, no3+loss*n/(n+v), loss*v/(n+v)
        series = archive("ammonium/carneiro")
        _,a,b,c,d = series[0]
        for day,ca,cn,aa,an in series:
            predicted = predict(20,int(day),float(c)-float(a),float(d)-float(b))
            rows.append(["Carneiro","difference",depth,multiplier,day,
                         float(aa)-float(ca),float(an)-float(cn),*predicted])
        for soil,dose,opening,observed,_ in archive("ammonium/paired-clays"):
            rows.append([soil,dose,depth,multiplier,7,observed,"",
                         *predict((75-32)*5/9,7,float(opening),0)])
    write_csv(folder/"oxidation.csv",
              "soil dose thickness_mm oxidation day observed_nh4 observed_no3 nh4 no3 nh3".split(),rows)


def nitrate_bounds(folder, high):
    # Senbayram et al. Table 2, high straw. CO2-C in kg/ha and N gases
    # in g/ha. The plus/minus entries are moved together for a sensitivity.
    readings = [
        (13, (131, 7594, 197, 42.3), (14.6, 302, 45.3, 11.9)),
        (30, (307, 7604, 2049, 42.7), (30.7, 295, 597, 12.0)),
    ]
    rows = []
    for i, (day, means, spreads) in enumerate(readings):
        assert means[0] == sum(float(r[2]) for r in high[:i+1])
        assert math.isclose(sum(means[1:3])/1000, sum(float(r[3]) for r in high[:i+1]))
        for opening, shifts in product([80,92,105], [0,1,2]):
            carbon, n2o, n2, no = [a+shifts*b for a,b in zip(means,spreads)]
            gas = (n2o+n2+no)/1000
            # Opening is AFTER moisture adjustment. Give the day-13
            # withdrawal first claim on the entire opening nitrate pool.
            demand = opening*SCALE*(1-15/283)-gas
            # Optimistic: all CO2 attributed to straw, all growth N from
            # nitrate, no fresh N supply or return, no substrate limit.
            uptake = carbon*.4/.6/8
            remaining = (demand-uptake)/SCALE
            required_yield = 8*demand/(carbon+8*demand)
            rows.append([day,opening,shifts,carbon,gas,uptake,remaining,required_yield])
    write_csv(folder/"bounds.csv",(
        "day opening_mg_kg spread_steps co2_c_kg_ha gas_n_kg_ha max_growth_n_kg_ha "
        "min_remaining_mg_kg required_efficiency").split(),rows)
    print("Minimum residual nitrate across high straw sensitivities",min(r[-2] for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest",type=Path)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--bolin-zip",type=Path)
    args = parser.parse_args()
    if args.bolin_zip:
        verify_archive(args.bolin_zip)
    folder = args.destination.resolve()
    folder.mkdir(parents=True)

    @lru_cache(None)
    def archive(name):
        text = subprocess.check_output(["git","-C",args.forest,"show",FOREST+":"+ARCHIVE+name+".csv"],text=True)
        return list(csv.reader(text.splitlines()))[1:]

    check_fractions(folder)
    straw = archive("oxygen/straw-phase")
    high = [r for r in straw if r[0]=="high"]
    nitrate_bounds(folder, high)

    maize, wheat = [], []
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        rates = oxidation_rates(scratch)
        oxidation_controls(folder, archive, rates)
        for turnover, retained in PARTITIONS:
            edits = [("p.turnover_rate * activity * self.live",f"{turnover} * activity * self.live"),
                     ("self.turnover_return * turnover",f"{1-retained} * turnover")]
            exe = build(scratch,"probe_run",edits)
            with subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as probe:
                for model, multiplier in product(RATES,[0,1,1/32]):
                    key = [model,turnover,retained,multiplier]
                    def core(scale, soc, opening, temp, wet, count, mass, n, nh4, **flags):
                        # Zero is a mineralization-only control with neither NH3 nor nitrification.
                        ox = rates(temp,multiplier,scale*80) if multiplier else (0.,0.)
                        return trajectory(probe,None,scale,soc,opening,[(temp,wet)]*count,
                                          mass,n*mass,nh4,decay=RATES[model],returned=1-retained,
                                          access=model=="access",oxidation=ox,**flags)
                    for arm, mass in zip(["nitrate","low","medium","high"],[0,1000,2500,5000]):
                        days = core(SCALE,1.8,92,20,.67,30,mass,.0078,.5,sample=True)
                        obs = [r for r in straw if r[0]==arm]
                        for phase, ref in zip([days[:13],days[13:]],obs,strict=True):
                            respired = sum(d[5] for d in phase)
                            baseline = next(r[2] for r in straw if r[0]=="nitrate" and r[1]==ref[1])
                            maize.append([*key,arm,ref[1],float(ref[2])-float(baseline),respired,
                                          ref[3],sum(d[0] for d in phase),ref[5],days[-1][1],
                                          days[-1][7],days[-1][6],days[12][1]])
                    for dose,d14,d56,org,_,mineral,_ in archive("oxygen/tracer-wheat"):
                        days = core(1,1.24,92.9,18,.5,56,float(dose)/.44,.0095,1.3,tracer=True)
                        wheat.append([*key,dose,d14,days[13][2],d56,days[-1][2],
                                      org,days[-1][3],mineral,days[-1][4],days[-1][6]])
                probe.stdin.close()
                assert probe.wait() == 0

    fields = "model turnover retained oxidation ".split()
    write_csv(folder/"maize.csv",fields+(
        "arm phase observed_increment_c respiration_c observed_gas gas observed_no3 no3 nh4 nh3 day13_no3").split(),maize)
    write_csv(folder/"wheat.csv",fields+(
        "dose observed_live14 live14 observed_live56 live56 observed_org org observed_mineral mineral nh3").split(),wheat)
    assert len(maize)==288 and len(wheat)==108


if __name__=="__main__":
    main()
