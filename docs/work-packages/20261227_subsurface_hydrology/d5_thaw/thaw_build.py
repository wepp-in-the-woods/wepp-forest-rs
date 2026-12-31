"""Build the bounded scratch experiment from the recorded synchronized driver."""

import difflib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d5_sensitivity"))
from impact_runs import BINARY, sha
from winter_runs import FROST, GATE, HOURLY, RELEASE

PICK = "        let branch = Self::select_frost_branch(flux, q, flux + q, depth);"
SURFACE = """
        // Pond freezing can exhaust the hour before a soil front forms.
        // Use MLTTP for active surface ice. No lower front exists to thaw.
        let surface_only = branch == 0. && depth.frdp == 0.
            && self.fine[0].slsic_m >= ACTIVE_SURFACE_ICE_M
            && flux > WB11_ZERO_THRESHOLD;
        let branch = if surface_only { 3. } else { branch };
"""
BOTTOM = "if branch >= 2. && !thawed_through {"
TRACE = """
        if surface_only {
            let c=&self.fine[0];
            println!("MELT,{day},{temp},{snow},{snow_k},{residue_depth},{residue_k},{},{},{},{},{},{},{}",
                c.fine_layer_thickness_m, before.0, c.slsic_m, before.1, c.slsw_theta, before.2,self.ponded);
        }
"""


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def patch(work, archive):
    src = archive / "model/src/continuous"
    code = work / "model/src/continuous"
    f = (src / "frost.rs").read_text()
    assert f == (HERE.parents[3] / "src/continuous/frost.rs").read_text()
    start = f.index(
        "        let (r, _, _) = Self::frost_surface_heat_path(",
        f.index("    pub(super) fn hour("),
    )
    end = f.index("\n    }\n\n    fn publish_layers", start)
    parent = f[start:end]
    both = replace(parent, PICK, PICK + SURFACE)
    fixed = replace(
        both, BOTTOM, "if !surface_only && branch >= 2. && !thawed_through {"
    )
    trial = replace(f, parent, fixed)
    (work / "surface.diff").write_text(
        "".join(
            difflib.unified_diff(
                f.splitlines(keepends=True),
                trial.splitlines(keepends=True),
                fromfile="a/src/continuous/frost.rs",
                tofile="b/src/continuous/frost.rs",
                n=1,
            )
        )
    )
    observed = replace(
        fixed,
        "        let thawed_through = branch",
        "        let before=(self.fine[0].slsic_m,self.fine[0].slsw_theta,self.ponded);\n        let thawed_through = branch",
    )
    observed = replace(
        observed,
        "        if branch != 0. && self.controls.wint_red",
        TRACE + "        if branch != 0. && self.controls.wint_red",
    )
    probe = (HERE / "cell.rs.in").read_text()
    for label, body in (("PARENT", parent), ("BOTH", both), ("SURFACE", fixed)):
        body = (
            body[: body.index("        let q = Self::lower_front_heat_w_m2(")]
            + body[body.index("        let flux = if temp.abs()") :]
        )
        probe = replace(probe, "/*" + label + "*/", body)
    f = replace(f, parent, observed)
    f = replace(
        f, "    pub(super) fn frozen(&self)", FROST + "    pub(super) fn frozen(&self)"
    )
    (code / "frost.rs").write_text(f + "\n" + probe)
    mod = (
        (src / "mod.rs")
        .read_text()
        .replace("mod frost;", "pub mod frost;")
        .replace("mod distributed {", "pub mod distributed {")
    )
    (code / "mod.rs").write_text(mod)
    # Retain the previous observer but never invert a winter decision.
    gate = (
        GATE[: GATE.index("            let winter = if")]
        + GATE[GATE.index("            if watch {") :]
    )
    driver = (src / "scheduled.rs").read_text()
    for anchor, trace in [
        ("            let input = winter.then(||", gate.replace("45..=68", "34..=68")),
        (
            "                        }\n                    },\n                )?;\n                snow_m=",
            HOURLY,
        ),
        ("            let application = if irrigated {", RELEASE),
    ]:
        driver = replace(driver, anchor, trace + anchor)
    (code / "scheduled.rs").write_text(driver)
    (work / "model/examples/cell.rs").write_text("""fn main(){
        wepp_forest_rs::continuous::frost::check_cell();
        wepp_forest_rs::continuous::distributed::frost::check_cell();
    }
""")


def compile_model(work):
    with (work / "build.log").open("w") as log:
        subprocess.run(
            [
                "cargo",
                "build",
                "--release",
                "--locked",
                "--offline",
                "-j",
                "14",
                "--bin",
                "wepp-forest-rs",
                "--example",
                "cell",
            ],
            cwd=work / "model",
            stdout=log,
            stderr=log,
            check=True,
        )
        print(sha(work / BINARY), file=log)
    with (work / "cell.csv").open("w") as out:
        print(
            "bits,mode,test,temp,lower,active,opening,theta0,pond0,ice,theta,pond,bottom,published_ice,published_liquid",
            file=out,
            flush=True,
        )
        subprocess.run(
            [work / "model/target/release/examples/cell"], stdout=out, check=True
        )


if __name__ == "__main__":
    w, v = map(Path, sys.argv[1:])
    shutil.copytree(v / "model", w / "model", ignore=shutil.ignore_patterns("target"))
    patch(w, v)
    compile_model(w)
