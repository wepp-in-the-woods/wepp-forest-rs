"""Read-only comparison of the FROSTN_HOUR decision block at the two cited pins."""

import hashlib
import subprocess
import sys
from pathlib import Path

import pandas as pd

PREFIX = """      program decision
      implicit none
      real frdp(1),thdp(1),tthawd(1),qhtout,qdry
      integer iplane,frzflg
      iplane=1
      thdp(1)=0.
      tthawd(1)=0.
      do
        read(*,*,end=10) frdp(1),qhtout,qdry
"""
SUFFIX = """        write(*,*)frzflg
      enddo
   10 end
"""


def run(work, native):
    rows = []
    # Compare a known soil front, incipient pond ice, cooling and the original
    # Cedar fluxes. This block receives no ice mass or surface flag.
    tests = [
        ("front", 0.005, 35, 2.5, 3),
        ("surface", 0, 35, 2.5, 0),
        ("no_lower", 0, 35, 0, 0),
        ("cooled", 0, -35, 2.5, 1),
        ("cedar_day41_h13", 0, 11.971754528365032, 2.5592525508042208, 0),
    ]
    for revision in [
        "86924d1f7728f2d5676e8e0584d0e38326ce1508",
        "b96bfced25b7388e930100693f5549df93375a99",
    ]:
        raw = subprocess.check_output(
            ["git", "-C", native, "show", revision + ":src/frostn.for"]
        )
        text = raw.decode("latin1")
        i = text.index("      if ((tthawd", text.index("Freezing or Thawing process"))
        j = text.index("      if (frzflg .eq. 1) then", i)
        src = work / (revision + ".for")
        src.write_bytes((PREFIX + text[i:j] + SUFFIX).encode("latin1"))
        exe = src.with_suffix("")
        subprocess.run(
            ["gfortran", "-ffixed-line-length-none", src, "-o", exe], check=True
        )
        data = "".join(f"{d} {top} {lower}\n" for _, d, top, lower, _ in tests)
        results = subprocess.check_output([exe], input=data, text=True).split()
        for (label, d, top, lower, branch), actual in zip(tests, results, strict=True):
            assert int(actual) == branch
            rows.append(
                {
                    "revision": revision,
                    "frostn_sha256": hashlib.sha256(raw).hexdigest(),
                    "test": label,
                    "front_m": d,
                    "qhtout": top,
                    "qdry": lower,
                    "frzflg": actual,
                }
            )
    pd.DataFrame(rows).to_csv(work / "native.csv", index=False)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
