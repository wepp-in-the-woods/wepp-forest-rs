"""Compare GW1 reach exchanges with local opening stocks and upstream loads."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from prepare import SED, passes, roots, sha
from run import run


def trace(a, b, x, w, threads):
    sys.path.insert(0, str(SED / "calibration"))
    import prefix

    prefix.YEARS = 7
    cases = roots(a, b)
    cases["K2"] = w / "K2power4"
    for key in ("D10", "Rule"):
        dest = x / (key + "-7")
        dest.mkdir()
        for hill, digest in passes(key).items():
            src = cases[key] / "output" / f"H{hill}.hbp"
            assert sha(src) == digest
            (dest / src.name).write_bytes(prefix.prefix(src.read_bytes(), hill))

    def route(tag):
        assert not run(cases, x, threads, "trace-" + tag)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(route, ["D10-local", "Rule-local"]))
        list(pool.map(route, ["D10-zero", "Rule-zero", "K2-local"]))


if __name__ == "__main__":
    trace(*map(Path, sys.argv[1:5]), int(sys.argv[5]))
