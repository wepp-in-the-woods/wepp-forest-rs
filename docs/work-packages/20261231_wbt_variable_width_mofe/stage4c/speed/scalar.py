"""Check actual scratch increments independently of the hourly model using 65-digit decimal logs."""

import os
import subprocess
from decimal import Decimal, localcontext
from pathlib import Path

z = Path(os.environ["Z"])
src = z / "probe/src/infiltration.rs"


def build():
    body = f'#[path="{src}"] mod infiltration;\n'
    for name in ("bound", "rate"):
        code = (
            (z / f"src-{name}/src/event/ponding.rs")
            .read_text()
            .split("fn increment(", 1)[1]
        )
        body += "fn " + name + "(" + code + "\n"
    mid = (z / "src-mid/src/event/ponding.rs").read_text()
    body += """
fn main() {
 for start in [0.,1e-12,1e-7,1e-4,1e-2,0.1,1.] {
  for suction in [0.,1e-7,1e-5,1e-3,0.01,0.1,1.] {
   for k in -18..=0 {
    let g=10_f64.powi(k);
    let b=2.*start+g;
    let gs=g*suction;
    let extra=if gs>0. {4.*gs/(b+(b*b+8.*gs).sqrt())} else {0.};
    for limit in [1e-7,1e-3,10.] {
        let a=bound(start,suction,g,limit);
        let r=rate(start,suction,g,limit);
        println!("{start} {suction} {g} {limit} {} {a} {r}",(g+extra).min(limit));
    }
   }
  }
 }
}"""
    assert "4. * gs / (b + (b*b + 8.*gs).sqrt())" in mid
    script = z / "compare.rs"
    script.write_text(body)
    subprocess.run(
        ["rustc", "--edition", "2024", "-O", script, "-o", z / "compare"], check=True
    )
    return subprocess.check_output([z / "compare"], text=True)


def exact(f, s, g):
    if not s:
        return g
    # g = d - s ln(1+d/(f+s)), increasing in d
    lo = g
    hi = g + s + (2 * g * s).sqrt()
    for _ in range(120):
        d = (hi + lo) / 2
        if d - s * (1 + d / (f + s)).ln() < g:
            lo = d
        else:
            hi = d
    return (lo + hi) / 2


with localcontext() as ctx:
    ctx.prec = 65
    roots = {}
    error = {k: [] for k in ["mid", "bound", "rate"]}
    for line in build().splitlines():
        f, s, g, lim, *v = [Decimal.from_float(float(a)) for a in line.split()]
        if (f, s, g) not in roots:
            roots[f, s, g] = exact(f, s, g)
        ref = min(lim, roots[f, s, g])
        for arm, value in zip(error, v, strict=True):
            assert 0 <= value <= lim
            error[arm].append(
                (float(abs(value - ref) / ref), float(abs(value - ref)), line)
            )
    for arm, e in error.items():
        print(
            arm,
            len(e),
            "worst relative",
            max(e),
            "worst absolute m",
            max(e, key=lambda a: a[1]),
        )
        if arm != "mid":
            assert max(e)[0] <= 1e-4
