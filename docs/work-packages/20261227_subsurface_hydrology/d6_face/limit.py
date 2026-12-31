"""Isolate the correction budget on the eleven slopes above the D5 bound."""

import subprocess
import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
w = Path(sys.argv[1])
s = (here / "field.rs").read_text()
# Only restrict the 8/h trial. Both quarter-cell reference methods at 64/h
# and the 1 m time reference stay identical.
anchor = "} else if method == Scheme::Cascade"
assert s.count(anchor) == 1
s = s.replace(anchor, "} else if (steps==8 && kh*dt>0.5) || method == Scheme::Cascade")
s = s.replace('include!("', f'include!("{here}/')
source = w / "limited.rs"
source.write_text(s)
binary = w / "limited"
subprocess.run(["rustc", "--edition=2024", "-O", source, "-o", binary], check=True)
keys = ["basin", "hill"]
rows = (w / "snapshot.csv").read_text().splitlines(keepends=True)


def identity(line):
    return tuple(line.split(",", 2)[:2])


fast = {identity(line) for line in rows[1:] if float(line.split(",")[11]) > 4}
(w / "fast.csv").write_text(
    rows[0] + "".join(line for line in rows[1:] if identity(line) in fast)
)
(w / "subset.csv").write_text(
    "".join(
        line
        for line in (w / "terrain.csv").read_text().splitlines(keepends=True)
        if identity(line) in fast
    )
)


def collect(arm):
    def read(name):
        d = pd.read_csv(w / (name + ".csv"))
        return d[(d.method == "Flux") & (d.steps == 8)].set_index(keys)

    field = read(arm)[["toe_mm", "deep_mm", "l1_vs_64_mm"]]
    profile = read(arm + "_profile")[["vs_cascade_mm", "vs_flux_mm"]]
    return field.join(profile)


for extra, out in [([], "fixed"), (["refine", w / "subset.csv"], "fixed_profile")]:
    with (w / (out + ".csv")).open("w") as dest:
        subprocess.run([binary, w / "fast.csv", *extra], stdout=dest, check=True)
fixed = collect("fixed")
actual = (
    pd.read_csv(w / "field.csv")
    .query('method=="Flux" and steps==8')
    .set_index(keys)
    .join(
        pd.read_csv(w / "profile.csv")
        .query('method=="Flux" and steps==8')
        .set_index(keys)[["vs_cascade_mm", "vs_flux_mm"]]
    )
)
assert len(fixed) == 11
result = fixed.add_suffix("_half").join(actual[fixed.columns].add_suffix("_budget"))
print(result.mean())
assert (actual.loc[fixed.index, fixed.columns[2:]] < fixed.iloc[:, 2:]).all().all()
result.to_csv(w / "limit.csv", float_format="%.12g")
