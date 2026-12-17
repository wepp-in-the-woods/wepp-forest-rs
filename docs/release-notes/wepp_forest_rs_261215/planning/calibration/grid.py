"""Stage the Rust 1.0.0 basin trials from the two archived reference decks."""

import hashlib
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3] / "work-packages/20261216_blackwood_cedar_110"
sys.path.insert(0, str(STUDY))
import replay

BASE = {"black": "115_0", "cedar": "ref_ref"}
DIGEST = {
    "black": "a007441071559087ab9b3feceabd52277271dd37738ce61041ab6d2240ea870f",
    "cedar": "c3e1d55fecfb347a5637db01e5d336213983d95680411bdc463a17fefef19f98",
}
CASES = {
    "black": [f"{p}_{t}" for p, t in product([110, 115, 120], [0, 10, 15, 20])],
    "cedar": [
        f"{k}_{c}"
        for k, c in product(["ref", "rock1250", "rock625"], ["ref", "kcb105", "kcb1"])
    ],
}


def settings(site, case):
    x, y = case.split("_")
    if site == "black":
        return {
            "precip_pct": int(x),
            "threshold_C": -int(y) / 10,
            "bedrock_factor": 0.25,
            "kcb": 0.65,
        }
    return {
        "precip_pct": 100,
        "threshold_C": -2,
        "bedrock_factor": replay.rock.get(x, 0.25),
        "kcb": replay.crop.get(y, 1.1),
    }


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage(work, site, case):
    """Render 1.0.0 inputs. The optional climate cache contains scaled originals."""
    assert case in CASES[site]
    runs = work / "runs" / site / case / "runs"
    runs.mkdir(parents=True)
    src = work / ("forest" if site == "black" else "cedar") / "runs"
    x, y = case.split("_")
    for p in src.iterdir():
        if p.suffix in (".err", ".toml") or p.name == "channel_sediment.txt":
            continue
        q = runs / p.name
        if site == "cedar":
            replay.stage(p, q, site, y if p.name == "pmetpara.txt" else x)
        elif p.suffix == ".cli":
            cached = work / "climate" / x / p.name
            cached.parent.mkdir(parents=True, exist_ok=True)
            if not cached.exists():
                replay.stage(p, cached, site, "ref" if x == "115" else "u" + x)
            q.symlink_to(cached)
        elif p.name == "snow.txt" and int(y):
            assert p.read_text().startswith("0.0")
            q.write_text(p.read_text().replace("0.0", str(-int(y) / 10), 1))
        else:
            q.symlink_to(p.resolve(strict=True))
    for p in runs.glob("*.run"):
        water = p.name == "pw0.run"
        text = replay.render(p, text_output=water)
        if site == "black" and water:
            text += "\n[inputs.channel_sediment]\nsettling_factor = 0.1\nremobilization_share = 0.5\n"
        p.with_suffix(".run.toml").write_text(text)
    fingerprint = replay.inputs_hash(runs)
    if case == BASE[site]:
        assert fingerprint == DIGEST[site]
    return fingerprint


def cedar_stop(folder):
    log = folder / "298.log"
    if folder.name != "rock1250_kcb1" or not log.is_file():
        return False
    text = log.read_text()
    return (
        "hour 19: ENRICH class supply deficit" in text and "OFE 3, 1993 day 341" in text
    )


def run(work, site, case, jobs):
    exe = work / "old"
    assert digest(exe) == replay.hashes["old"]
    root = work / "runs" / site / case
    runs = root / "runs"
    out = root / "output"
    out.mkdir()
    extra = ["--forest-sources"] if site == "cedar" else []
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    env["TMPDIR"] = str(root)

    def launch(args, stream, log):
        with log.open("w") as err:
            subprocess.run(
                [exe, *args, *extra],
                cwd=runs,
                env=env,
                stderr=err,
                stdout=stream,
                check=True,
            )

    def hill(i):
        target = out / f"H{i}.hbp"
        tmp = target.with_suffix(".temp")
        with tmp.open("wb") as stream:
            launch(
                ["write-pass", runs / f"p{i}.run.toml", str(i)],
                stream,
                root / f"{i}.log",
            )

        tmp.replace(target)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(hill, range(1, 865 if site == "cedar" else 587)))
    launch(
        ["watershed", runs / "pw0.run.toml", root / "routed", "--threads", str(jobs)],
        subprocess.DEVNULL,
        root / "route.log",
    )
    (root / "done").touch()


if __name__ == "__main__":
    # Run from fresh directories. Use stage alone for the deck audit.
    work = Path(sys.argv[1]).resolve()
    for site, cases in CASES.items():
        for case in cases:
            print(site, case, stage(work, site, case), flush=True)
            if sys.argv[2] != "stage":
                try:
                    run(work, site, case, int(sys.argv[2]))
                except subprocess.CalledProcessError as err:
                    if not (
                        err.cmd[1] == "write-pass"
                        and err.cmd[3] == "298"
                        and cedar_stop(work / "runs" / site / case)
                    ):
                        raise
                    print(
                        "Cedar 298 stopped at hour 19 of 1993 day 341. No score for this setting."
                    )
