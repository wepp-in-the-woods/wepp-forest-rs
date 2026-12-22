"""Manual comparison against the eight saved Stage 2A.3 histories."""
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "20261221_hydrology_architecture"))
from bench import CASES, prepare
from work import compare


def check(binary, reference, scratch):
    for idx in CASES:
        for mode in ("plain", "mesh-2"):
            dest = scratch / str(idx) / mode
            cmd, path, env = prepare(binary.parent, dest, idx, "plain")
            cmd[0] = binary
            selected = mode == "mesh-2"
            if selected:
                deck = path.parent / "distributed.run.toml"
                deck.write_text("distributed_hydrology = true\n" + cmd[3].read_text())
                cmd[3] = deck
            # An old launcher must neither enable nor disable routing.
            env["WEPP_DISTRIBUTED"] = "0" if selected else "1"
            with (dest / "log").open("wb") as log:
                subprocess.run(cmd, cwd=path.parent, stderr=log, env=env, check=True)
            log = (dest / "log").read_text()
            assert ("distributed=upwind target_m=2 " in log) == selected
            assert ("balance=hill " in log) == selected
            compare(reference / "hist" / str(idx) / mode, dest)
            print(idx, mode, "matched", flush=True)


if __name__ == "__main__":
    check(*(Path(x).resolve() for x in sys.argv[1:]))
