"""Scratch GW2 receipt authority. WEPPpy publication remains GW7."""

import hashlib
import json
import shutil
import sys
import tomllib
from pathlib import Path

root, writer = map(Path, sys.argv[1:])
runs = root / "runs"
keys = json.loads((Path(__file__).resolve().parents[1] / "gw2/keys.json").read_bytes())


def record(vals):
    digest = hashlib.sha256(
        json.dumps(vals, separators=(",", ":")).encode()
    ).hexdigest()
    return {"values": vals, "sha256": digest}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bind(folder, n, prefix="hill"):
    hills, passes, tables = [], [], []
    for i in range(1, n + 1):
        deck = runs / f"{prefix}{i}.toml"
        inputs = tomllib.loads(deck.read_text())["inputs"]
        roles = {k: digest(runs / v) for k, v in inputs.items() if isinstance(v, str)}
        roles["run"] = digest(deck)
        hills.append([i, sorted(roles.items())])
        passes.append([i, digest(folder / f"H{i}.hbp")])
        tables.append([i, digest(folder / "interchange" / f"H{i}.recharge.parquet")])
    hill = record(
        keys["hill"]["values"][:6]
        + [digest(writer), ["wepp-gregorian-v1", "0001-01-01", "0003-12-31"], hills]
    )
    receipt = record([keys["receipt"]["values"][0], hill["sha256"], passes, tables])
    (folder / "H.recharge.json").write_text(
        json.dumps({"hill": hill, "receipt": receipt}, separators=(",", ":"))
    )


if __name__ == "__main__":
    bind(root / "output", 1000)
    fork = root / "forkhill"
    (fork / "interchange").mkdir(parents=True, exist_ok=True)
    for i in range(1, 9):
        for name in [f"H{i}.hbp", f"interchange/H{i}.recharge.parquet"]:
            shutil.copyfile(root / "output" / name, fork / name)
    bind(fork, 8)
    f = runs / "fork.toml"
    f.write_text(f.read_text().replace("../output/", "../forkhill/"))
    (runs / "paired.toml").write_text(
        (runs / "gw.toml").read_text().replace("../output/", "../paired/")
    )
