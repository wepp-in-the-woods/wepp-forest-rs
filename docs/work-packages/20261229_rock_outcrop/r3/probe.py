"""Count local rain, excess and Wave-1 activation in three short D0 replays."""

import concurrent.futures
import shutil
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from study import job, sha

HILLS = (175, 190, 862)


def run(main, root, dest):
    if not (root / "mixed").exists():
        (root / "mixed").symlink_to(main / "mixed", target_is_directory=True)

    def trial(hill):
        src = main / "D0" / str(hill)
        dst = root / "D0" / str(hill)
        if not (dst / "ok").exists():
            dst.mkdir(parents=True)
            shutil.copy(src / "fractions", dst)
            assert job(root, "D0", hill) == 0
        assert (dst / "ok").read_text() == sha(root / "solver")
        for name in ["pass.hbp", "armor", "water", "terminal"]:
            assert sha(src / name) == sha(dst / name)
        result = Counter()
        with (dst / "log").open() as handle:
            for line in handle:
                if line.startswith("probe,"):
                    ofe, _day, *flags = map(int, line.strip().split(",")[1:])
                    result[hill, ofe, *flags] += 1
        return result

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        data = [
            [*key, n]
            for counts in pool.map(trial, HILLS)
            for key, n in sorted(counts.items())
        ]
    cols = [
        "hill",
        "ofe",
        "melt",
        "direct",
        "gain_proxy",
        "effective_rain",
        "splash",
        "frozen",
        "delivery_positive",
        "roughness_um",
        "intervals",
    ]
    pd.DataFrame(data, columns=cols).to_csv(dest, index=False)


if __name__ == "__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:]))
