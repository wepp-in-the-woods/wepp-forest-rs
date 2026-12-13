"""Vary texture, basal leakage and conductivity seen by the B2 tile routine."""
import csv
from itertools import product
from math import fsum
from pathlib import Path
import shutil
import subprocess
import sys

from b2_steps import BEFORE, AFTER, CALL, ROOT, check
from constraints import ENV, balance_errors, score
from replay_tile import BINARY, read_rows

# Blevins & Wilding (1968), Table 5. Mean horizon thickness in inches,
# sand and clay in percent. Keep the fixture's organic matter, CEC and
# rock fragments by depth to avoid silently assigning unreported properties.
TEXTURE = [(7.8, 17.7, 40.3), (6.7, 15.2, 46.7), (12., 14.8, 48.5),
           (14.8, 14.2, 47.8), (10.3, 16.2, 45.1)]
K = {"derived": "", "auger": "0.127", "drawdown": "20.828"}


def soil_file(original, texture, bed):
    lines = original.splitlines()
    assert lines[0] == "2006.2" and lines[-1] == "1 1 0.01"
    lines[-1] = f"1 1 {bed}"
    if texture == "regional":
        depth = 0
        horizons = []
        for inches, sand, clay in TEXTURE:
            depth = round(depth + inches*25.4, 2)
            horizons.append((depth, sand, clay))
        # The mean B3g ends at 1310.64 mm. Use Table 5 C to 1350 mm.
        horizons.append((1350., 18.3, 40.3))
        breaks = sorted({228.6, 1320.8} | {h[0] for h in horizons})
        header = lines[3].split()
        header[2] = str(len(breaks))
        new = lines[:3] + [" ".join(header)]
        for z in breaks:
            _, sand, clay = next(h for h in horizons if h[0] >= z)
            rest = next(l.split()[3:] for l in lines[4:-1] if float(l.split()[0]) >= z)
            new.append(" ".join([str(z), str(sand), str(clay), *rest]))
        lines = new + lines[-1:]
    return "\n".join(lines)+"\n"


def build(work, steps):
    work.mkdir()
    for name in ("examples", "src", "third_party"):
        shutil.copytree(ROOT / name, work / name)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copy(ROOT / name, work)
    shutil.copy(steps / "reference", work)
    soil = work / "src/continuous/soil.rs"
    source = soil.read_text()
    # Substitute only in the copy sent to DRAIN. Preserve each layer's
    # relative frozen-soil adjustment. Leave vertical flow and ET alone.
    probe = """
        if let Some(value) = std::env::var("PROBE_K").ok().filter(|s| !s.is_empty()) {
            let k = value.parse::<f32>().unwrap() / 3.6e6;
            for (out, layer) in profile.iter_mut().zip(&self.layers) {
                assert!(layer.ks > 0.);
                out.conductivity = k * (layer.frost_mean_k / layer.ks);
            }
        }
        use std::fmt::Write as _;
        let mut log = String::new();
"""
    # Buffer one complete snapshot before writing.
    trace = (BEFORE + CALL + AFTER).replace('eprintln!();', 'eprintln!("{}", log);')
    trace = trace.replace("eprint!(", "let _ = write!(log, ")
    assert source.count(CALL) == 1
    soil.write_text(source.replace(CALL, probe + trace))
    subprocess.run(["cargo", "build", "--release", "--locked", "--target-dir", work / "target"],
                   cwd=work, env=ENV, check=True)


def replay(work, tile, texture, bed, method, mode):
    case = work / f"{texture}-{bed}-{method}"
    folder = case / mode
    runs = folder / "runs"
    shutil.copytree(tile / mode / "runs", runs)
    soil = runs / "p2.sol"
    soil.write_text(soil_file(soil.read_text(), texture, bed))
    env = dict(ENV, PROBE_K=K[method])
    binary = BINARY if method == "derived" else work / "target/release/wepp-forest-rs"
    with (folder / "daily.csv").open("xb") as stream:
        subprocess.run([binary, "run", "p2.run"], cwd=runs, env=env, stdout=stream,
                       stderr=subprocess.DEVNULL if method != "derived" else None, check=True)
    if (texture, bed, method) == ("library", "0.01", "derived"):
        assert (folder / "daily.csv").read_bytes() == (tile / mode / "daily.csv").read_bytes()
    check(mode, case, case, env, binaries=work)
    return list(read_rows(folder / "daily.csv"))


def main():
    forest, tile, steps, dest = (Path(x).resolve() for x in sys.argv[1:])
    region = forest / "docs/work-packages/20261206_weppwq_measured_fields/regional/eastern-corn-belt"
    with (region / "daily-targets.csv").open() as stream:
        targets = list(csv.DictReader(stream))
    assert len(targets) == 1096
    groups = {"all": range(len(targets)),
              "open": [i for i, t in enumerate(targets) if t["inferred_drain_state"] == "open"]}
    build(dest, steps)
    with (dest / "soil.csv").open("x") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("texture bed_mm_h tile_K mode group days obs_mm sim_mm positive low within high "
                        "missed first first_obs_mm first_sim_mm peak peak_obs_mm peak_sim_mm "
                        "dec29_2015_mm may5_2017_mm runoff_mm deep_mm max_abs_balance_mm total_balance_mm".split())
        for params in product(("library", "regional"), ("0.01", "0.001"), K, ("daily", "hourly")):
            print(*params, flush=True)
            rows = replay(dest, tile, *params)
            errors, _ = balance_errors(rows)
            assert len(rows) == 1826 and all(0 <= r["tile_mm"] <= 20.0001 for r in rows)
            for summary in score(rows, targets, groups, 20.0001):
                group = groups[summary[0]]
                period = rows[638:638+len(targets)]
                assert period[0]["julian_day"] == 274 and period[0]["simulation_year"] == 2
                events = [period[i]["tile_mm"] for i,t in enumerate(targets)
                          if t["date"] in ("2015-12-29", "2017-05-05")]
                water = [round(fsum(period[i][key] for i in group), 5) for key in ("qofe_mm", "deep_percolation_mm")]
                writer.writerow([*params, *summary[:9], *summary[11:], *events, *water,
                                 round(max(map(abs, errors)), 9), round(fsum(errors), 9)])
            out.flush()


if __name__ == "__main__":
    main()
