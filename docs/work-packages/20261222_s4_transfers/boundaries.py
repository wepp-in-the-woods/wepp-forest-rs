"""Compile the scratch clock and the actual blend method at their boundaries."""

import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
code = (root / "tree/third_party/openwepp/erosion/erosion_enrichment.rs").read_text()
clock = Path(__file__).with_name("clock.rs").read_text()
test = clock[clock.index("type Minutes") : clock.index("pub(crate) fn prepare")]
test += code[
    code.index("const ENRICH_BLEND_LDTOP_MIN") : code.index("/// Legacy SSA constants")
].replace("pub(super) static", "static")
test += """
#[derive(Clone,Copy)]
struct Particle {frac:f64}
struct Wave1EnrichmentInputs {classes:[Particle;5],fidel:[f64;5]}
struct State {lddend:f64,xdetst:f64,frcflw:[f64;5]}
impl State {
"""
test += code[code.index("    fn blend(") : code.index("    /// One deposition-region")]
test += """
}
#[test]
fn composition() {
    // Half incoming class 1, half newly detached class 2, no sink.
    let mut local=[Particle{frac:0.};5];
    local[1].frac=1.;
    let inputs=Wave1EnrichmentInputs{classes:local,fidel:[0.;5]};
    let x=ENRICH_BLEND_LDTOP_MIN;
    for load in [0.,x.next_down(),x,x.next_up()] {
        for trace in [false,true] {
            TRACK.set(trace);
            let incoming=[1.,0.,0.,0.,0.];
            let mut state=State{lddend:load/2.,xdetst:0.,frcflw:incoming};
            state.blend(&inputs,1.,load,0.);
            if load==0. || (!trace && load<=x) {
                assert_eq!(state.frcflw,incoming);
            } else {
                assert_eq!(state.frcflw.map(|x|x*load),[load/2.,load/2.,0.,0.,0.]);
            }
        }
    }
}
#[test]
fn hour() {
    for length in [59,60,61] {
        let mut water=[[0.;3];180];
        water[30..30+length].fill([1.,0.,0.]);
        for h in 0..2 {
            assert_eq!(schedule(&[&water],h),[5,if length<60 {1} else {5}]);
        }
    }
    // No future day is assumed available. Keep visible short tails.
    for start in [0,174] {
        let mut water=[[0.;3];180];
        water[start..start+6].fill([f64::from_bits(1),0.,0.]);
        assert_eq!(schedule(&[&water],start/60),[5,1]);
    }
}
"""
src = root / "boundaries.rs"
src.write_text(test)
exe = root / "boundaries"
subprocess.run(["rustc", "--edition", "2024", "--test", src, "-o", exe], check=True)
subprocess.run([exe], check=True)
