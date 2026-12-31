"""Independent D6 layer and overlap reconstruction on the live contact runs."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from prepare import path

# isort: split
from interface import verify


def run(job):
    root, clock, tag = job
    work = root / "layers" / clock
    dest = path(work, tag, "blackwood", 101, "D")
    src = path(root / clock, "local" + tag, "blackwood", 101, "D")
    assert (src / "exit").read_text().strip() == "0"
    dest.mkdir(parents=True, exist_ok=True)
    for name in ["err", "hills"]:
        if not (dest / name).exists():
            (dest / name).symlink_to(src / name)
    record = verify(work, tag, "D")
    layers = pd.read_parquet(dest / "layers.parquet")
    areas = layers.groupby("cell").area.first()
    assert (areas[13] == areas[14]) == (tag in ("shallow", "deepen"))
    return dict(record, clock=clock, donor_area=areas[13], receiver_area=areas[14])


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    with ProcessPoolExecutor(4) as pool:
        cases = [
            (root, clock, tag)
            for clock in ["original", "fixed"]
            for tag in ["shallow", "deepen", "short", "long"]
        ]
        pd.DataFrame(pool.map(run, cases)).to_csv(
            root / "contacts.csv", index=False, float_format="%.12g"
        )
