"""Add a separate daily record alongside non-contour WAT in scratch builds."""

import sys
from pathlib import Path

MARK = "            write (35,1300) iplane, sdate, year, prcp*1000., rm,"
# Unit 888 is unused by both pinned models. Emit stocks and fluxes in
# their original REAL representation before WAT scaling and field rounding.
TRACE = """            write(888,*) iplane,year,sdate,prcp,
     1        ep(iplane),es(iplane),eres(iplane),sep(iplane),
     1        sbrunf(iplane),watcon(iplane),frozwt,
     1        snodpy(iplane),densg(iplane),
     1        pintlv(iplane),resint(iplane),runoff(iplane),
     1        efflen(iplane),slplen(iplane),runoffin(iplane),
     1        subrin,drainq(iplane),irdept(iplane),iraplo(iplane)
"""
for name in ("watbal.for", "watbal_hourly.for"):
    path = Path(sys.argv[1]) / name
    source = path.read_bytes()
    if source.count(MARK.encode()) != 2:
        raise ValueError(path)
    offset = source.rindex(MARK.encode())
    path.write_bytes(source[:offset] + TRACE.encode() + source[offset:])

path = Path(sys.argv[1]) / "contin.for"
source = path.read_bytes()
for marker, code in (
    (
        "              if(tmin.ge.0.0 .and. warain.gt.0.0)then",
        """              write(889,*) iplane,year,sdate,tmin,warain,
     1          rain(iplane),wmelt(iplane)
""",
    ),
    (
        "cd    Added by S. Dun, 11/06/2007 for checking the effective",
        """              write(890,*) iplane,year,sdate,
     1          rain(iplane),wmelt(iplane)
""",
    ),
):
    if source.count(marker.encode()) != 1:
        raise ValueError(marker)
    source = source.replace(marker.encode(), code.encode() + marker.encode())
path.write_bytes(source)
