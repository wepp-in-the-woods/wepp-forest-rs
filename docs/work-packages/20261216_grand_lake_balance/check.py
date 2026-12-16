"""Compare the one-reach annual record and the actual MC4 source integral."""
import csv
import json
import math
from pathlib import Path
import struct
import subprocess


def real(x):
    return struct.unpack("f", struct.pack("f", float(x)))[0]


def rows(name):
    with open(name) as source:
        return list(csv.DictReader(source))


dt = 600
trace = [list(map(real, line.split()[1:]))
         for line in Path("trace").read_text().splitlines() if line.startswith("GL ")]
assert len(trace) == 365
corrected = Path("read_hourly").exists()
if corrected:
    readback = subprocess.check_output(["./read_hourly"], text=True)
    hills = [line.split()[1:] for line in readback.splitlines() if line.split()[:1] == ["HILL"]]
    assert len(hills) == 365
series = []
inputs = []
for day, (v, p, b) in enumerate(zip(trace, rows("pass.csv"), rows("budget.csv"), strict=True), 1):
    assert (int(p["year"]), int(p["day"]), int(p["element"]), int(p["hill"])) == (1, day, 2, 1)
    assert (int(b["year"]), int(b["day"])) == (1, day)
    assert v[:2] == [real(p["surface_m3"]), real(p["lateral_m3"])]
    assert not float(p["baseflow_m3"]) and v[6] == 0
    if corrected:
        j, surface, slow, first, second = hills[day - 1]
        assert int(j) == day
        assert list(map(real, [surface, slow, first, second])) == [v[0], v[1], v[4], v[5]]
        inputs.append(f"{surface} {slow} {v[2]} {v[3]} {first} {second}")
    else:
        inputs.append(" ".join(map(str, v[:6])))
    opening, closing, outlet = v[-3:]
    balance = float(b["water_residual_m3"])
    predicted = 0. if corrected else dt/2 * ((v[11] - v[7]) + (v[13] - v[12]))
    if corrected:
        scale = opening + closing + outlet + sum(map(abs, v[:4]))
        assert abs(balance) <= 144 * 2**-23 * scale, (day, balance, scale)
    series.append((balance, predicted, balance - predicted, outlet))
    if day == 1:
        print("Day 1 operands", v)
        # Before MC4OUT, solve continuity for the volume that actually
        # entered the single routing cell. Day 1 side forcing is constant.
        raw, = (line for line in Path("trace").read_text().splitlines() if line.startswith("RAW "))
        k, x, o6, o7, o12, o13 = map(real, raw.split()[1:])
        assert v[12] == v[13]
        for i0, i1, o0, o1 in [(v[8], v[9], o6, o7), (v[9], v[10], o12, o13)]:
            change = k * (x * (i1 - i0) + (1 - x) * (o1 - o0))
            routed = change + dt/2 * (o0 + o1) - dt * v[13]
            expected = dt * i1 if corrected else dt/2 * (i0 + i1)
            # Four products and three sums in the recurrence, plus the
            # source correction. Use both endpoints for cancellation.
            scale = (dt + k) * (abs(o0) + abs(o1) + i0 + i1 + abs(v[13]))
            assert abs(routed - expected) <= 10 * 2**-23 * scale
            print("Head interval m3, supplied / recovered from raw routing", dt * i1, routed)

native = subprocess.run(["./route"], input="\n".join(inputs) + "\n", text=True,
                        stdout=subprocess.PIPE, check=True)
rust = [json.loads(line[4:]) for line in Path("trace").read_text().splitlines()
        if line.startswith("OUT ")]
assert len(rust) == 365
samples = struct.iter_unpack("=145f", Path("samples").read_bytes())
for day, (rs, fs) in enumerate(zip(rust, samples, strict=True), 1):
    for step, (a, b) in enumerate(zip(rs, fs, strict=True)):
        assert real(a) == b, (day, step, real(a), b)
print("All 365 opening samples and 52560 outlet endpoints match")
diff = []
for day, (line, v, s) in enumerate(zip(native.stdout.splitlines(), trace, series, strict=True), 1):
    year, j, reach, *values = line.split()
    assert (int(year), int(j), int(reach)) == (1, day, 2)
    result = list(map(real, values))
    if day == 1:
        print("Forest day 1 opening, closing, outlet, balance (m3)", result)
    diff.append([x-y for x, y in zip(result, [*v[-3:], s[0]], strict=True)])

for label, data in [("Rust balance, predicted, remainder, outlet", series),
                    ("Forest minus Rust opening, closing, outlet, balance", diff)]:
    print(label, "(m3)")
    for column in zip(*data):
        print("largest magnitude (day, value)", max(enumerate(column, 1), key=lambda pair: abs(pair[1])),
              "sum", math.fsum(column))

assert not any(map(any, diff)), "daily routing mismatch"
