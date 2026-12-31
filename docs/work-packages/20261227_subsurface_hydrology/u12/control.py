"""Recover the two D6 return histories from 1980 and compare every output file."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pin import GROUP, path
from reduce import checksame
from run import launch


def main(out):
    w = out / "control"
    w.mkdir()
    (w / "model").symlink_to(GROUP / "trace/model")

    def replay(g):
        code = launch(w, g, "blackwood", 101, "S")
        assert not code
        p = path(w, g, "blackwood", 101, "S")
        q = path(GROUP / "trace", g, "blackwood", 101, "S")
        assert checksame(p, q) == 11

        def rows(home):
            with (home / "err").open() as f:
                return [
                    line
                    for line in f
                    if line.startswith(("ITER,", "TRACE,", "CYCLE,", "PAIR,", "WHOLE,"))
                ]

        assert rows(p) == rows(q)
        print(g, "full replay matched")

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(replay, ["local", "localwide"]))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
