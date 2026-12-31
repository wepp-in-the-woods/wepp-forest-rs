"""Freeze Cedar inputs. Reuse R1 profiles and R2 fractions, with explicit missing-data handling."""

import shutil
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
R0 = PKG / "r0/results"
sys.path.append(str(PKG / "r1"))
from columns_r4 import ARMS
from replay import numeric, profile, put, sha


def deck(a):
    return "A" if a == "A" else "B" if a == "B" else "M"


def stage(gw, project, work):
    base = gw / "full/Map"
    manifest = {x[66:]: x[:64] for x in (R0 / "inputs.sha256").read_text().splitlines()}
    used = {}

    def checked(p):
        if p.is_relative_to(gw):
            key = "gw8/" + str(p.relative_to(gw))
        else:
            key = "project/" + str(p.relative_to(project))
        if key not in used:
            used[key] = sha(p)
            if key in manifest:
                assert used[key] == manifest[key], key
        return p

    checked(base / "verified.csv")
    checked(gw / "final/pair/wepp_forest_rs_261228")
    checked(gw / "full/candidate")
    assert "failed to find valid" in checked(project / "soils/61768.log").read_text()
    inv = pd.read_csv(R0 / "ofes.csv")
    assert len(inv) == 1904 and inv.hill.nunique() == 864
    inv["chosen"] = inv["mode"].where(~inv.tied & inv["mode"].ne(61768), inv.assigned)
    contacts = pd.read_csv(PKG / "r1/results/contacts.csv")
    cuts = set(zip(contacts.hill, contacts.ofe))
    assert len(cuts) == 71
    for a in ["A", "B", "M"]:
        (work / "inputs" / a).mkdir(parents=True, exist_ok=True)

    def copy(name):
        p = checked(base / "hills" / name)
        for a in ["A", "B", "M"]:
            dest = work / "inputs" / a / name
            if a == "A":
                shutil.copyfile(p, dest)
            else:
                dest.hardlink_to(work / "inputs/A" / name)

    for name in ["pmetpara.txt", "frost.txt"]:
        copy(name)
    result = work / "results"
    result.mkdir(exist_ok=True)
    cases = []
    for i, g in inv.groupby("hill"):
        for ext in ["cli", "man", "slp", "run.toml"]:
            copy(f"p{i}.{ext}")
        name = f"p{i}.sol"
        original = checked(base / "hills" / name)
        shutil.copyfile(original, work / "inputs/A" / name)
        rows = original.read_text().splitlines()
        j = rows.index("Any comments:") + 2
        new = {a: rows[:j] for a in ["B", "M"]}
        changes = {"A": 0, "B": 0, "M": 0}
        for r in g.itertuples():
            size = int(rows[j].rsplit("'", 1)[1].split()[0]) + 1
            old = rows[j : j + size]

            def block(key, header=old[0]):
                return profile(checked(project / f"soils/{key}.sol"), header)

            assert numeric(old) == numeric(block(r.assigned)), (i, r.ofe)
            for a, lines in new.items():
                proxy = a == "M" and r.chosen == 61829
                key = 61825 if proxy else r.chosen
                b = block(key) if proxy or key != r.assigned else old
                changes[a] += numeric(b) != numeric(old)
                lines.extend([*b, rows[j + size]])
                label = "R2" if proxy else "R1"
                unit = "61829 remainder proxy 61825" if proxy else f"SSURGO {key}"
                lines[4 + r.ofe] = (
                    f"# {label} OFE {r.ofe} | {unit} | {r.specialization}"
                )
            j += size + 1
        assert j == len(rows)
        for a, lines in new.items():
            (work / "inputs" / a / name).write_text("\n".join(lines) + "\n")
        for a in ARMS:
            target = work / a / str(i)
            target.mkdir(parents=True)
            f = target / "fractions"
            f.write_text(
                "".join(
                    f"{1 - r.mapped_rock if a.startswith('D') else 1.0} {int(a == 'D1' and (i, r.ofe) in cuts)}\n"
                    for r in g.itertuples()
                )
            )
            soil = work / "inputs" / deck(a) / name
            # A and D0 always get full independent builds, even on identical hills.
            source = a
            if a == "B" and changes["B"] == 0:
                source = "A"
            if a == "M" and not g.chosen.eq(61829).any():
                source = "B" if changes["B"] else "A"
            if a == "D1" and not any((i, n) in cuts for n in g.ofe):
                source = "D0"
            cases.append(
                {
                    "hill": i,
                    "arm": a,
                    "source": source,
                    "ofes": len(g),
                    "length": g.length_m.sum(),
                    "area": g.area_m2.sum(),
                    "changes": changes[deck(a)],
                    "fraction_sha": sha(f),
                    "soil_sha": sha(soil),
                }
            )
    c = pd.DataFrame(cases)
    prev = pd.read_csv(PKG / "r2/results/cases.csv")
    join = c.merge(prev, on=["hill", "arm", "fraction_sha", "soil_sha"])
    assert len(join) == 408, (
        prev.merge(join, how="left", indicator=True)
        .query('_merge=="left_only"')
        .hill.unique()
    )
    put(c, result / "cases.csv")
    put(
        inv[
            [
                "hill",
                "ofe",
                "tied",
                "leading_keys",
                "mode",
                "assigned",
                "chosen",
                "mapped_rock",
                "area_m2",
            ]
        ],
        result / "assignments.csv",
    )
    (result / "inputs.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in sorted(used.items()))
    )
    print(c.groupby(["arm", "source"]).size(), flush=True)


if __name__ == "__main__":
    stage(*map(Path, sys.argv[1:]))
