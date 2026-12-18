"""Build a connected synthetic MC4 load test using a real year of P1 forcing."""
from convert_run import stage_control
import argparse
from pathlib import Path
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def passes(runs, count):
    # HBP 2.0 puts the little-endian hill ID just after the header. Only
    # this word and the footer file CRC change. CRC differences are linear
    # over XOR, so compute one correction per ID bit for this file length.
    data = bytearray(subprocess.check_output([
        ROOT / "target/release/wepp-forest-rs", "write-pass", runs / "p1.run.toml"
    ]))
    assert data[:12] == b"WFPHBP01\x02\0\0\0" and data[-8:] == b"ENDHBP01"
    offset, = struct.unpack_from("<I", data, 13)
    original, = struct.unpack_from("<I", data, len(data) - 20)
    table = []
    for value in range(256):
        for _ in range(8):
            value = (value >> 1) ^ (0x82F63B78 if value & 1 else 0)
        table.append(value)
    changes = []
    for bit in range(count.bit_length()):
        diff = 1 << bit
        for _ in range(len(data) - offset):
            diff = (diff >> 8) ^ table[diff & 255]
        changes.append(diff)
    output = runs.parent / "output"
    output.mkdir()
    for hill in range(1, count + 1):
        crc = original
        for bit, diff in enumerate(changes):
            if (hill ^ 1) & (1 << bit):
                crc ^= diff
        struct.pack_into("<I", data, offset, hill)
        struct.pack_into("<I", data, len(data) - 20, crc)
        (output / f"H{hill}.hbp").write_bytes(data)


def stage(project, count):
    project.mkdir()
    runs = project / "runs"
    shutil.copytree(ROOT / "examples/delicate-game", runs)
    control = runs / "p1.run.toml"
    control.write_text(control.read_text().replace("years = 3", "years = 1")
                       .replace('water_balance = "hourly"', 'water_balance = "daily"'))
    passes(runs, count)
    n = count // 2
    fixture = ROOT / "tests/fixtures/channel-runon"
    man = (fixture / "channel.man").read_text().splitlines()
    man[1] = str(n)
    (runs / "pw0.man").write_text("\n".join(
        man[:-6] + [str(n)] + ["1"] * n + ["1", "1"] + ["1", "1"] * n
    ) + "\n")
    soil = (fixture / "channel.sol").read_text().splitlines()
    (runs / "pw0.sol").write_text("\n".join(soil[:2] + [f"{n} 1"] + soil[3:] * n) + "\n")
    (runs / "pw0.slp").write_text(
        f"99.1\n{n}\n" + "101.1998 1.2\n2 30.0\n0.0, 0.1 1.0, 0.1\n" * n
    )
    (runs / "pw0.chn").write_text(
        f"99.1\n{n}\n4\n1.5\n" + (
            "Waterway channel\nScale test\nParabolic\n2\n1\n1\n0\n19.99 0.03\n"
            "0.04 1e-06 19.0 900.0 0.0001\n0.02 4.0 0.04\n"
        ) * n
    )
    # Reverse heap order puts both children before their downstream receiver.
    with (runs / "pw0.str").open("w") as stream:
        print("99.1", file=stream)
        for i in range(n, 0, -1):
            left, right = (count + n + 1 - k if k <= n else 0 for k in (2 * i, 2 * i + 1))
            print(2, 2 * i - 1, 2 * i, 0, left, right, 0, 0, 0, 0, file=stream)
    (runs / "chan.inp").write_text(f"1 600\n0\n1\n{count + n}\n")
    (runs / "gwcoeff.txt").write_text("0.0\n0.04\n0.0\n1.0\n")
    (runs / "tc.txt").touch()
    with (runs / "pw0.run").open("w") as stream:
        print(f"M\nYes\n1\n2\n{count}", file=stream)
        for hill in range(1, count + 1):
            print(f"M\nY\n../output/H{hill}.hbp", file=stream)
        print("pw0.str\npw0.chn\npw0.imp\npw0.man\npw0.slp\np1.cli\npw0.sol\n0\n1", file=stream)

    print(stage_control(runs / "pw0.run", text_output=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--hills", type=int, default=50000)
    args = parser.parse_args()
    if args.hills < 2 or args.hills % 2:
        parser.error("provide a positive even number of hillslopes")
    stage(args.project, args.hills)
