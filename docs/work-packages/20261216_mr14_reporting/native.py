"""Run the pinned report expressions with the release's own observed inputs."""

import subprocess
import sys
import tempfile
from itertools import groupby
from pathlib import Path

from reconcile import AREA, EPS, check, date, real, table

REV = "b96bfced25b7388e930100693f5549df93375a99"


def lines(name, start, end):
    source = subprocess.check_output(["git", "-C", sys.argv[2], "show", f"{REV}:src/{name}.for"])
    return "\n".join(source.decode("latin1").splitlines()[start - 1 : end])


driver = f"""      program reports
      real q1(0:144,1),peakro(1),harea(1),effdrn(1),runoff(1),
     1 sbrunf(1),sbrunv(1),slplen(1),fwidth(1),drainq(1)
      character*7 elementpeak
      character*8 event(1)
      ntchr=144
      ichan=1
      dtchr=600
      nplane=1
      iplane=1
      ihill=1
      drainq=0
      do
        read(*,*,end=99) q1,peakro,harea,effdrn,runoff,sbrunf,
     1                    slplen,fwidth
{lines("wshchr", 677, 684)}
{lines("wshchr", 713, 719)}
        event(1)='NONE'
{lines("wshpas", 170, 172)}
{lines("wshpas", 260, 265)}
          endif
        endif
{lines("sedout", 486, 490)}
        print *,itpk,qchpk,chvol,event(1),' ',elementpeak,
     1     {lines("sedout", 506, 506).split(",")[0][6:]},
     1     {lines("wshpas", 246, 246).split(",")[-1]}
     1     {lines("wshpas", 247, 247)[6:].split(",")[0]}
      enddo
 99   end
"""
folder = Path(sys.argv[1]) / "full"
daily = table(folder, "peak/interchange/chan.out").to_pylist()
wb = table(folder, "peak/interchange/chanwb").to_pylist()
points = table(folder, "steps/interchange/chan.out").to_pylist()
hill = table(folder, "output/interchange/H.pass").to_pylist()
elements = {date(r): r for r in table(folder, "output/interchange/H.element").to_pylist()}
opening = 0.0
cases = []
for r, p, balance, (key, g) in zip(daily, hill, wb, groupby(points, date), strict=True):
    samples = [x["Peak_Discharge (m^3/s)"] for x in g]
    assert date(r) == date(p) == date(balance) == key
    e = elements.get(key, {})
    cases.append(
        [
            opening,
            *(samples if len(samples) == 144 else samples * 144),
            e.get("PeakRO", 0) / 3.6e6,
            AREA,
            e.get("EffDur", 0) * 3600,
            p["runoff"],
            p["sbrunf"],
            248.9,
            372.4,
        ]
    )
    opening = samples[-1]
# Positive tie, then the zero-outlet P11 SUBEVENT operands (2000/180).
cases.append([1.0, 1.0, 1.0] + [0.0] * 142 + [0.0, AREA, 0.0, 0.0, 0.0, 248.9, 372.4])
cases.append([0.0] * 145 + [0.0, 486.72, 0.0, 0.0, 0.21895328164100647 / (3.6 * 33.8), 3.6, 33.8])
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "probe.for"
    src.write_text(driver)
    exe = src.with_suffix("")
    subprocess.run(["gfortran", "-std=legacy", "-ffixed-line-length-none", src, "-o", exe], check=True)
    output = subprocess.check_output(
        [exe], text=True, input="".join(" ".join(map(str, x)) + "\n" for x in cases)
    )
result = [line.split() for line in output.splitlines()]
assert int(result[-2][0]) == 1 and result[-1][3] == "SUBEVENT"
different = []
for r, b, h, (t, q, vol, kind, peak, duration, flow) in zip(daily, wb, hill, result[:-2], strict=True):
    assert (int(t) * 600, real(q), real(vol)) == (
        r["Time (s)"],
        r["Peak_Discharge (m^3/s)"],
        b["Outflow (m^3)"],
    )
    if h["event"] == "EVENT":
        assert kind == "EVENT"
        e = elements[date(h)]
        check(float(peak), e["PeakRO"], EPS, 0.0005)
        check(real(duration), e["EffDur"], EPS)
        check(real(flow), h["peakro"], 4 * EPS)
    elif kind == "NONE" and h["event"] == "SUBEVENT":
        assert h["sbrunv"] <= 0.01
        different.append((date(h), h["sbrunv"]))
    else:
        assert kind == h["event"].replace("NO EVENT", "NONE")
print(
    "WSHCHR matching dates",
    len(daily),
    "WSHPAS suppressed",
    different[:1],
    len(different),
    "maximum, total m3",
    max(different, key=lambda x: x[1], default=None),
    sum(x[1] for x in different),
)
