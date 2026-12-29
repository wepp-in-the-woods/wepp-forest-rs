"""Generate complete paired GW8 hill histories. No edits to GW0 projects."""

import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

GW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GW / "gw01"))
from prepare import deck, roots, sha, passes

sys.path.insert(0, str(GW.parent / "20261228_sediment/outlet"))
from hills import record


def stage(case, src, root):
    runs = root / "runs"
    runs.mkdir(parents=True)
    frozen = next(
        r for r in csv.DictReader((GW / "gw01/inputs.csv").open()) if r["case"] == case
    )
    old = src / "runs" / deck(case)
    assert sha(old) == frozen["deck_sha256"]
    text = old.read_text()
    network = tomllib.loads(text)["inputs"]
    digest = hashlib.sha256()
    for name in sorted(v for v in network.values() if isinstance(v, str)):
        target = runs / name
        shutil.copyfile(old.parent / name, target)
        digest.update(name.encode() + b"\0" + bytes.fromhex(sha(target)))
    checks = passes(case)
    for row in network["hillslopes_block"]:
        name = row["pass_file"]
        got = sha(old.parent / name)
        assert got == checks[row["hillslope_id"]]
        digest.update(name.encode() + b"\0" + bytes.fromhex(got))
    assert digest.hexdigest() == frozen["inputs_sha256"]
    (runs / "pw0.run.toml").write_text(
        text.replace("runfile-v1", "runfile-v3")
        .replace('gwcoeff = "gwcoeff.txt"\n', "")
        .replace('channel = "pw0.chn"', 'channel = "pw0.channel.toml"')
    )
    (runs / "pw0.channel.toml").write_text(
        'schema = "wepp-forest-channel-groundwater-v2"\nhydraulics = "pw0.chn"\n'
    )
    soil = runs / "pw0.sol"
    before = soil.read_bytes()
    assert before.count(b"1 10000 0.0001") == int(frozen["reaches"])
    soil.write_bytes(before.replace(b"1 10000 0.0001", b"0 0 0"))
    hills = root / "hills"
    hills.mkdir()
    for i in range(1, len(checks) + 1):
        path = old.parent / f"p{i}.run.toml"
        text = path.read_text()
        cfg = tomllib.loads(text)
        assert cfg["years"] == int(frozen["years"]) and cfg["hillslope_id"] == i
        assert cfg["distributed_hydrology"] and cfg["water_balance"] == "hourly"
        assert cfg["inputs"]["snow"]["snowpack_model"] == "single_layer_hourly"
        for role, name in cfg["inputs"].items():
            if (
                isinstance(name, str)
                and role != "gwcoeff"
                and not (hills / name).exists()
            ):
                shutil.copyfile(old.parent / name, hills / name)
        (hills / path.name).write_text(
            text.replace("runfile-v1", "runfile-v2").replace(
                'gwcoeff = "gwcoeff.txt"\n', ""
            )
        )
    print(case, "verified archived passes and inputs", len(checks), flush=True)


def generate(root, exe):
    runs = root / "hills"
    paths = [
        runs / f"p{i + 1}.run.toml" for i in range(len(list(runs.glob("p*.run.toml"))))
    ]
    inventory = []
    for i, path in enumerate(paths, 1):
        cfg = tomllib.loads(path.read_text())
        roles = {
            k: sha(runs / v) for k, v in cfg["inputs"].items() if isinstance(v, str)
        }
        inventory.append([i, sorted(dict(roles, run=sha(path)).items())])
    out = root / "output"
    with (root / "hill.log").open("x") as f:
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
    end = str(1979 + cfg["years"]) + "-12-31"
    hill = record(
        keys["hill"]["values"][:6]
        + [sha(exe), ["wepp-gregorian-v1", "1980-01-01", end], inventory]
    )
    hashes = [[i, sha(out / f"H{i}.hbp")] for i, _ in inventory]
    tables = [
        [i, sha(out / "interchange" / f"H{i}.recharge.parquet")] for i, _ in inventory
    ]
    receipt = record([keys["receipt"]["values"][0], hill["sha256"], hashes, tables])
    (out / "H.recharge.json").write_text(
        json.dumps({"hill": hill, "receipt": receipt}, separators=(",", ":"))
    )
    print(root.name, "generated", len(paths), "passes", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    a, b, root, exe = map(Path, sys.argv[1:5])
    for case in sys.argv[5:]:
        dest = root / case
        stage(case, roots(a, b)[case], dest)
        generate(dest, exe.resolve())
