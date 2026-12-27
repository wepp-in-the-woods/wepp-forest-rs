"""Change only management segmentation and test the actual field mapper."""

import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "d6"))
from geometry import expand
from make import ARCH, HERE, digest
from panel import ARCHIVE
from run import FIELDS, launch


def physical(file):
    s = file.read_text().splitlines()
    return [
        (
            np.float32(line.split()[1]),
            tuple(np.array(v.replace(",", " ").split(), dtype="f")),
        )
        for line, v in zip(s[3::2], s[4::2], strict=True)
    ]


def variants(w, b, h):
    plain = ARCH / "decks" / b / str(h) / "D"
    src = ARCHIVE / b / "D-room/runs"
    slp = f"p{h}.slp"
    length = F((src / slp).read_text().splitlines()[3].split()[1])
    ref = physical(plain / slp)
    for n in [2, 4, 5, 10]:
        if n > len(ref):
            continue
        path = w / "terrain" / b / str(h) / str(n)
        group = path / "group"
        deck = path / "mapped"
        group.mkdir(parents=True)
        deck.mkdir()
        assert len(expand(src, group, h, length / n)) == n
        expand(group, deck, h)
        test = physical(deck / slp)
        same = all(
            digest(plain / f"p{h}.{ext}") == digest(deck / f"p{h}.{ext}")
            for ext in ["man", "sol"]
        )
        if len(test) == len(ref):
            assert same
        yield {
            "basin": b,
            "hill": h,
            "groups": n,
            "cells": len(ref),
            "mapped": len(test),
            "identical_controls": same,
            "same_profile": test == ref,
            "slope_bytes": digest(deck / slp) == digest(plain / slp),
            "slope_sha": digest(deck / slp),
        }
        if (b, h, n) in [
            ("blackwood", 101, 2),
            ("blackwood", 101, 4),
            ("cedar", 681, 2),
            ("cedar", 681, 4),
        ]:
            for mode in "DS":
                dest = path / mode
                dest.mkdir()
                for f in (plain.parent / mode).iterdir():
                    (dest / f.name).symlink_to(
                        (deck / f.name) if f.suffix in [".slp", ".sol", ".man"] else f
                    )


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    records = pd.DataFrame(row for b, h in FIELDS for row in variants(w, b, h))
    records.to_csv(HERE / "terrain.csv", index=False)
    print(records.iloc[:, :8].to_string(), flush=True)
    jobs = [
        (w, f"localgroup{n}", b, h, mode, w / "terrain" / b / str(h) / str(n) / mode)
        for b, h in [FIELDS[1], FIELDS[2]]
        for n in (2, 4)
        for mode in "DS"
    ]
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda t: launch(*t), jobs))
        if any(codes):
            raise RuntimeError(codes)
