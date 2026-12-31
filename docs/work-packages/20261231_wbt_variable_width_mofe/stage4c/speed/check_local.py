"""Direct checks of the actual scalar solver and the logged class-supply guard."""

import os
import subprocess
from decimal import Decimal, localcontext
from pathlib import Path

z = Path(os.environ["Z"])
base = z / "probe"
here = Path(__file__).resolve().parent


def binary(name, src):
    f = z / f"{name}.rs"
    f.write_text(src)
    subprocess.run(["rustc", "--edition", "2024", "-O", f, "-o", z / name], check=True)


s = (base / "third_party/openwepp/erosion/erosion_enrichment.rs").read_text()
allocator = s[
    s.index("fn allocate_classes(") : s.index(
        "impl Wave1EnrichmentState {", s.index("fn allocate_classes(")
    )
]
binary(
    "guard",
    """
const CLASS_COUNT: usize=5;
#[allow(dead_code)]
#[derive(Debug)]
enum DirectRuntimeError {ClassSupplyDeficit {routed:f64,supply:[f64;5]}}
"""
    + allocator
    + """
fn main(){
    let supplied=[7.42131784054757e-7,7.52407690102341e-6,5.137835428071395e-6,
        9.26912378783471e-6,1.9409027442869283e-5];
    let requested=4.2082195345357154e-5;
    let total=supplied.iter().sum::<f64>();
    for w in [supplied,[0.;5],[1.;5]] {
        assert!(allocate_classes(requested,w,supplied).is_err());
        let f=allocate_classes(total,w,supplied).unwrap();
        assert!((f.iter().sum::<f64>()-1.).abs()<=5.*f64::EPSILON);
    }
    println!("{} {} {}",requested,total,requested-total);
}""",
)
print(
    "requested, available, difference",
    subprocess.check_output([z / "guard"], text=True).strip(),
)
src = z / "src-fast/src/infiltration.rs"
binary(
    "inverse",
    f'#[path="{src}"] mod ga;\n'
    + """
fn main(){
    for a in -18..=1 {
        for b in -8..=1 {
            let g=10_f64.powi(a);
            let s=10_f64.powi(b);
            for prev in [0.,g,2.*g] {
                println!("{g} {s} {prev} {}",ga::ponded_depth(g,prev,s));
            }
        }
    }
    assert_eq!(ga::ponded_depth(1e-5,0.,0.),1e-5);
    assert_eq!(ga::cumulative_infiltration_m(0.,0.,1.,1.),0.);
}""",
)
result = subprocess.check_output([z / "inverse"], text=True)
with localcontext() as context:
    context.prec = 65
    errors = []
    for line in result.splitlines():
        g, s, prev, f = [Decimal.from_float(float(u)) for u in line.split()]
        # Independently invert by bisection using the full logarithm.
        lo = Decimal(0)
        hi = g + s
        while hi - s * (1 + hi / s).ln() < g:
            hi *= 2
        for _ in range(115):
            m = (lo + hi) / 2
            if m - s * (1 + m / s).ln() < g:
                lo = m
            else:
                hi = m
        errors.append((float(abs(f - m) / m), float(abs(f - m)), line))
    print(
        "cases",
        len(errors),
        "worst relative",
        max(errors),
        "max absolute m",
        max(x[1] for x in errors),
    )
    assert max(x[0] for x in errors) < 1e-12
