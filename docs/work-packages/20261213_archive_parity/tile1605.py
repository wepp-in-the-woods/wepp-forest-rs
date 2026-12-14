"""Check each matched DRAIN call and the P28 dry-canopy decision."""
from pathlib import Path
from struct import pack, unpack
import subprocess


def floats(row):
    return [unpack("f", pack("f", float(x)))[0] for x in row.split()]


def read(model, tag, deck=1605, mode="trace"):
    path = Path(mode, str(deck), model, "log")
    with path.open() as log:
        return [line.strip()[2:] for line in log if line.strip().startswith(tag + " ")]


for model in ("forest", "rust"):
    before = floats(read(model, "P", 419)[45])
    after = floats(read(model, "A", 419)[45])
    assert before[:5] == floats("1986 46 -8.47193733e-5 0 0")
    assert after[2:6] == [0, 0, 0, 1] and after[6:] == before[6:]
    print(model, "1986/046 before and after", before, after)

    inputs = read(model, "I")
    data = "\n".join(inputs) + "\n"
    results = []
    for exe in ("drain_native", "drain_rs"):
        rows = subprocess.check_output(["./" + exe], input=data, text=True)
        results.append([floats(line) for line in rows.splitlines()])
    native, rust = results
    daily = read(model, "D")
    assert len(native) == len(rust) == len(inputs) == len(daily) == 1826
    for n, (x, y, actual) in enumerate(zip(native, rust, daily), 1):
        assert len(x) == 10 and x == y, (model, n, x, y)
        assert x[:2] == floats(actual)[-2:], (model, n, x, actual)
    print(model, "matched steps", len(inputs), "2016/134", native[863])

a, b = [floats(read(m, "I")[863]) for m in ("forest", "rust")]
assert [i for i in range(61) if a[i] != b[i]] == [21]
assert floats(read("rust", "I", mode="stock")[863]) == a
assert floats(read("rust", "D", mode="stock")[863]) == floats(read("forest", "D")[863])[-2:]

events = [list(map(floats, read(m, "E"))) for m in ("forest", "rust")]
assert all(len(rows) == 1826 for rows in events)
for x, y in zip(*events, strict=True):
    assert (x[5], x[13]) == (y[5], y[13])
for n in (32, 774):
    a, b = (rows[n - 1] for rows in events)
    assert a[:14] == b[:14]
    print("Penman step", n, "RADPOT, EO", a[5], a[13])
