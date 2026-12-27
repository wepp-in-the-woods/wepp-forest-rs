"""Hash actual D1 inputs and passes, including the routed historical references."""

import csv
import hashlib
import sys
import tomllib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from observe import FIELD, FINE, PLANES, ROOT, SNOW, SURFACE, cases, source
from panel import RUNS, restore

sys.path.insert(0, str(SNOW / "n5"))
from stage import digest

N5 = Path("/workdir/blackwood.snowpack.1000/n5")
S12 = Path("/workdir/blackwood-three-TOsLHmyQ")
STUDY = SNOW.parent / "20261223_blackwood_diagnosis"
BIN = "model/target/release/wepp-forest-rs"


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def manifest(work):
    files = defaultdict(dict)

    def add(key, path, expected=None):
        path = Path(path)
        assert path.stat().st_size > 0 or path.name in ("tc.txt", "wepp_ui.txt"), path
        with path.open("rb") as f:
            assert not f.read(64).startswith(b"version https://git-lfs"), path
            f.seek(0)
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        if expected:
            assert sha == expected, (path, sha, expected)
        files[key][str(path)] = sha
        return sha

    def deck(key, folder, expected=None):
        hashes = {p.name: add(key, p) for p in folder.iterdir()}
        if expected:
            assert digest(hashes) == expected, (folder, digest(hashes), expected)

    def check(job):
        key, home, h, sha = job
        add(key, home / f"hills/{h}/H{h}.hbp", sha)

    jobs = []
    for r in rows(SNOW / "n5/inputs.csv"):
        if r["case"] in ("legacy", "both"):
            name = r["mode"] + "-" + r["case"]
            home = N5 / r["basin"] / name
            deck(f"N5/{r['basin']}/{name}/inputs", home / "runs", r["sha256"])
    for r in rows(SNOW / "n5/passes.csv"):
        b, m = r["basin"], r["model"]
        if m.endswith(("legacy", "both")):
            jobs.append(
                (
                    f"N5/{b}/{m}/passes",
                    N5 / b / m / ("retry" if r["trial"] == "True" else "."),
                    r["hill"],
                    r["pass_sha256"],
                )
            )
    assert len(jobs) == 4 * (864 + 601)
    for m in ("standard", "distributed"):
        root = S12 / "P25/full" / m
        deck("S12/" + m + "/inputs", root / "runs")
        for r in rows(STUDY / f"calibrated/{m}-passes.csv"):
            h = r["hill"]
            add("S12/" + m + "/inputs", root / f"runs/p{h}.run.toml", r["deck_sha256"])
            jobs.append(("S12/" + m + "/passes", root, h, r["hbp_sha256"]))
        add(
            "S12/model",
            root.parent / "model",
            (root / "model.sha256").read_text().strip(),
        )
    native = S12 / "F25/p120_t15"
    for folder in [native, *sorted((native / "hills").iterdir())]:
        for line in (folder / "inputs.sha256").read_text().splitlines():
            sha, path = line.split()
            add("F25/input", folder / path, sha)
    for line in (
        (STUDY / "lateral/availability/passes-F25.sha256").read_text().splitlines()
    ):
        sha, path = line.split()
        add("F25/passes", native / path, sha)
    for r in rows(SNOW / "drainage/passes.csv"):
        b, m, arm = r["basin"], r["mode"], r["arm"]
        if arm in ("control", "room"):
            home = FIELD.parent / "panel" / b / (m if arm == "control" else m + "-room")
            jobs.append((f"{arm}/{b}/{m}/passes", home, r["hill"], r["sha256"]))
    for folder, table in [(PLANES, "spacing"), (FINE, "invariance")]:
        for r in rows(SNOW / table / "audit.csv"):
            b, m, arm = r["basin"], r["mode"], r["arm"]
            if arm in ("control", "room"):
                home = folder / b / f"{m}-{arm}-{r['n']}"
                deck(f"{table}/{arm}/inputs", home / "runs")
                jobs.append((f"{table}/{arm}/passes", home, 1, r["pass_sha256"]))
    for r in cases():
        jobs.append(("surface/passes", source(r), r["hill"], r["pass_sha256"]))
    maps = pd.read_csv(SNOW / "conductivity/inputs.csv")
    for (b, m), group in maps.groupby(["basin", "mode"]):
        folder = FIELD / b / f"{m}-room/runs"
        deck(f"panel/{b}/{m}", folder)
        for name in ("trial", "inflow", "study-arm"):
            add("panel/scratch", folder.parent / name)
        levels = (folder / "pmetpara.txt").read_text().splitlines()[1:]
        assert all(
            float(x.split(",")[1]) == (0.8 if b == "cedar" else 0.95) for x in levels
        )
        for h, entries in group.groupby("hill"):
            raw = Path("/wc1/runs") / RUNS[b]
            for key in entries.mapping:
                add("raw/soil/" + b, raw / "soils" / (key.split("-")[0] + ".sol"))
            prior = ROOT / f"forest-link.074jg3/{b}/{m}-same/runs/p{h}.sol"
            add("prepared/" + b, prior)
            text = (folder / f"p{h}.sol").read_text()
            assert text.startswith("7778") and restore(prior, entries) == text
            config = tomllib.loads((folder / f"p{h}.run.toml").read_text())
            assert config.get("distributed_hydrology", False) == (m == "D")
            assert config["water_balance"] == "hourly" and config["years"] == (
                24 if b == "cedar" else 46
            )
            snow = config["inputs"]["snow"]
            assert (
                snow["albedo"] == 0.5
                and snow["snowpack_model"] == "single_layer_hourly"
            )
            assert snow["precipitation_phase"] == "harder_pomeroy_hourly"
            assert snow["hp_phase_temperature_offset_c"] == 0
            climate = f"p{h}.cli"
            staged = folder / climate
            assert (
                staged.read_bytes()
                == (N5 / b / f"{m}-both/runs" / climate).read_bytes()
            )
            if b == "blackwood" and m == "D":
                src = raw / "wepp/runs" / climate
                add("raw/blackwood/climate", src)
                x = np.loadtxt(src, skiprows=15)
                x[:, 3] *= 1.2
                np.testing.assert_allclose(
                    x,
                    np.loadtxt(staged, skiprows=15),
                    atol=0,
                    rtol=2 * np.finfo(float).eps,
                )
    for name in (
        "masks",
        "centers",
        "observations",
        "cedar",
        "blackwood",
        "surveys",
        "storms",
    ):
        add("observations", SNOW / f"n5/{name}.csv")
    for p in (
        SNOW / "interflow/sources.csv",
        SNOW / "roots/exceptions.csv",
        SNOW / "contacts/prepared.csv",
        Path("Cargo.lock"),
        Path("uv.lock"),
    ):
        add("dependencies", p)
    for p in (
        N5 / "model",
        N5 / "refined",
        N5 / "trace/target/release/wepp-forest-rs",
        FIELD / BIN,
        SURFACE / BIN,
        ROOT / "forest-contact.4XWyOX" / BIN,
        ROOT / "forest-roots.xkvIEE" / BIN,
        work / "stock/target/release/wepp-forest-rs",
        work / "trace1" / BIN,
        work / "trace2" / BIN,
        *Path("/workdir/blackwood-s7-11-wJBQjzfU/rerun/260430").glob("wepp_260430*"),
    ):
        add("binaries", p)
    for root in (
        FIELD,
        SURFACE,
        ROOT / "forest-contact.4XWyOX",
        ROOT / "forest-roots.xkvIEE",
    ):
        for p in (root / "model/src").rglob("*.rs"):
            add(root.name + "/source", p)
    for p in (work / "stock").glob("*/*/output/H421.hbp"):
        add("stock/passes", p)
    assert len(files["stock/passes"]) == 4
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(check, jobs))
    print("passes checked", len(jobs), flush=True)

    with (work / "files.sha256").open("w") as f, (work / "manifest.csv").open("w") as g:
        out = csv.writer(g, lineterminator="\n")
        out.writerow(["group", "count", "sha256"])
        for key, items in sorted(files.items()):
            if key == "binaries":
                for name, sha in sorted(items.items()):
                    out.writerow([name, 1, sha])
            else:
                out.writerow([key, len(items), digest(items)])
            for name, sha in sorted(items.items()):
                print(sha, name, sep="  ", file=f)


if __name__ == "__main__":
    manifest(Path(sys.argv[1]))
