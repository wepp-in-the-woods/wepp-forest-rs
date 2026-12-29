"""Exercise old input rejection, one-way seepage, spill and checkpoint replay."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from replay import migrate


def digests(folder):
    return {
        p.relative_to(folder): hashlib.sha256(p.read_bytes()).digest()
        for p in folder.rglob("*")
        if p.is_file()
    }


def main(f, w):
    root = w / "checks"
    runs = root / "runs"
    shutil.copytree(f / "runs", runs)
    for k in ("forkhill", "pulsehills"):
        (root / k).symlink_to(f / k, target_is_directory=True)
    exe = w / "code/target/release/wepp-forest-rs"

    def run(name, deck, restart=None, fail=False, workers=4):
        dest = root / name
        command = (
            [exe, "watershed", deck]
            if restart is None
            else [exe, "watershed-resume", deck, restart]
        )
        result = subprocess.run(
            [*command, dest, "--threads", str(workers)],
            capture_output=True,
            check=False,
        )
        if fail:
            assert (
                result.returncode > 0
                and b"panicked" not in result.stderr
                and not any(dest.rglob("*"))
            ), name
            print(name, result.stderr[:160])
        else:
            assert result.returncode == 0, (name, result.stderr[-400:])
        return dest

    old = (runs / "fork.toml").read_text()
    run("old", runs / "fork.toml", fail=True)
    deck = runs / "check.toml"
    deck.write_text(migrate(old))
    run("old-channel", deck, fail=True)
    deck.write_text(old.replace("watershed-runfile-v2", "watershed-runfile-v3"))
    run("retired-aquifer", deck, fail=True)
    deck.write_text(
        migrate(old).replace("watershed-runfile-v3", "watershed-runfile-v2")
    )
    run("retired-schema", deck, fail=True)
    boundary = "interchange/0002-01-01.groundwater.restart.json"
    for key in ("fork", "pulse"):
        spec = runs / (key + ".channel.toml")
        spec.write_text(
            spec.read_text().replace("channel-groundwater-v1", "channel-groundwater-v2")
        )
        source = runs / ("fork.toml" if key == "fork" else "pulse.run.toml")
        deck = runs / (key + ".v3.toml")
        deck.write_text(migrate(source.read_text()))
        base = run(key, deck)
        cp = base / boundary
        values = json.loads(cp.read_bytes())["restart"]["values"]
        if key == "fork":
            assert int(values[5], 16) > 0
            run("old-checkpoint", deck, f / key / boundary, fail=True)
        else:
            assert any(int(s, 16) for s in values[4])
        resume = run(key + "-resume", deck, cp, workers=1)
        assert digests(resume) == digests(base)
        print(key, "resume matched")


if __name__ == "__main__":
    main(*(Path(v).resolve() for v in sys.argv[1:]))
