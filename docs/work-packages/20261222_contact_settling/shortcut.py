"""Apply to the scratch tree after the reuse build. No changes to water or success criteria."""

import sys
from pathlib import Path

from measure import change, rebuild


def ranges(folder):
    file = folder / "src/continuous/erosion/timed.rs"
    s = file.read_text()
    first = s.index(
        "        let mut moving = Load::default();", s.index("    fn advance(")
    )
    last = s.index("            let out = physics", first)
    change(
        file,
        s[first:last],
        """
        let mut moving = Load::default();
        let mut i=0;
        while i<cells{
            if step.strips[i].out==0. && self.mobile[i].0.is_empty(){
                // Only the first empty cell can receive upstream mass.
                self.mobile[i].mix(&moving);
                moving=Load::default();
                i+=1;
                while i<cells && step.strips[i].out==0. && self.mobile[i].0.is_empty(){i+=1;}
                continue;
            }
            let cell=&mut self.mobile[i];
            let water=step.strips[i];
""",
    )
    change(
        file,
        "moving = out;\n        }\n        budget.exported",
        "moving = out; i+=1;\n        }\n        budget.exported",
    )


def constants(folder):
    file = folder / "src/continuous/erosion/timed.rs"
    ops = folder / "third_party/openwepp/erosion/erosion_operands.rs"
    change(
        file,
        "struct Physics {",
        "struct Physics { powers: [f64;5], friction:(f64,f64),",
    )
    change(
        file,
        "Ok(Self {\n            particles,",
        """Ok(Self {
        powers:particles.map(|p|p.spg.powf(-0.4)),
        friction:erosion_rill_friction(s.rill_cover.into(),day.post_growth_canopy_height_m.into(),s.max_height_m.into(),s.max_live_friction.into())?,
        particles,""",
    )
    change(
        file,
        "let h = erosion_rill_hydraulics(\n                q / self.width",
        "let h = shared_shear(\n                q / self.width",
    )
    change(
        file,
        "&self.cover,\n                width,",
        "self.friction,\n                width,",
    )
    change(
        file,
        "erosion_yalin_with_class_shares(tau, &self.particles, self.sand)?",
        "shared_yalin(tau, &self.particles, self.sand, &self.powers)?",
    )
    change(ops, "fn erosion_rill_friction(", "pub(super) fn erosion_rill_friction(")
    body = ops.read_text()

    def variant(old, new, args):
        start = body.index("pub fn " + old + "(")
        return (
            body[start : body.index("\n}", start) + 2].replace(old, new).replace(*args)
        )

    shear = variant(
        "erosion_rill_hydraulics",
        "shared_shear",
        ("cover: &ErosionRillCoverInputs", "friction:(f64,f64)"),
    )
    shear = shear.replace(
        "erosion_rill_friction(cover.rilcov, cover.canhgt_m, cover.hmax_m, cover.flivmx)?",
        "friction",
    )
    capacity = variant(
        "erosion_yalin_with_class_shares",
        "shared_yalin",
        ("sand: f64,", "sand: f64,powers:&[f64;5],"),
    ).replace("class.spg.powf(-0.4)", "powers[index]")
    with ops.open("a") as stream:
        stream.write("\n" + shear + "\n" + capacity + "\n")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    for mode, edit in [("ranges", ranges), ("constants", constants)]:
        edit(root / "fixed-src")
        rebuild(root, mode)
