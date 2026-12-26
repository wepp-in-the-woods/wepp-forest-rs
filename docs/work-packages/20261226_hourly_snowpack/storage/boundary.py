"""Exercise the pinned WEPPpy horizon split in memory on the archived source files."""

import hashlib
import runpy
import subprocess
import sys
from pathlib import Path

import pandas as pd
from producer import inputs


def rows(text):
    body = text.split("Any comments:")[1].strip().splitlines()
    n = int(body[1].split("'")[4].split()[0])
    return [tuple(map(float, x.split())) for x in body[2 : 2 + n]]


def audit(directory, basin, split):
    sub = inputs[inputs.basin == basin]
    for key, group in sub.groupby(sub.mapping.str.split("-").str[0]):
        src = directory / (key + ".sol")
        assert set(group.sha256) == {hashlib.sha256(src.read_bytes()).hexdigest()}
        text = src.read_text()
        original = rows(text)
        normalized = split(text)
        result = rows(normalized)
        assert split(normalized) == normalized
        assert original[-1][0] == result[-1][0]
        assert sum(h[0] == 200 for h in result) == 1
        if len(original) != len(result):
            ix = next(i for i, h in enumerate(result) if h[0] == 200)
            assert result[ix][1:] == result[ix + 1][1:]
            assert result[:ix] + result[ix + 1 :] == original
        else:
            assert original == result
        yield {
            "basin": basin,
            "mukey": key,
            "before": len(original),
            "after": len(result),
            "bottom_before_mm": original[-1][0],
            "bottom_after_mm": result[-1][0],
        }


if __name__ == "__main__":
    repo, cedar, black, out = map(Path, sys.argv[1:])
    file = "wepppy/wepp/soils/horizon_boundary.py"
    code = subprocess.check_output(["git", "-C", repo, "show", "ef5fa09bc:" + file])
    assert code == (repo / file).read_bytes()
    split = runpy.run_path(str(repo / file))["ensure_200mm_boundary"]
    pd.DataFrame(
        [
            r
            for b, d in [("cedar", cedar), ("blackwood", black)]
            for r in audit(d, b, split)
        ]
    ).to_csv(out / "boundary.csv", index=False)
