"""Compile the pinned Forest statements in scratch and compare parsed f32 bits."""

import subprocess
import sys
from pathlib import Path

import numpy as np

native, root = map(Path, sys.argv[1:])
pin = "3ac8e81ff53378a364ec7f3ea62eea3f53829688"


def take(file, start, end):
    code = subprocess.check_output(
        ["git", "-C", native, "show", f"{pin}:src/{file}.for"]
    )
    return "\n".join(code.decode("latin1").splitlines()[start - 1 : end])


# Work array dimension from the largest point count in any input.
cases = ["noop", "single", "precision", "joined", "all15", "all30"]
size = max(
    int(row.split()[0])
    for case in cases
    for row in (root / f"{case}.slp").read_text().splitlines()[3::3]
)
driver = f"""      program slopes
      parameter (mx={size})
      integer nslpts(1)
      real xinput(mx,1),slpinp(mx,1),yy(mx),y(mx,1),slen(1)
      real chnx(1,mx),chnslp(1,mx),slplen(1),avgslp(1)
      iplane=1
      read(*,*) version
      read(*,*) n
      do i=1,n
        read(*,*) aspect,width
        read(*,*) nslpts(1),slplen(1)
        read(*,*) (xinput(l,1),slpinp(l,1),l=1,nslpts(1))
{take("input", 406, 414)}
{take("input", 425, 433)}
{take("profil", 37, 51)}
        write(*,*) chnslp(1,1),avgslp(1)
      enddo
      end
"""
src = root / "compare.for"
src.write_text(driver)
exe = root / "compare"
subprocess.run(
    ["gfortran", "-std=legacy", "-O0", "-fcheck=all", src, "-o", exe], check=True
)
for name in cases:
    result = subprocess.check_output([exe], input=(root / f"{name}.slp").read_bytes())
    expected = np.fromstring(result.decode(), sep=" ", dtype="f").reshape(-1, 2)
    obs = np.memmap(
        root / name / "reach.bin", mode="r", dtype="<f8", shape=(len(expected), 101)
    )
    np.testing.assert_array_equal(obs[:, 3:5], expected)
    print(name, len(expected))
