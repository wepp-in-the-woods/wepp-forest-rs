"""Change only the delivery schedule in the independent D5 integrated fixtures."""

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sync_build import BASE, HERE, block, replace, span


def generate(w):
    w.mkdir()
    src = w / "src"
    subprocess.run(
        [sys.executable, "-B", BASE / "d5_integrated/build.py", w], check=True
    )

    def read(name):
        return (src / f"{name}.rs").read_text()

    def save(name, text):
        (src / f"{name}.rs").write_text(text)

    law = read("integral")
    rate = span(law, "    fn test_flux", "\n}")
    rate = (
        rate.replace("test_flux", "face_rate")
        .replace("-> (f64, f64)", "-> f64")
        .replace("return base;", "return k;")
        .replace("self.solve(w, input, rate)", "rate")
    )
    save(
        "timing", "impl BinLaw {\n" + rate + "\n}\n" + (HERE / "halves.rs").read_text()
    )
    shutil.copyfile(HERE / "arrivals.rs", src / "arrivals.rs")
    stress = block(
        read("stress"), "// Drive a ramp", "fn main()", 'include!("timing.rs");\n'
    )
    stress = stress.replace("0..3 {", "3..4 {").replace(
        "let mut error = q;", "let mut error = q[0]+q[1];"
    )
    stress = block(
        stress,
        "                                let (v, s) = if method",
        "                                error +=",
        """                                let (v,s)=law.halves(xs,source,q);
                                let y=w+source*dt+q[0]+q[1]-v-s[0]-s[1];
""",
    ).replace("error -= q;", "error -= q[0]+q[1];")
    save("ramps", stress)
    p = read("probe").replace(
        'include!("integral.rs");', 'include!("integral.rs");\ninclude!("timing.rs");'
    )
    p = p.replace(
        "let mut incoming = feed * dt;",
        "let mut incoming=feed*dt; let mut bins=[incoming/2.;2];",
    )
    p = replace(
        p,
        "let q=dx*law.integrated(stencil,incoming/dt/dx,f64::INFINITY).1;",
        """let (_,f)=law.halves(stencil,0.,bins.map(|v|v/dx));
            bins=f.map(|v|v*dx);
            let q=bins[0]+bins[1];""",
    )
    p = replace(
        p,
        "moment += (time - 80.5) * q;\n            second += ((time - 80.5).powi(2) + dt * dt / 12.) * q;",
        """for j in 0..2 {
                let a=time+(j as f64-0.5)*dt/2.-80.5;
                moment+=a*bins[j];
                second+=(a*a+dt*dt/48.)*bins[j];
            }""",
    )
    save(
        "delivery",
        p.replace("for n in [20, 40, 80, 160, 320, 640]", "for n in [160]").replace(
            "for method in 0..2", "for method in 1..2"
        ),
    )
    for name in ["arrivals", "ramps", "delivery"]:
        subprocess.run(
            ["rustc", "--edition", "2024", "-O", src / f"{name}.rs", "-o", w / name],
            check=True,
        )
        with (w / f"{name}.csv").open("w") as stream:
            subprocess.run([w / name, w], stdout=stream, check=True)
    df = pd.read_csv(w / "arrivals.csv")
    t = 1 - 0.5 / 8
    wet_x = 4 * (-np.expm1(-2 * t))
    wet_y = 2 * (1 - (1 + 2 * t) * np.exp(-2 * t))
    dry_x = 4 * np.exp(-2)
    for name, x, y, total in [
        ("wetting", wet_x, wet_y, 7.5),
        ("recession", dry_x, dry_x, 4),
    ]:
        toe = ((total - x) / 2 - y) / 2
        match = df.forcing == name
        for col, exact in [
            ("donor", x),
            ("receiver", y),
            ("vertical", total - x - y - toe),
            ("toe", toe),
        ]:
            df.loc[match, col + "_error"] = df.loc[match, col] - exact
        errors = df.loc[match].set_index(["steps", "split"]).toe_error.unstack()
        assert (errors.abs().diff().dropna() < 0).all().all()
        assert (errors[True].abs() < errors[False].abs()).all()
        assert (errors[False] > 0).all() == (name == "wetting")
    df.to_csv(w / "timing.csv", index=False, float_format="%.11g")
    ramps = pd.read_csv(w / "ramps.csv")
    assert len(ramps) == 2520
    ramps["closure"] = abs(ramps.closure)
    ramps.groupby(["steps", "kv", "vmax"], as_index=False).agg(
        cases=("failed", "size"),
        failed=("failed", "sum"),
        overshoot=("overshoot", "max"),
        inversion=("inversion", "max"),
        closure=("closure", "max"),
    ).to_csv(w / "halves.csv", index=False, float_format="%.11g")
    ramps[ramps.failed].to_csv(w / "violations.csv", index=False, float_format="%.11g")
    print(ramps.failed.sum(), len(ramps))
    data = pd.read_csv(w / "delivery.csv")
    assert len(data) == 24
    assert (
        abs(data[data.case == "pulse"].total - 1)
        < (320 * data.steps.max() + 160) * np.finfo(float).eps
    ).all()
    data.drop(columns="seconds").to_csv(
        w / "shapes.csv", index=False, float_format="%.11g"
    )


if __name__ == "__main__":
    generate(Path(sys.argv[1]).resolve() / "timing")
