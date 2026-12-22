"""Focused read-only diagnostic for deck 1641, OFE 2."""

import sys
from pathlib import Path

from sweep import PIN, base, patch, sub

# isort: split
from compare import write


def instrument(src):
    patch(src)
    t = src / "erosion/timed.rs"
    sub(
        t,
        "                let (_,mass)=solve(",
        """                if source==(2,2686) && h==0 {eprintln!("PULSE {dt} {start} {accepted} {face} {load}");}
                let (_,mass)=solve(""",
    )
    sub(
        t,
        "        let (_,per_width)=solve(",
        """        if source==(2,2686) && h==0 {eprintln!("PULSE 60 0 {accepted} {face} {load}");}
        let (_,per_width)=solve(""",
    )
    f = src.parents[1] / "third_party/openwepp/erosion/erosion_continuity.rs"
    sub(
        f,
        "    Ok(DirectWave1ContinuityState {\n        active: true,",
        """    let mut peak=0f64;
    for s in coefficients {
        let eval=|x|wave1_classifier_shear(s.a,s.b,s.c,x);
        peak=peak.max(eval(s.xu)).max(eval(s.xl));
        if s.a<0. {
            let x=-s.b/(2.*s.a);
            if x>s.xu && x<s.xl { peak=peak.max(eval(x)); }
        }
    }
    eprintln!("STRESS {} {} {} {} {} {} {}",inputs.shrsol_pa,peak*inputs.shrsol_pa,inputs.tcadjf*inputs.shcrit_pa,
            total_detach_kg_m*inputs.field_width_m,total_depos_kg_m*inputs.field_width_m,
            exported_kg_m*inputs.field_width_m,interrill_kg_m2*inputs.field_width_m*inputs.slplen_m);
    Ok(DirectWave1ContinuityState {
        active: true,""",
    )


def analyze(root):
    rows = []
    with (root / "1641/log").open() as lines:
        for line in lines:
            if line.startswith("PULSE "):
                _, dt, t, a, v, m = line.split()
                stress = next(lines).split()
                assert stress[0] == "STRESS"
                rows.append(
                    {
                        "date": "0008/130",
                        "ofe": 2,
                        "minutes": dt,
                        "start_min": t,
                        "accepted_m3": a,
                        "direct_m3": v,
                        "incoming_kg": m,
                        **dict(
                            zip(
                                [
                                    "average_slope_pa",
                                    "max_classifier_pa",
                                    "critical_pa",
                                    "det_kg",
                                    "dep_kg",
                                    "export_kg",
                                    "interrill_kg",
                                ],
                                stress[1:],
                                strict=True,
                            )
                        ),
                    }
                )
    assert rows
    write(root, "pulse", rows)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    base.PIN = PIN
    base.patch = instrument
    base.build(root)
    if not base.run(root, 1641):
        raise SystemExit("Incomplete diagnostic")
    analyze(root)
