"""Score the isolated Rust WQ soil reaction against the pinned Fuhrberg maize-straw assay."""
import argparse
import csv
from itertools import groupby
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FOREST = "4c46152ccd91a7de8a55fc417b9dbc20814c527e"
INPUT = "docs/work-packages/20261206_weppwq_measured_fields/process/oxygen"
SCALE = 0.01 / (math.pi * 0.07**2)
ARMS = ("nitrate", "low", "medium", "high")
KEY = ("setup", "rate", "immobilize_n", "opening_mg_kg", "sampled", "treatment")


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Review reaction isolation at {old!r}")
    return text.replace(old, new)


def run_core(work, target, **extra):
    # All experimental switches and instrumentation live in a disposable source tree.
    for name in ("Cargo.lock", "Cargo.toml"):
        shutil.copy(ROOT / name, work)
    for name in ("src", "examples", "third_party", "docs/work-packages/20261212_alfalfa_frost"):
        shutil.copytree(ROOT / name, work / name)
    mod = work / "src/continuous/wq/mod.rs"
    # The host isn't invoked by the assay. Give it an inert assay argument for compilation.
    mod.write_text(replace_once(mod.read_text(), "self.config.air[year - 1],\n            day,",
                                "self.config.air[year - 1],\n            &reaction::Assay {water: day.water, fixed: false, oxidize_first: false, immobilize_n: true},"))
    path = mod.with_name("reaction.rs")
    text = replace_once(path.read_text(), "air: [f64; 4],\n        day: &Daily,",
                        "air: [f64; 4],\n        day: &Assay,")
    text = replace_once(text, "self.residue[j] *= 1. - fraction;",
                        "let fraction = if day.fixed { 0.05 } else { fraction };\n"
                        "                self.residue[j] *= 1. - fraction;")
    text = replace_once(text, "decompose(a, &mut n.flux, fraction, c / 25.);",
                        "decompose(a, &mut n.flux, fraction, if day.immobilize_n { c / 25. } else { 0. });")
    # The fixed-decay reference calls only mineralization. Leave its NH4 inert.
    # Move the same production call for the scratch oxidation-first sensitivity.
    start = text.index("                oxidize(\n")
    end = text.index("                    mid,\n                );", start) + len("                    mid,\n                );")
    call = text[start:end]
    text = replace_once(text, call, "if !day.fixed && !day.oxidize_first {" + call + "}")
    marker = 'if config.reaction.model == "coupled" {'
    text = replace_once(text, marker, "if day.oxidize_first {" + call + "}\n" + marker)
    path.write_text(text + '\ninclude!("straw_core.rs");\n')
    shutil.copy(ROOT / "tools/straw_core.rs", path.parent)
    subprocess.run(["cargo", "test", "--locked", "--lib", "continuous::wq::reaction::straw_core", "--", "--exact"],
                   cwd=work, env=dict(os.environ, STRAW_OUT=str(target), CARGO_TARGET_DIR=str(work/"target"), **extra), check=True)


def pinned(repo, name):
    return subprocess.check_output(["git", "-C", repo, "show", f"{FOREST}:{INPUT}/{name}"])


def observations(repo):
    # Recompute intervals from the archived cumulative treatment means.
    source = subprocess.check_output([sys.executable, "-"], input=pinned(repo, "straw-phase.py"))
    assert source == pinned(repo, "straw-phase.csv")
    rows = {(r["treatment"], r["days"]): r for r in csv.DictReader(source.decode().splitlines())}
    return {t: (float(rows[t, "0-13"]["gas_N_kg_ha"]), float(rows[t, "13-30"]["gas_N_kg_ha"]),
                float(rows[t, "13-30"]["day30_NO3_N_mg_kg"])) for t in ARMS}


def native(repo):
    reference = {}
    for r in csv.DictReader(pinned(repo, "straw-native.csv").decode().splitlines()):
        rate = "power4" if r["gate"] == "power4" else ("stock" if r["rate"] == "0.8" else "slow")
        key = (rate, r["opening_mg_kg"], str(float(r["sample_fraction"]) > 0).lower(), r["treatment"])
        reference[key] = tuple(float(r[k]) for k in ("gas_0_13_kg_ha", "gas_13_30_kg_ha", "day30_mg_kg"))
    assert len(reference) == 72
    return reference


