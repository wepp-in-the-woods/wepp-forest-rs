"""Install a contact-level exchange in the preceding W06 scratch laboratory."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "20261222_mineral_fate"
sys.path.insert(0, str(OLD))
from assemble import assemble, compile_lab, replace


def build(lab):
    compile_lab(lab)
    assemble(lab)
    src = lab / "src/continuous"
    for name in ["release.rs", "controls.rs"]:
        shutil.copy(HERE / name, src)
    # Route the actual W06 operands to a single additional debit before
    # adding fresh detachment. All baseline passes have no surface.
    path = src / "mod.rs"
    text = replace(
        path.read_text(),
        "fn cell(\n        &self,",
        "fn cell(\n        &self, surface: Option<ReleaseContact<'_>>,",
    )
    text = replace(
        text,
        ".cell(\n                    Contact",
        ".cell(None,\n                    Contact",
    )
    before = "let detached = self.particles.map(|p| p.frac * rill);"
    text = replace(
        text,
        before,
        """let rill = if let Some(s)=surface {
        let potential=s.kr * (tau-self.critical).max(0.) * wetted * dt;
        s.exchange(stock,capacity,shares,potential,rill,self.particles.map(|p|p.frac))
    } else {rill};
    """
        + before,
    )
    path.write_text(text)
    path = src / "couple.rs"
    text = replace(
        path.read_text(),
        "fn react(&mut self,",
        "fn react(&mut self, surface:Option<ReleaseContact<'_>>,",
    )
    assert text.count("self.react(b,") == 5
    text = text.replace("self.react(b,", "self.react(None,b,")
    text = replace(text, ".cell(", ".cell(surface,")
    path.write_text(replace(text, "struct Bench {", "struct Bench { original_kr:f64,"))
    path = src / "pulse.rs"
    text = replace(
        path.read_text(),
        'if args[7] == "off"',
        'let original_kr=site.p.kr; if args[7] == "off"',
    )
    text = replace(text, "let b = Bench {", "let b = Bench { original_kr,")
    text = replace(
        text,
        'if args[8]=="local" {partition_control(&b);}',
        'if args[8]=="unit" {return controls();}',
    )
    text = replace(text, '"late" => 8.,', '"clear0"=>0., "late"|"clear8"=>8.,')
    text = replace(
        text,
        "inlet.load.insert(",
        'if id==0 || !test.starts_with("clear") {inlet.load.insert(',
    )
    text = replace(
        text,
        "                }\n                lab.begin(",
        "                }}\n                lab.begin(",
    )
    text = replace(
        text,
        "for tick in 1..=steps {",
        "if steps==0 { lab.sample(origin,phase,true); } for tick in 1..=steps {",
    )
    path.write_text(text)
    path = src / "fate.rs"
    text = path.read_text().split("// Manufactured material balance.")[0]
    text = replace(
        text,
        "Ponded,\n    Rewet,\n    Refill,",
        "Instant,\n    Finite,\n    Clipped,\n    Class,",
    )
    text = replace(
        text,
        "Rule::Ponded,\n                Rule::Rewet,\n                Rule::Refill,",
        "Rule::Instant, Rule::Finite, Rule::Class,",
    )
    text = replace(text, "dry: bool,\n        input:", "_dry: bool,\n        input:")
    text = replace(text, "let log = &w.log;", "self.released=0.; let log = &w.log;")
    text = replace(
        text,
        "temp.react(b, q, dt, a);",
        """let surface=match rule {
        Rule::Retain|Rule::Passive => None,
        _=> Some(ReleaseContact{rule, kr:b.original_kr,stock:&mut self.stranded,
               recovered:&mut x.from_surface,released:&mut self.released}),
        };
        temp.react(surface,b, q, dt, a);""",
    )
    text = (
        text[: text.index("// Set aside only prior stocks")]
        + text[text.index("self.suspension.mix(input);") :]
    )
    text = replace(
        text,
        "self.released = mass(&returned);\n        self.suspension.mix(&returned);",
        "",
    )
    text = replace(
        text, "series: Report,", "series: Report, release:Report, restart:Report,"
    )
    text = replace(
        text,
        "let files = Records {",
        """let files = Records {
        release:output("gross.csv","time,Passive,Retain,Instant,Finite,Class"),
        restart:output("restart.csv","rule,time_s,water_m3,contacts,release_kg,stranded_kg,mobile_kg"),""",
    )
    text = replace(
        text,
        "let f = &mut self.files.series;",
        """write!(self.files.release,"{t}").unwrap();
    for c in &self.cases {
        write!(self.files.release,",{}",mass(&c.flux.from_surface)).unwrap();
    }
    writeln!(self.files.release).unwrap();
    let f = &mut self.files.series;""",
    )
    anchor = "c.visit(i, b, w, pass, dry, t, phase, &mut self.files.trace);"
    text = replace(
        text,
        anchor,
        anchor
        + """
        if b.site.id==925 && i==1 && dry && w.mobile.sum()>0. && c.cells.len()==128 {
            let p=&c.cells[i];
            writeln!(self.files.restart,"{:?},{t},{},{},{},{},{}",c.rule,w.mobile.sum()*b.area,w.log.count,p.released,mass(&p.stranded),mass(&p.suspension)).unwrap();
        }""",
    )
    path.write_text(text + '\ninclude!("release.rs");\ninclude!("controls.rs");\n')
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline"], cwd=lab, check=True
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
