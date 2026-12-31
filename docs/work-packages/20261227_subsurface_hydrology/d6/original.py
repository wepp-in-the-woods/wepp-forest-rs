"""Read the unchanged-geometry experiment without writing to its archive."""

import sys
from pathlib import Path

import evidence
import layers
import pandas as pd
import results
from histories import start


def collect(src, out):
    out.mkdir()
    for name in ["grid.csv", "screen"]:
        (out / name).symlink_to(src / name)
    for g in ["source", "retry"]:
        for flag in (src / g).glob("*/*/*/*/exit"):
            base = flag.parent
            dest = out / base.relative_to(src)
            dest.mkdir(parents=True)
            for name in ("exit", "hills", "err", "layers"):
                if (base / name).exists():
                    (dest / name).symlink_to(base / name)
    results.main(out)
    inventory = pd.read_csv(out / "records.csv")
    assert len(inventory) == 300 and not inventory.duplicated(results.META).any()
    assert len(pd.read_csv(out / "years.csv")) == 260
    layers.main(out)
    evidence.selected(out)
    assert len(pd.read_csv(out / "closure.csv")) == 12


if __name__ == "__main__":
    src = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 2:
        assert (src / "source/blackwood/21/S/candidate/exit").read_text().strip() == "1"
        start(src, "retry", "blackwood", 21, "S", "candidate", 8, "standard")
    else:
        collect(src, Path(sys.argv[2]).resolve())
