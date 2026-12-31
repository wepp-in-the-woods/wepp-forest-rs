"""Matched shadow exchanges and origin pulses on preselected diagnostic hills."""

import concurrent.futures
import sys
from pathlib import Path

from run import job, read

TARGETS = (149, 793, 790, 396)


def launch(work):
    src = work.parent / "experiment"
    for name in ("mixed", "spatial"):
        (work / name).symlink_to(src / name, target_is_directory=True)
    contacts = read("contacts")
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool:
        tasks = []
        for i in TARGETS:
            for a in ["D0", "D1", "C"]:
                if a == "C" and i == 396:
                    continue
                path = work / a / str(i)
                path.mkdir(parents=True)
                vals = (src / a / str(i) / "fractions").read_text().splitlines()
                if a == "D0":
                    for j in contacts[contacts.hill.eq(i)].ofe:
                        assert vals[j - 1].endswith(" 0")
                        vals[j - 1] = vals[j - 1][:-1] + "2"
                (path / "fractions").write_text("\n".join(vals) + "\n")
                tasks.append(pool.submit(job, work, a, i))
        assert not sum(f.result() for f in tasks)


if __name__ == "__main__":
    launch(Path(sys.argv[1]).resolve())
