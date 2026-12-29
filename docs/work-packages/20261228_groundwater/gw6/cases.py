"""Manual integration matrix. All changes affect scratch copies only."""

import hashlib
import json
import shutil
import subprocess

from receipt import bind, root, runs, writer

exe = root / "candidate"
fork = (runs / "fork.toml").read_text()
definition = (runs / "fork.channel.toml").read_text()


def run(name, deck, workers=1, restart=None, reject=False, binary=exe):
    path = runs / (name + ".run.toml")
    path.write_text(deck)
    dest = root / name
    command = (
        [binary, "watershed", path]
        if restart is None
        else [binary, "watershed-resume", path, restart]
    )
    result = subprocess.run(
        [*command, dest, "--threads", str(workers)], capture_output=True, check=False
    )
    (root / (name + ".log")).write_bytes(result.stderr)
    if reject:
        assert (
            result.returncode > 0
            and b"panicked" not in result.stderr
            and not any(dest.rglob("*"))
        ), name
    else:
        assert result.returncode == 0, (name, result.stderr[-700:])
    return dest


def hashes(path):
    return {
        str(f.relative_to(path)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in path.rglob("*")
        if f.is_file()
    }


def changed_inputs(diag, cp):
    # Keep the original receipt and substitute a different valid HBP 3.0 for hill 1.
    folder = root / "replaced"
    shutil.copytree(root / "forkhill", folder)
    shutil.copyfile(root / "pulsehills/H1.hbp", folder / "H1.hbp")
    run("changed-pass", diag.replace("forkhill", "replaced"), restart=cp, reject=True)
    assert (
        "invalid recharge receipt or changed pass"
        in (root / "changed-pass.log").read_text()
    )
    # A valid topology with different catchments assigned to the tributaries.
    spec = (
        (runs / "fork.str")
        .read_text()
        .replace("2 1 2 3", "2 4 2 3")
        .replace("2 4 5 6", "2 1 5 6")
    )
    (runs / "reordered.str").write_text(spec)
    run(
        "changed-map",
        diag.replace("fork.str", "reordered.str"),
        restart=cp,
        reject=True,
    )
    assert (
        "restart key or channel digest mismatch"
        in (root / "changed-map.log").read_text()
    )


def main():
    diag = (
        fork
        + """\n[outputs.channel_sediment]
budget = "budget.csv"
storage = "storage.csv"
steps = "steps.csv"
"""
    )
    base = run("control", diag)
    assert hashes(run("parallel", diag, 4)) == hashes(base)
    run(
        "dilution",
        diag.replace("initial_storage_mm = 6.0", "initial_storage_mm = 0.0"),
        4,
    )
    # No precipitation, no initial mobile water. Also test a wet pulse at
    # year close with nearly full shallow storage and no base spring.
    for scenario in ("dry", "pulse"):
        lines = (runs / "p1.cli").read_text().splitlines()
        for j in range(15, len(lines)):
            fields = lines[j].split()
            assert len(fields) == 13
            rain = scenario == "pulse" and fields[1] == "12" and int(fields[0]) >= 24
            fields[3:9] = (
                ["25", "6", "0.5", "1.2", "15", "8"]
                if rain
                else ["0", "0", "0", "0", "15", "8"]
            )
            lines[j] = " ".join(fields)
        (runs / f"{scenario}.cli").write_text("\n".join(lines) + "\n")
        (runs / f"{scenario}.sol").write_text(
            (runs / "fork.sol").read_text().replace("0.75", "0.01")
        )
        soil = (runs / "p1.sol").read_text().replace("0.75\t 400000", "0.01\t 400000")
        rows = soil.splitlines()
        for j in range(-5, -1):
            rows[j] = " ".join([rows[j].split()[0], *rows[-5].split()[1:]])
        (runs / f"{scenario}-hill.sol").write_text("\n".join(rows) + "\n")
        files = []
        for i in range(1, 9):
            f = runs / f"{scenario}{i}.toml"
            deck = (
                (runs / f"hill{i}.toml")
                .read_text()
                .replace("p1.sol", f"{scenario}-hill.sol")
            )
            f.write_text(
                "\n".join(
                    f'climate = "{scenario}.cli"' if l.startswith("climate =") else l
                    for l in deck.splitlines()
                )
                + "\n"
            )
            files.append(f)
        folder = root / (scenario + "hills")
        subprocess.run(
            [writer, "hillslopes", folder, *files, "--threads", "4"],
            check=True,
            stderr=subprocess.PIPE,
        )
        bind(folder, 8, scenario)
        spec = (
            definition.replace("0.8333333333333334", "0.0")
            .replace("0.8", "0.0")
            .replace("0.6", "0.001")
        )
        (runs / f"{scenario}.channel.toml").write_text(spec)
        deck = (
            fork.replace("fork.channel", scenario + ".channel")
            .replace("forkhill", scenario + "hills")
            .replace("fork.sol", scenario + ".sol")
            .replace("p1.cli", scenario + ".cli")
            .replace("initial_storage_mm = 6.0", "initial_storage_mm = 0.0")
        )
        out = run(scenario, deck, 4)
        cp = out / "interchange/0002-01-01.groundwater.restart.json"
        assert hashes(run(scenario + "-resume", deck, 1, cp)) == hashes(out)
        if scenario == "pulse":
            pending = json.loads(cp.read_bytes())["restart"]["values"][4]
            assert any(int(v, 16) > 0 for v in pending), pending
    cp = base / "interchange/0002-01-01.groundwater.restart.json"
    assert hashes(run("resume", diag, 4, cp)) == hashes(base)
    changed_inputs(diag, cp)
    run("changed", diag.replace("6.0", "7.0"), restart=cp, reject=True)
    tmp = root / "bad"
    tmp.mkdir()
    for key in ("groundwater.restart", "channel.replay"):
        (tmp / f"{key}.json").write_bytes(
            (base / f"interchange/0002-01-01.{key}.json").read_bytes()
        )
    broken = tmp / "groundwater.restart.json"
    for field in [2, 4, 5]:
        doc = json.loads(cp.read_bytes())
        doc["restart"]["values"][field] = "0003-01-01" if field == 2 else []
        doc["restart"]["sha256"] = hashlib.sha256(
            json.dumps(doc["restart"]["values"], separators=(",", ":")).encode()
        ).hexdigest()
        broken.write_text(json.dumps(doc))
        run("bad-restart" + str(field), diag, restart=broken, reject=True)
    broken.write_bytes(cp.read_bytes())
    (tmp / "channel.replay.json").unlink()
    run("missing-state", diag, restart=broken, reject=True)
    failures = [
        fork.replace("runfile-v2", "runfile-v1"),
        fork.replace("[inputs.aquifer]", "[also_invalid]"),
        fork.replace("[inputs]", '[inputs]\ngwcoeff = "gwcoeff.txt"'),
        fork.replace("[inputs]", '[inputs]\npass_layout = "standard"'),
        fork + '\n[routing]\nsediment_mode = "auto"\n',
        fork.replace("H2.hbp", "H1.hbp"),
        fork.replace("forkhill/H3", "paired/H3"),
        fork.replace("hillslope_id = 3", "hillslope_id = 2"),
        fork.replace("0.16666666666666666", "0.0"),
        fork.replace("initial_storage_mm = 6.0", "initial_storage_mm = -1.0"),
        fork.replace(
            "initial_storage_mm = 6.0",
            "initial_storage_mm = 6.0\ninitial_storage_mm = 6.0",
        ),
        fork.replace("fork.channel.toml", "fork.chn"),
    ]
    for j, bad in enumerate(failures):
        run("invalid" + str(j), bad, reject=True)
    for j, bad in enumerate(
        [
            definition.replace("reach_id = 2", "reach_id = 1"),
            definition.rsplit("[[reaches]]", 1)[0],
            definition.replace("0.6", "0.0"),
            definition.replace("0.8\n", "1.1\n"),
            definition.replace("10.0", "nan"),
            definition.replace("groundwater-v1", "groundwater-v2"),
        ]
    ):
        (runs / "invalid.channel.toml").write_text(bad)
        run(
            "channel" + str(j),
            fork.replace("fork.channel", "invalid.channel"),
            reject=True,
        )
    for j, (ext, bad) in enumerate(
        [
            ("sol", (runs / "fork.sol").read_text().replace("0 0 0", "1 10000 0")),
            ("str", (runs / "fork.str").read_text().replace("2 4 5 6", "2 1 5 6")),
            (
                "slp",
                (runs / "fork.slp").read_text().replace("101.1998 1.2", "101.1998 0"),
            ),
        ]
    ):
        (runs / f"invalid.{ext}").write_text(bad)
        run(
            "geometry" + str(j),
            fork.replace("fork." + ext, "invalid." + ext),
            reject=True,
        )
    print("worker, restart and rejection controls passed")


if __name__ == "__main__":
    main()