def check_library(repo, library, folder):
    """Optionally run the archived driver with the current assembled Forest library."""
    errors = [0., 0., 0.]
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp)/"straw-core.f90"
        src.write_bytes(pinned(repo, src.name))
        exe = Path(tmp)/"core"
        subprocess.run(["/usr/bin/gfortran", "-O2", "-fcheck=all", "-ffpe-trap=invalid,zero,overflow",
                        "-ffree-line-length-none", "-I", library.resolve(), src,
                        library.resolve()/"libweppwq.a", "-o", exe], cwd=tmp, check=True)
        with (folder/"comparisons.csv").open() as stream:
            for r in csv.DictReader(stream):
                if (r["setup"], r["rate"], r["immobilize_n"]) != ("fixed", "stock", "false"):
                    continue
                dose = dict(zip(ARMS, (0, 1, 2.5, 5)))[r["treatment"]]
                sample = 15/283 if r["sampled"] == "true" else 0.
                inputs = f"{SCALE} {r['opening_mg_kg']} {dose} {sample}\n"
                log = subprocess.check_output([exe], input=inputs, cwd=tmp, text=True)
                days = [list(map(float, line.split())) for line in log.splitlines()]
                assert [t[0] for t in days] == list(range(31))
                sinks = 0.
                for t in days:
                    sinks += t[6] + t[7]
                    assert min(t[1:]) >= 0 and abs(sum(days[0][1:6])-sum(t[1:6])-sinks) < 0.001
                values = sum(t[6] for t in days[1:14]), sum(t[6] for t in days[14:]), days[30][1]/SCALE
                for i, name in enumerate(("rust_early_kg_ha", "rust_late_kg_ha", "rust_final_mg_kg")):
                    errors[i] = max(errors[i], abs(values[i]-float(r[name])))
                count += 1
    assert count == 24 and max(errors) < 0.001
    print("24 linked Forest controls, maximum errors for early gas, late gas and nitrate", *errors)


def write_csv(path, fields, rows):
    with path.open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(fields)
        for row in rows:
            writer.writerow([f"{v:.9g}" if isinstance(v, float) else v for v in row])


def score(folder, observed, reference):
    comparisons, groups = [], {}
    max_gap = max_residual = 0.
    checked = set()
    with (folder / "daily.csv").open() as stream:
        for k, block in groupby(csv.DictReader(stream), lambda r: tuple(r[i] for i in KEY)):
            rows = list(block)
            assert [int(r["day"]) for r in rows] == list(range(1, 31))
            setup, rate, enabled, opening, sampled, arm = k
            gas = [float(r["denit"]) for r in rows]
            prediction = (math.fsum(gas[:13]), math.fsum(gas[13:]), float(rows[-1]["nitrate"]) / SCALE)
            fluxes = [math.fsum(float(r[name]) for r in rows) for name in ("immobilized", "volatile", "removed")]
            assert (fluxes[2] == 0) == (sampled == "false")
            assert all(v >= 0 and math.isfinite(v) for v in (*prediction, *fluxes))
            if enabled == "false" or arm == "nitrate":
                assert fluxes[0] == 0
            max_residual = max(max_residual, *(abs(float(r["residual"])) for r in rows))
            if setup == "fixed" and enabled == "false":
                idx = rate, opening, sampled, arm
                checked.add(idx)
                max_gap = max(max_gap, *(abs(x-y) for x, y in zip(prediction, reference[idx])))
            arms = groups.setdefault(k[:-1], {})
            assert arm not in arms
            arms[arm] = prediction
            comparisons.append((*k, *observed[arm], *prediction, *fluxes))
    assert len(comparisons) == 432 and checked == set(reference)
    assert max_gap < 0.001 and max_residual < 1e-10, (max_gap, max_residual)
    scores = []
    for k, arms in groups.items():
        assert set(arms) == set(ARMS)
        mae = [math.fsum(abs(arms[t][i] - observed[t][i]) for t in ARMS) / len(ARMS) for i in range(3)]
        contrasts = [arms["high"][i] - arms["nitrate"][i] for i in range(3)]
        ordered = all(arms[x][2] > arms[y][2] for x,y in zip(ARMS, ARMS[1:]))
        scores.append((*k, *mae, *contrasts, ordered))
    assert len(scores) == 108
    for enabled in ("true", "false"):
        contrasts = [r for r in scores if r[2] == enabled]
        assert len(contrasts) == 54
        print("Immobilization", enabled, "of 54 comparisons, early gas increases",
              sum(r[-4] > 0 for r in contrasts), "late gas decreases",
              sum(r[-3] < 0 for r in contrasts), "nitrate ordered", sum(r[-1] for r in contrasts),
              "all three", sum(r[-4] > 0 and r[-3] < 0 and r[-1] for r in contrasts))
    fields = "early_kg_ha late_kg_ha final_mg_kg".split()
    write_csv(folder/"comparisons.csv", [*KEY, *["observed_"+s for s in fields], *["rust_"+s for s in fields],
              "immobilized_kg_ha", "volatilized_kg_ha", "sampled_kg_ha"], comparisons)
    write_csv(folder/"scores.csv", [*KEY[:-1], *["mae_"+s for s in fields],
              *["high_minus_nitrate_"+s for s in fields], "nitrate_order"], scores)
    print(f"432 trajectories, {len(checked)} Forest checks. Max endpoint difference {max_gap:.6g}, "
          f"max N balance residual {max_residual:.6g} kg/ha")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--native-lib", type=Path, help="Output directory of build_wepp_wq_library.sh")
    args = parser.parse_args()
    folder = args.destination.resolve()
    observed, reference = observations(args.forest), native(args.forest)
    folder.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as scratch:
        run_core(Path(scratch), folder/"daily.csv")
    score(folder, observed, reference)
    if args.native_lib:
        check_library(args.forest, args.native_lib, folder)


if __name__ == "__main__":
    main()
