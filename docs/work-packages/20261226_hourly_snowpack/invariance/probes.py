"""Exercise the mapping on unequal parents, a misaligned face and altered inputs."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from check import LIMIT_PCT, pct, regroup
from expand import SIDECARS, digest, expand


def probe(archive, work):
    original = archive / "blackwood/D-room-4"
    with TemporaryDirectory(dir=work) as tmp:
        base = Path(tmp)
        src = base / "input"
        runs = src / "runs"
        runs.mkdir(parents=True)
        for name in SIDECARS:
            (src / name).symlink_to(original / name)
        for path in (original / "runs").iterdir():
            (runs / path.name).write_bytes(path.read_bytes())
        slope = runs / "p1.slp"
        lines = slope.read_text().splitlines()
        lines[3::2] = ["2 2.0", "2 18.0", "2 6.0", "2 54.0"]
        slope.write_text("\n".join(lines) + "\n")
        shares = expand(src, base / "unequal", 2)
        np.testing.assert_array_equal(shares.sum(axis=1), [1, 9, 3, 27])
        assert digest(base / "unequal") == digest(archive / "blackwood/D-room-40")
        et = np.arange(80, dtype=float).reshape(2, 40)
        np.testing.assert_array_equal(
            regroup(et, np.full(40, 320), shares), et.mean(axis=1)
        )
        # Marker values only. The altered inputs never enter a simulation.
        soil = runs / "p1.sol"
        head, body = soil.read_text().split("Any comments:\n")
        key = "200.0 0.9 100.8000"
        profiles = body.split(key)
        assert len(profiles) == 5
        soil.write_text(
            head
            + "Any comments:\n"
            + key.join(profiles[:2])
            + "200.0 0.9 101.0000"
            + key.join(profiles[2:])
        )
        lines[6] = "0.0, 0.30 1.0, 0.30"
        slope.write_text("\n".join(lines) + "\n")
        man = runs / "p1.man"
        marker = "used for each OFE\n"
        head, table = man.read_text().split(marker)
        rows = table.splitlines()
        rows[1] = "  2"
        rows[4 + 2 + 2 * 4 + 3] = "      2 # yearly index <Year 2>"
        man.write_text(head + marker + "\n".join(rows) + "\n")
        try:
            expand(src, base / "unaligned", 4)
        except ValueError as error:
            assert "Physical change" in str(error)
        else:
            raise AssertionError("A physical change inside a cell was accepted")

        expand(src, base / "marked", 2)
        out = base / "marked/runs"
        profiles = (
            (out / "p1.sol").read_text().split("Any comments:\n")[1].splitlines()[2::7]
        )
        grades = (out / "p1.slp").read_text().splitlines()[4::2]
        table = (out / "p1.man").read_text().split(marker)[1].splitlines()
        for fields, token in [
            (profiles, "101.0000"),
            (grades, "0.30"),
            (table[:40], "2"),
            (table[42 + 80 + 1 : 42 + 160 : 2], "2 # yearly"),
        ]:
            assert [j for j, line in enumerate(fields) if token in line] == list(
                range(1, 10)
            )
        assert not any("2 # yearly" in line for line in table[42:122] + table[202:])
    assert pct(0, 0) == 0 and pct(1, 0) > LIMIT_PCT
    assert pct(1000.99, 1000) < LIMIT_PCT == pct(1001, 1000) < pct(1001.01, 1000)


if __name__ == "__main__":
    probe(*(Path(x).resolve() for x in sys.argv[1:]))
