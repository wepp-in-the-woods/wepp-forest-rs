"""Add read-only exchange markers to an archived Forest tree."""
from pathlib import Path
import sys

src = Path(sys.argv[1]) / "src"
p = src / "frwatc.for"
s = p.read_text()
marker = """      do i=1,nsl(iplane)
        if (nfine(i).gt.0) write(*,*) 'MARK',year,sdate,
     1    iplane,i,wbtofs,st(i,iplane),yst(i,iplane),
     1    dg(i,iplane),thetdr(i,iplane),nwfrzz(i,iplane),
     1    (slsw(j,i,iplane),slfsd(j,i,iplane),j=1,nfine(i))
      enddo
"""
for anchor, name in [("      if (wbtofs .eq. 0) then", "BEFORE"), ("      return\n", "AFTER")]:
    assert s.count(anchor) == 1
    s = s.replace(anchor, marker.replace("MARK", name) + anchor)
p.write_text(s)
