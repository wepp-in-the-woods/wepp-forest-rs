"""Instrument the previous scratch solver without changing water or its reference load."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "20261222_coupled_pulses"
sys.path.insert(0, str(OLD))
from build import compile_lab


def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def assemble(lab):
    src = lab / "src/continuous"
    shutil.copy(HERE / "fate.rs", src)
    water = (OLD / "couple.rs").read_text()
    for before, after in [
        ("struct StripState {", "struct StripState { log: Actions,"),
        (
            "let mut pass = Parcel::default();",
            "assert_eq!(panels,1); self.log=Actions::default(); let mut pass = Parcel::default();",
        ),
        (
            "self.soil.add(self.held.take(held));",
            "self.log.drain=share(held,r); self.log.infiltrate=share(take,m); self.soil.add(self.held.take(held));",
        ),
        (
            "self.held.add(self.mobile.take(cap));",
            "self.log.refill=share(cap,self.mobile.sum()); self.held.add(self.mobile.take(cap));",
        ),
        (
            "self.held.add(self.mobile.take(c));",
            "self.log.cover=share(c,self.mobile.sum()); self.held.add(self.mobile.take(c));",
        ),
        ("if time == 0. ||", "self.log.contact(q,time,m); if time == 0. ||"),
        (
            "pass.load.mix(&self.load.withdraw",
            "self.log.export=outgoing/m; pass.load.mix(&self.load.withdraw",
        ),
        (
            "self.mobile.add(inlet.water);",
            "self.log.empty=self.mobile.sum()==0.; self.mobile.add(inlet.water);",
        ),
    ]:
        water = replace(water, before, after)
    (src / "couple.rs").write_text(water)
    driver = (OLD / "pulse.rs").read_text()
    for before, after in [
        ('if test == "donor" {', 'if args[7] == "off" {'),
        (
            "let mut high = 0_f64;",
            'if args[8]=="local" {partition_control(&b);} let mut lab = FateTrial::new(&args, n); let mut high = 0_f64;',
        ),
        (
            "let mut preceding = false;",
            "lab.begin(&inlet.load); let mut preceding = false;",
        ),
        (
            "inlet = s.advance(&b, dt, slope, inlet, panels, a);",
            """let was_dry=s.mobile.sum()==0.;
       lab.incoming(i,&inlet.load);
       inlet = s.advance(&b, dt, slope, inlet, panels, a);
       lab.visit(i,&b,s,&inlet,was_dry,time,phase);""",
        ),
        (
            "max_patches = max_patches.max(patches);",
            "lab.record(time); max_patches = max_patches.max(patches);",
        ),
        (
            "elapsed = end;\n            }\n        }",
            """elapsed = end;
            }
            // Every chosen phase spans a whole number of eighth-transits.
            let bins=(duration*8.) as usize;
            if tick*bins % steps == 0 { lab.sample(origin+elapsed,phase,tick==steps); }
        }""",
        ),
    ]:
        driver = replace(driver, before, after)
    (src / "pulse.rs").write_text(driver + '\ninclude!("fate.rs");\n')
    subprocess.run(
        ["cargo", "build", "--offline", "--release", "--locked"], cwd=lab, check=True
    )


if __name__ == "__main__":
    lab = Path(sys.argv[1]).resolve()
    compile_lab(lab)
    assemble(lab)
