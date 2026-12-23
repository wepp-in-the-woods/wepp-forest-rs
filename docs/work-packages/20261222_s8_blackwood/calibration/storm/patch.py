"""Make a private Jan 1–2 1997 precipitation timing test in a fresh 260dc20c tree."""

import subprocess
import sys
from pathlib import Path

work = Path(sys.argv[1]).resolve()
tree = work / "tree"
study = Path(__file__).resolve().parent.parent / "mc4/hillslopes"
for name in ("control.csv", "rank.csv", "inputs.sha256"):
    (work / name).write_bytes((study / name).read_bytes())
probe = (study / "friction.patch").read_text().split("--- a/src/continuous/wave.rs")[0]
probe = (
    probe.replace("[1,4,16]", "[1,2,3]")
    .replace("alpha(input: f32, factor: usize)", "alpha(input: f32, _factor: usize)")
    .replace("input / (factor as f32).sqrt()", "input")
)
subprocess.run(
    ["patch", "--batch", "-p1"], cwd=tree, input=probe, text=True, check=True
)
p = tree / "src/continuous/winter.rs"
s = p.read_text()
needle = "            source.add(&mut input, start, hours);"
assert s.count(needle) == 1
p.write_text(
    s.replace(
        needle,
        """            if day.year==1997 && matches!(j,1|2) && super::snapshot::factor()!=1 {
                assert!(source.accepted && opening.is_none() && source.remaining_hours==0);
                // Six-hour increases at Ward Creek #3 in tenths of an inch.
                let parts:[Depth;4]=match (super::snapshot::factor(),j){
                    (2,_)=>[1.,1.,1.,1.],
                    (3,1)=>[26.,26.,20.,18.],
                    (3,2)=>[17.,14.,5.,4.],
                    _=>unreachable!(),
                };
                let total:Depth=parts.iter().sum();
                input.precip_mm=source.depth_mm;
                for (block,part) in input.hourly.chunks_exact_mut(6).zip(parts){
                    block.fill(source.depth_mm*0.001*part/(6.*total));
                }
                input.restore=true;
                return input;
            }
"""
        + needle,
    )
)
s = (
    (study / "run.py")
    .read_text()
    .replace("(1, 4, 16)", "(1, 2, 3)")
    .replace('"f4", "f16"', '"f2", "f3"')
)
a = s.index('            assert np.float32(vals["alpha_source"])')
b = s.index("            rows.append(", a)
s = (
    s[:a]
    + """            assert vals["alpha_source"]==vals["alpha_applied"]
"""
    + s[b:]
)
(work / "run.py").write_text(s)
