"""Check pinned Palouse histories and same-input partial thaw probes."""
from pathlib import Path
import struct
import subprocess
import sys

root = Path(sys.argv[1])


def real(value):
    return struct.unpack('f', struct.pack('f', float(value)))[0]


def probes():
    # Layer thickness and water depths in m, theta in m³/m³, flux in W/m².
    cases = [
        (10, .00898085069, .000593872741, .0661265701, 6.150877),
        (10, .008977921, .0005919766, .06593697, 6.150717),
        *((cell, .01, .0025, .25, flux) for cell in (1, 10) for flux in (20, 30)),
        *((10, .01, .001009, .25, energy / 3600) for energy in (33800.5, 33801.5, 33802.5)),
    ]
    with (root / 'probes').open('w') as rows:
        for cell, depth, ice, theta, flux in cases:
            line = f'{cell} {depth} {ice} {theta} {flux}\n'
            output = subprocess.check_output([root / 'probe'], input=line, text=True)
            print(cell, depth, ice, theta, output.strip(), file=rows)
            energy, frozen, remaining, liquid, held = map(real, output.split())
            # Uniform ice per frozen thickness, no other sources or sinks.
            melt = energy / 335e6
            expected = depth * (1 - melt / ice)
            retreat = real(real(energy / real(335e6 * real(ice))) * real(depth))
            print(cell, energy, 'J/m², retreat, expected and actual frozen mm',
                  1000 * retreat, 1000 * expected, 1000 * frozen)
            # Absolute roundoff bounds from the 10 mm and 2.5 mm scales.
            assert abs(ice - melt - remaining) < 1e-9
            before = ice + theta * (.01 - depth)
            after = remaining + liquid * (.01 - frozen) + held
            assert abs(before - after) < 1e-9
            if retreat <= real(.001):
                assert frozen == real(depth) and frozen > expected
            else:
                assert abs(frozen - expected) < 5e-9


def replay():
    def read(path):
        entries = {}
        for line in path.read_text().splitlines():
            parts = line.split()
            if parts and parts[0] in ('HOUR', 'CELL'):
                key = parts[0], int(parts[1]), int(parts[2])
                assert key not in entries
                entries[key] = list(map(real, parts[3:]))
            elif parts and parts[0] in ('RETREAT', 'INFP', 'EXCESS', 'RECESS'):
                print(path.relative_to(root), *parts)
        return entries

    forest = read(root / 'observe/1596/forest/log')
    control = read(root / 'control/1596/forest/log')
    rust = read(root / 'trace')
    assert forest.keys() == rust.keys()
    hours = sorted(k for k in forest if k[0] == 'HOUR')
    assert len(hours) == 629 and all(forest[k][0] == rust[k][0] for k in hours)
    assert all(forest[k] == control[k] for k in forest if k[1:] <= (7, 23))
    # Bind the first two single-cell probes to the entering and leaving states.
    rows = (root / 'probes').read_text().splitlines()
    for model, row in zip((forest, rust), rows):
        values = list(map(real, row.split()))
        before = model['CELL', 7, 23]
        after = model['CELL', 7, 24]
        hour = model['HOUR', 7, 23]
        assert hour[0] == 4 and hour[2] == 0
        assert before[1:] == values[1:4] and real(hour[3] * 3600) == values[4]
        assert after[1:] == values[5:8]
        print('Day 7, hour 23, cell 17 before and after', before, after)
    assert control['CELL', 7, 24][2] == forest['CELL', 7, 24][2]
    assert control['CELL', 7, 24][1] < forest['CELL', 7, 24][1]
    print('One-call control', control['CELL', 7, 24])


if sys.argv[2] == 'probes':
    probes()
else:
    replay()
