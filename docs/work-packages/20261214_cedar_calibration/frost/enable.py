"""Create a separate Cedar snapshot with FROSTN active on all hillslopes."""

import re
import shutil
import sys
from pathlib import Path

# WEPPpy FrostOpts defaults, also the defaults for a missing file in Rust.
FROST = "1  10  10\n1.0  1.0  1.0  1e-05  1e-05  0.5\n"


def enable(src, dest):
    assert (src / "pw0.sol").read_text().splitlines()[2].split() == ["371", "1"]
    assert not (src / "frost.txt").exists()
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("*.err"))
    soils = list(dest.glob("p[0-9]*.sol"))
    assert len(soils) == 864
    count = 0
    for path in soils:
        lines = path.read_bytes().splitlines(keepends=True)
        assert lines[0].strip() == b"7778"
        i = (
            next(i for i, line in enumerate(lines) if line.strip() == b"Any comments:")
            + 1
        )
        fields = list(re.finditer(rb"\S+", lines[i]))
        assert len(fields) == 2 and fields[1][0] == b"0", path
        count += int(fields[0][0])
        j = fields[1].start()
        lines[i] = lines[i][:j] + b"1" + lines[i][j + 1 :]
        path.write_bytes(b"".join(lines))
    assert count == 1904
    (dest / "frost.txt").write_text(FROST)
    print(f"Enabled KSFlag on {len(soils)} hillslopes, {count} OFEs")


if __name__ == "__main__":
    enable(*map(Path, sys.argv[1:]))
