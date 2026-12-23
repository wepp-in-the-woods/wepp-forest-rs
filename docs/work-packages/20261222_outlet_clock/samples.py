"""Request every endpoint to check the timing of peaks independently."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from network import BINARY, products


def sample(site):
    (site / "all.inp").write_text(
        (site / "chan.inp").read_text().replace("1 600", "3 600", 1)
    )
    ws = site / "all.toml"
    ws.write_text((site / "ws.toml").read_text().replace('"chan.inp"', '"all.inp"'))
    with (site / "samples.log").open("wb") as log:
        subprocess.run(
            [BINARY, "watershed", ws, site / "samples", "--threads", "8"],
            check=True,
            stderr=log,
        )
    a, b = products(site / "1"), products(site / "samples")
    assert a.pop("interchange/chan.out.parquet") != b.pop(
        "interchange/chan.out.parquet"
    )
    assert a == b


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                sample,
                [
                    Path(sys.argv[1]) / "net" / d / "1143"
                    for d in (sys.argv[2:] or ["1", "2", "4"])
                ],
            )
        )
