"""Stage the private watershed v3 candidate and reuse verified HBP 3.0 files."""

import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = ("L50T30", "spring50", "spring100")


def migrate(source):
    assert source.count("[inputs.aquifer]") == 1
    return re.sub(r"\[inputs\.aquifer\][^\[]+", "", source).replace(
        "wepp-forest-watershed-runfile-v2", "wepp-forest-watershed-runfile-v3"
    )


def main(z, r, w):
    exe = w / "code/target/release/wepp-forest-rs"
    ids = json.loads((HERE / "ids.json").read_text())
    cap = json.loads(subprocess.check_output([exe, "capabilities", "--json"]))[
        "recharge_schemas"
    ]
    assert cap == {k: v for k, v in ids.items() if k not in ("cache", "receipt")}
    (w / "output").symlink_to(z / "output", target_is_directory=True)

    def run(case):
        folder = w / case
        shutil.copytree(r / case / "runs", folder / "runs")
        deck = folder / "runs/width.toml"
        deck.write_text(migrate(deck.read_text()))
        channel = folder / "runs/gw.channel.toml"
        channel.write_text(
            channel.read_text().replace(
                "wepp-forest-channel-groundwater-v1", ids["channel"]
            )
        )
        with (folder / "route.log").open("w") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost %e %U %S %M",
                    exe,
                    "watershed",
                    "runs/width.toml",
                    "out",
                    "--threads",
                    "7",
                    "--pass-memory-mib",
                    "4096",
                ],
                cwd=folder,
                stdout=log,
                stderr=log,
                check=True,
            )

    with ThreadPoolExecutor(max_workers=len(CASES)) as pool:
        list(pool.map(run, CASES))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
