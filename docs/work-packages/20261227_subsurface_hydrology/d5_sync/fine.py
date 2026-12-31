"""One extra Blackwood refinement at a fixed quarter-metre surface spacing."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d5"))
from diagnosis import profile
from inspect_planes import digest, one
from planes_run import PLANES, expand
from sync_histories import ARCHIVE, home, launch
from sync_reduce import geometry, records


def jobs():
    return [("blackwood", 0.25, 8, "D", n, False) for n in [320, 160, 80]]


def history(pair):
    root, j = pair
    n = j[4]
    deck = root / "fine" / str(n)
    shares = expand(PLANES / "blackwood/D-room-1", deck, Fraction(80, n))
    assert shares.shape == (1, n) and (shares == 1).all()
    if n < 320:
        assert digest(deck) == digest(ARCHIVE / f"0.5-8/blackwood/D-room-{n}")
    dst = home(root / "integrated", j)
    dst.mkdir(parents=True)
    launch(root, dst, "0.25 8 integrated", deck)


def process(root, j):
    folder = root / "integrated"
    dst = home(folder, j)
    header = geometry(dst)
    n = j[4]
    assert len(header) == 5 * n
    template = geometry(ARCHIVE / "0.5-8/blackwood/D-room-40")[:5]
    for k, row in enumerate(header):
        _tag, i, tail = row.split(b",", 2)
        assert int(i) == k // 5 and tail == template[k % 5].split(b",", 2)[2]
    a, e, g = one((folder, j))
    assert a["strips"] == 320 and not g
    lines = records(dst)
    (sync,) = [r for r in lines if r.startswith(b"SYNC,true,8,")]
    import hashlib

    a.update(
        arm="integrated",
        max_kh_dt=float(sync.split(b",")[-1]),
        geometry=hashlib.sha256(b"".join(header)).hexdigest(),
        rss_kib=int(lines[-1].split()[-1]),
    )
    assert 0 < a["max_kh_dt"] <= 0.5
    p = profile((folder, j))
    for x in p:
        x["wet_hours_200"] *= n if x["band"] == "all" else n // 4
    (dst / "evidence.json").write_text(
        json.dumps([a, e, g, p, []], default=float, allow_nan=False)
    )


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    if len(sys.argv) > 2:
        for j in jobs():
            process(root, j)
    else:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(history, [(root, j) for j in jobs()]))
