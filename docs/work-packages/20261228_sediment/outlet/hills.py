"""Manual GW7 Blackwood generation for the complete observation prefix."""

import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
GW = HERE.parents[1] / "20261228_groundwater"


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def record(data):
    return {
        "values": data,
        "sha256": hashlib.sha256(
            json.dumps(data, separators=(",", ":")).encode()
        ).hexdigest(),
    }


def build(src, exe, root):
    root.mkdir(exist_ok=True)
    assert sha(exe) == json.loads((GW / "gw7/evidence.json").read_text())["executable"]
    hills = []
    inputs = {}

    def stage(i):
        old = src / "runs" / f"p{i}.run.toml"
        deck = old.read_text()
        data = tomllib.loads(deck)
        assert (
            data["hillslope_id"] == i
            and data["years"] == 46
            and data["distributed_hydrology"]
        )
        assert data["inputs"]["snow"]["snowpack_model"] == "single_layer_hourly"
        deck = (
            deck.replace("runfile-v1", "runfile-v2")
            .replace("years = 46", "years = 13")
            .replace('gwcoeff = "gwcoeff.txt"\n', "")
            .replace("[outputs]", '[outputs]\npass_layout = "interval_recharge"')
        )
        new = runs / old.name
        new.write_text(deck)
        roles = {"run": sha(new)}
        inputs[old.name] = sha(old)
        for k, v in tomllib.loads(deck)["inputs"].items():
            if isinstance(v, str):
                if v not in inputs:
                    shutil.copyfile(src / "runs" / v, runs / v)
                    inputs[v] = sha(src / "runs" / v)
                    assert inputs[v] == sha(runs / v)
                roles[k] = inputs[v]
        hills.append([i, sorted(roles.items())])
        return new

    runs = root / "hills"
    runs.mkdir()
    ids = range(1, 602)
    paths = [stage(i) for i in ids]
    (root / "inputs.json").write_text(json.dumps(inputs, sort_keys=True))
    out = root / "output"
    with (root / "hill.log").open("w") as f:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                exe,
                "hillslopes",
                out,
                *paths,
                "--threads",
                "16",
                "--progress-json",
            ],
            stdout=f,
            stderr=f,
            check=True,
        )
    keys = json.loads((GW / "gw2/keys.json").read_bytes())
    hill = record(
        keys["hill"]["values"][:6]
        + [sha(exe), ["wepp-gregorian-v1", "1980-01-01", "1992-12-31"], hills]
    )
    passes = [[i, sha(out / f"H{i}.hbp")] for i in ids]
    tables = [[i, sha(out / "interchange" / f"H{i}.recharge.parquet")] for i in ids]
    receipt = record([keys["receipt"]["values"][0], hill["sha256"], passes, tables])
    (out / "H.recharge.json").write_text(
        json.dumps({"hill": hill, "receipt": receipt}, separators=(",", ":"))
    )


if __name__ == "__main__":
    build(*(Path(p).resolve() for p in sys.argv[1:]))
