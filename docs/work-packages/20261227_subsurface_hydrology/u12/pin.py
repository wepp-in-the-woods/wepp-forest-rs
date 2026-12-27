"""Verify archived identities before any U1 replay. Write only in scratch."""

import csv
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parent
sys.path.insert(0, str(P / "d6_group"))
from make import ARCH, digest, sub
from panel import hills
from run import FIELDS

__all__ = ["ARCH", "FIELDS", "GROUP", "HERE", "deck", "path", "sub"]

GROUP = Path("/workdir/scratch/forest-group.WdIqCDsY")
SOURCE = Path("/workdir/scratch/forest-d6.jbgPoGgb")


def rows(f):
    with f.open() as stream:
        return list(csv.DictReader(stream))


def path(home, g, b, h, m):
    return home / g / b / str(h) / m / "candidate"


def deck(b, h, m):
    return (
        GROUP / "layouts" / b / m / "1/runs"
        if h == 1
        else ARCH / "decks" / b / str(h) / m
    )


def check(job):
    name, p, row = job
    folder = p / "hills" / row["hill"]
    for k, relative in [
        ("hbp", "H" + row["hill"] + ".hbp"),
        ("wat", "interchange/H.wat.parquet"),
        ("pass", "interchange/H.pass.parquet"),
    ]:
        assert digest(folder / relative) == row[k], (p, k)
    return [
        name,
        row["basin"],
        row["hill"],
        row["mode"],
        row["wat"],
        row["pass"],
        row["hbp"],
    ]


def verify(out):
    assert len(list(hills())) == 75
    jobs = []
    for r in rows(P / "d6_coupled/records.csv"):
        src = ARCH / "first_year" if r["hill"] == "61" else ARCH
        jobs.append((r["grid"], path(src, r["grid"], r["basin"], r["hill"], "D"), r))
    for f in ["field", "plane"]:
        for r in rows(P / f"d6_group/{f}.csv"):
            g = r["trial"]
            if g not in ["plane", "field", "season", "wide", "cascade", "single"]:
                continue
            if g == "field" and r["mode"] == "D":
                continue
            home = GROUP / ({"season": "season", "wide": "wide"}.get(g, ""))
            tag = {
                "plane": "localplane",
                "single": "single",
                "cascade": "newcascade",
            }.get(g, "local")
            jobs.append((g, path(home, tag, r["basin"], r["hill"], r["mode"]), r))
    with ThreadPoolExecutor(8) as pool:
        hashes = list(pool.map(check, jobs))
    with (out / "controls.csv").open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [["run", "basin", "hill", "mode", "wat", "pass", "hbp"], *hashes]
        )
    # Keep the original-geometry standard references distinct. The paired
    # single-column run should reproduce the original competing-drainage arm.
    old = []
    for r in rows(P / "d6/records.csv"):
        b, h, arm = r["basin"], int(r["hill"]), r["arm"]
        if r["grid"] == "source" and r["mode"] == "S" and (b, h) in FIELDS:
            root = SOURCE / "source" / b / str(h) / "S" / arm
            row = check((arm, root, r))
            if arm == "candidate":
                assert ["single", *row[1:]] in hashes
            old.append(row)
    assert len(old) == 2 * len(FIELDS)
    with (out / "historical.csv").open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(
            [["arm", "basin", "hill", "mode", "wat", "pass", "hbp"], *old]
        )
    extra = {}
    for arm in ["legacy", "candidate"]:
        model = SOURCE / arm / "model"
        extra[arm + "/binary"] = digest(model / "target/release/wepp-forest-rs")
        for k in ["driver", "hourly", "wave", "forcing"]:
            extra[arm + "/" + k] = digest(model / f"src/continuous/{k}.rs")
    (out / "historical.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in sorted(extra.items()))
    )
    manifest = {}
    for key, home in [
        ("distributed", ARCH / "candidate"),
        ("paired", GROUP),
        ("trace", GROUP / "trace"),
        ("season", GROUP / "season"),
        ("wide", GROUP / "wide"),
    ]:
        model = home / "model"
        binary = digest(model / "target/release/wepp-forest-rs")
        assert (
            binary
            in (
                P
                / (
                    "d6_coupled/README.md"
                    if key == "distributed"
                    else "d6_group/methods.md"
                )
            ).read_text()
        )
        manifest[key + "/binary"] = binary
        for file in [
            "driver.rs",
            "scheduled.rs",
            "hourly.rs",
            "coupled_soil.rs",
            "forcing.rs",
        ]:
            manifest[key + "/" + file] = digest(model / "src/continuous" / file)
    for k in ["scheduled.rs", "coupled_soil.rs"]:
        assert manifest["distributed/" + k] in (P / "d6_coupled/README.md").read_text()
    for b, h in FIELDS + [("cedar", 1), ("blackwood", 1)]:
        decks = []
        for m in "DS":
            base = deck(b, h, m)
            record = base / f"p{h}.run.toml"
            run = tomllib.loads(record.read_text())
            assert run.pop("distributed_hydrology", False) == (m == "D")
            data = {p.name: digest(p) for p in base.iterdir() if p.is_file()}
            for k, v in data.items():
                manifest[f"{b}/{h}/{m}/{k}"] = v
            data.pop(record.name)
            decks.append((run, data))
        assert decks[0] == decks[1], (b, h)
    (out / "inputs.sha256").write_text(
        "".join(f"{v}  {k}\n" for k, v in sorted(manifest.items()))
    )
    for name in [
        "controls.csv",
        "inputs.sha256",
        "historical.csv",
        "historical.sha256",
    ]:
        if (HERE / name).exists():
            assert digest(out / name) == digest(HERE / name)
    print(len(hashes), "reference triplets", len(manifest), "manifest entries")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
