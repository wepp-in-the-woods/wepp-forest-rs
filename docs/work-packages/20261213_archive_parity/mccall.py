"""Compare single-precision McCall winter and drainage traces from mccall.sh."""
from pathlib import Path
from struct import Struct
import sys

REAL = Struct("f")
ROOT = Path(sys.argv[1])


def single(x):
    return REAL.unpack(REAL.pack(float(x)))[0]


def trace(path):
    """Key W by winter hour and P/L by the preceding hourly inlet I."""
    with path.open() as stream:
        for line in stream:
            fields = line.split()
            if not fields or fields[0] not in {"W", "I", "P", "L", "K"}:
                continue
            tag = fields[0]
            if tag in ("W", "I"):
                hour = tuple(map(int, fields[1:4]))
                fields = fields[4:]
            else:
                fields = fields[1:]
            yield (tag, *hour), fields


def check(mode, deck):
    folder = ROOT / mode / str(deck)
    forest = trace(folder / "forest/log")
    rust = trace(folder / "rust/log")
    winter = 0
    inlets = 0
    first_density = None
    unequal_release = []
    unequal_support = []
    events = {87: (7, 122, 20), 53: (8, 161, 5), 71: (2, 144, 1)}
    for key, x in forest:
        tag, year, day, hour = key
        if tag == "K":
            if deck == 53 and mode == "parent":
                print("P27 bottom donor", x)
            continue
        other, y = next(rust)
        assert key == other, (deck, mode, key, other)
        when = year, day, hour
        if tag == "I":
            inlets += 1
        if tag == "W":
            winter += 1
            a, b = tuple(map(single, x)), tuple(map(single, y))
            assert a[:3] == b[:3], (key, a, b)
            if a[3] != b[3]:
                unequal_release.append(when)
            if a[5] != b[5] and first_density is None:
                first_density = when
                print(mode, deck, "first density", key, a, b)
            if mode != "parent":
                assert a == b, (deck, mode, key, a, b)
        if tag == "P" and single(x[0]) != single(y[0]):
            unequal_support.append(when)
        if (when == events[deck] or (deck == 71 and when == (2, 144, 23))
                or (deck == 87 and when == (7, 122, 16))
                or (deck == 53 and when == (1, 1, 1) and tag == "L")):
            print(mode, deck, key, x, y)
        if deck == 53 and when == (1, 1, 1) and tag == "L":
            assert (single(x[0]) == single(y[0])) == (mode == "revised")
    assert next(rust, None) is None
    assert inlets == 3652 * 24 and winter > 0
    print(mode, deck, winter, "winter hours", len(unequal_release),
          "unequal releases", len(unequal_support), "unequal wet depths")
    if mode == "parent":
        assert unequal_release
        if deck == 87:
            assert first_density == (1, 1, 3)
        if deck in (53, 87):
            assert unequal_support[0] == events[deck]
    else:
        assert not unequal_support


for revision in ("parent", "snow", "revised"):
    for number in (87, 53, 71):
        check(revision, number)
