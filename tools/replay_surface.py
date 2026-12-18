"""Replay complete histories with and without the experimental surface pools."""
from convert_run import stage_control
import argparse
from collections import defaultdict
import filecmp
import math
import os
from pathlib import Path
import re
import subprocess
import zipfile

from replay_wq import FOREST, ROOT, audit, read_rows, stage

EXAMPLE = ROOT / "docs/work-packages/20261212_surface_implementation/surface.toml"
PROFILE = ROOT / "examples/wq/coupled.toml"
CASES = {
    "annual": ("p1", 2005, 3, 1, 3),
    "silage": ("p1", 2005, 3, 1, 3),
    "indian_spray": ("p2", 2017, 1, 1, 3),
    "multi": ("p11", 2000, 3, 3, 3),
}


def check_surface(folder, ledger):
    def key(row):
        return row["ofe"], row["year"], row["julian_day"]

    def close(x, y):
        assert math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-11), (idx, x, y)

    burial = defaultdict(float)
    for row in read_rows(folder / "carbon.csv"):
        idx = key(row)
        burial[idx] += row["buried_c"]
        close(row["opening_c"] + row["buried_c"] + row["root_c"],
              row["respired_c"] + row["closing_c"])
    prior = {}
    worst = 0
    for row in read_rows(folder / "surface.csv"):
        idx = key(row)
        n = ledger[(*idx, 1)]
        close(row["closing_n"], n["surface"])
        close(row["buried_n"], n["burial"])
        close(row["buried_c"], burial.pop(idx))
        close(row["added_n"], n["residue_added"])
        close(row["removed_n"], n["residue_removed"])
        assert row["returned_n"] <= n["returned"] + 1e-12
        close(row["processed_n"] + row["turnover_n"],
              row["mineralized_n"] + row["active_transfer_n"])
        close(row["processed_c"], row["respired_c"] + 8 * row["immobilized_n"])
        for element in ("c", "n"):
            def mass(name):
                return row[name + "_" + element]

            slot = idx[0], element
            assert mass("opening") == prior.get(slot, mass("opening"))
            prior[slot] = mass("closing")
            stock = sum(mass(k) for k in ("fast", "slow", "pending", "live"))
            close(mass("closing"), stock + (row["unresolved_c"] if element == "c" else 0))
            net = (-row["respired_c"] if element == "c" else
                   row["immobilized_n"] - row["mineralized_n"] - row["active_transfer_n"])
            close(mass("opening") + mass("added") + mass("returned") + net,
                  mass("removed") + mass("buried") + mass("closing"))
            worst = max(worst, abs(mass("residual")))
    assert not burial and len(prior) == 2 * max(k[0] for k in ledger)
    print("largest surface residual", worst)


def replay(folder, stem, baseline):
    runs = folder / "runs"
    original = (runs / (stem + ".wq")).read_text()
    coupled = re.sub('model = "(stock|soiln)"', 'model = "coupled"', original)
    surface = "\n" + EXAMPLE.read_text()
    enabled = re.sub(r"(?ms)^\[denitrification\].*?(?=^\[|\Z)", PROFILE.read_text(), original)
    assert enabled != original
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    manifest = runs / "experiment.wq"
    binary = ROOT / "target/release/wepp-forest-rs"


    def run(out, config, program=binary, diagnostic=False):
        out.mkdir(exist_ok=True)
        manifest.write_text(config)
        if program == binary:
            wq = dict(config=manifest, budget=out/"ledger.csv", carbon=out/"carbon.csv")
            if diagnostic:
                wq["surface"] = out/"surface.csv"
            control = stage_control(runs / (stem + ".run"), water_quality=wq)
            options = env
        else:
            # Archived releases use positional controls and the Forest environment.
            control = stem + ".run"
            options = dict(env, WEPP_WQ_CONFIG=str(manifest),
                           WEPP_WQ_BUDGET_FILE=str(out/"ledger.csv"),
                           WEPP_WQ_CARBON_FILE=str(out/"carbon.csv"))
            if diagnostic:
                options["WEPP_WQ_SURFACE_FILE"] = str(out/"surface.csv")
        with (out / "daily.csv").open("wb") as stream:
            subprocess.run([program, "run", control], cwd=runs, env=options, check=True, stdout=stream)

    def compare(left, right):
        for name in ("daily.csv", "ledger.csv", "carbon.csv"):
            assert filecmp.cmp(left / name, right / name, shallow=False), (left, right, name)

    run(folder / "default", coupled)
    if baseline:
        run(folder / "parent", coupled, baseline.resolve())
        compare(folder / "parent", folder / "default")
        run(folder / "parent_surface", coupled + surface, baseline.resolve(), diagnostic=True)
    run(folder, enabled, diagnostic=True)
    if baseline:
        compare(folder / "parent_surface", folder)
        assert filecmp.cmp(folder / "parent_surface/surface.csv", folder / "surface.csv", shallow=False)
    run(folder / "quiet", coupled + surface)
    compare(folder, folder / "quiet")
    if folder.name == "annual":
        for config, error in [(coupled, "requires [denitrification.surface]"),
                              (original + surface, "requires the coupled model"),
                              (coupled + surface, "create WQ surface")]:
            manifest.write_text(config)
            wq = dict(config=manifest, surface=folder/"surface.csv")
            control = stage_control(runs / (stem + ".run"), water_quality=wq)
            result = subprocess.run([binary, "run", control], cwd=runs, capture_output=True, text=True)
            assert result.returncode and error in result.stderr, result.stderr
    manifest.write_text(enabled)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--washington", action="store_true")
    parser.add_argument("--baseline", type=Path, help="previous release executable")
    args = parser.parse_args()
    work = args.destination.resolve()
    stage(work, args.forest)
    cases = CASES.copy()
    if args.washington:
        archive = work / "washington.zip"
        archive.write_bytes(subprocess.check_output(["git", "-C", args.forest, "show",
            FOREST + ":docs/release-notes/wepp_261210_wqbeta6/washington-decks.zip"]))
        with zipfile.ZipFile(archive) as decks:
            decks.extractall(work)
        cases.update({"pullman-soiln": ("p2", 1, 30, 1, 2), "wilke-season": ("p2", 2023, 2, 1, 2)})
    for name, (stem, *shape) in cases.items():
        folder = work / name
        replay(folder, stem, args.baseline)
        old = audit(folder / "default", *shape)
        new = audit(folder, *shape)
        check_surface(folder, new)
        for plane in range(1, shape[2] + 1):
            keys = [k for k in new if k[0] == plane and k[3] == 1]
            for field in ("harvest", "immobilized"):
                peak = max(keys, key=lambda k: abs(new[k][field] - old[k][field]))
                print(name, plane, field, "period and peak", peak[1:3],
                      [(sum(data[k][field] for k in keys), data[peak][field])
                       for data in (old, new)])


if __name__ == "__main__":
    main()
