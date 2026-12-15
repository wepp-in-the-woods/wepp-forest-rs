"""Mechanism checks in the isolated build prepared by controls.py."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

work, reference = (Path(a).resolve() for a in sys.argv[1:3])
root = Path(__file__).resolve().parents[3]
build = work / "sensitivity"
env = dict(os.environ, CARGO_TARGET_DIR=str(build / "target"))
jobs = []
for case in ("classes", "reset", "fresh_first"):
    s = (root / "src/channel_storage.rs").read_text()
    main = (root / "src/channel.rs").read_text()
    if case == "classes":
        # Each class spends its own share of the shear budget on loose
        # sediment first. Remaining shares determine the texture of incision.
        s = s.replace("release: f64,", "release: [f64; C],")
        s = s.replace("opening.split(release)", "opening.split(release[k])")
        s = s.replace("contains(&release)", "contains(&release[k])")
        s = s.replace("incoming, 0., 0., [0.; C]", "incoming, 0., [0.; C], [0.; C]")
        start = s.index("        let stock = self.loose.iter()")
        end = s.index("        let mut trial = bed.clone();", start)
        s = (
            s[:start]
            + """
        let sum=particles.iter().map(|p|p.2).sum::<f64>();
        let mut unspent=particles.map(|p|budget*(p.2/sum));
        let release:[f64;C]=std::array::from_fn(|k|{
            let loose=self.loose[k].total();
            let alloc=unspent[k];
            unspent[k]=(alloc-loose).max(0.);
            if loose>0. {(alloc/loose).min(1.)}else{0.}
        });
        let remaining=unspent.iter().sum::<f64>();
        """
            + s[end:]
        )
        s = s.replace("budget > mobilized", "remaining > 0.").replace(
            "(budget - mobilized)", "remaining"
        )
        s = s.replace(
            "let removed = release * stock + fresh;",
            "let removed = self.loose.iter().zip(release).map(|(m,r)|m.total()*r).sum::<f64>()+fresh;",
        )
        s = s.replace("release * self.loose[k]", "release[k] * self.loose[k]")
        start = s.index("        let sum = particles.iter()")
        end = s.index("        let scale =", start)
        s = (
            s[:start]
            + """
        let fractions=if remaining>0. {unspent.map(|x|x/remaining)} else {[0.; C]};
        """
            + s[end:]
        )
    elif case == "reset":
        # Discard warm-up stock only, retain the full hydrologic and DCAP history.
        key = "        passes.start_day(day_index)?;"
        assert main.count(key) == 1
        main = main.replace(
            key,
            """        if d.year==1986 && j==1 {
            for state in &mut channels {state.loose = Some(Default::default());}
        }
"""
            + key,
        )
    else:
        # Reverse the priority with the same total entrainment allowance.
        start = s.index("        let mobilized =")
        end = s.index("        let mut trial", start)
        s = s[:start] + s[end:]
        s = s.replace("budget > mobilized", "budget > 0.").replace(
            "(budget - mobilized)", "budget"
        )
        s = s.replace(
            "        let removed = release * stock + fresh;",
            """        let release=if stock>0. {
            ((budget-fresh).max(0.)/stock).min(1.)
        } else {0.};
        let removed = release * stock + fresh;""",
        )
    (build / "src/channel_storage.rs").write_text(s)
    (build / "src/channel.rs").write_text(main)
    subprocess.run(
        ["cargo", "build", "--release", "--locked"], cwd=build, env=env, check=True
    )
    exe = work / (case + ".exe")
    shutil.copy(build / "target/release/wepp-forest-rs", exe)
    jobs.append(
        subprocess.Popen(
            [
                exe,
                "watershed",
                reference / "runs/pw0.run",
                work / case,
                "--threads",
                "7",
            ]
        )
    )
assert [p.wait() for p in jobs] == [0, 0, 0]
