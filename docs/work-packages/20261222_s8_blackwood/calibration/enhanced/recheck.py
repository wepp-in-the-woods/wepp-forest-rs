"""After trace.py, change power evaluation only on the failed station trial."""

import sys
from pathlib import Path

src = Path(sys.argv[1]) / "third_party/openwepp/erosion/erosion_continuity.rs"
s = src.read_text()
a = s.index("                for level in 0..=MAX_HALVINGS+3")
b = s.index("                return Err(error)", a)
s = (
    s[:a]
    + """                EXACT_INCREMENT.set(true);
                eprintln!("RETRY {error}");
                let answer = station_trial(inputs,true,true,1);
                for level in [1, 4, 8] {
                    let _=station_trial(inputs,true,true,1<<level);
                }
                EXACT_INCREMENT.set(false);
                return answer;
"""
    + s[b + len("                return Err(error)") :]
)
s = s.replace(
    "if grid.load.len()>=25601 {",
    "if EXACT_INCREMENT.get() || grid.load.len()>=25601 {",
)
s = s.replace(
    "    // E.4: initialize",
    """    if EXACT_INCREMENT.get() {eprintln!("DRIVERS {drivers:?} qout={qout:e}");}
    // E.4: initialize""",
    1,
)
s = s.replace(
    "        + cdep * ratio.powf(expon)",
    """        + cdep * if EXACT_INCREMENT.get() {
            assert!(expon==1.0+phi && x>=xu && (x+qostar).abs()>1.0);
            (expon*((xu-x)/(x+qostar)).ln_1p()).exp()
        } else {ratio.powf(expon)}""",
    1,
)
assert "EXACT_INCREMENT.get() {" in s
src.write_text(
    s
    + """
thread_local! {static EXACT_INCREMENT:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}
"""
)

if "regroup" in sys.argv[2:]:
    s = src.read_text()
    a = s.index("    if qostar + xu != 0.0 {", s.index("pub fn wave1_depc("))
    s = (
        s[:a]
        + """    if EXACT_INCREMENT.get(){
        return du - particular(a,b,phi,theta,ktrato,qostar,xu);
    }
"""
        + s[a:]
    )
    a = s.index("    (tmpvr1 * phi * (x + qostar)", s.index("pub fn wave1_depeqs("))
    b = s.index("\n}", a)
    s = (
        s[:a]
        + """    if EXACT_INCREMENT.get() {
        assert!(expon==1.0+phi && x>=xu && (x+qostar).abs()>1.0);
        let power=expon*((xu-x)/(x+qostar)).ln_1p();
        return (particular(a,b,phi,theta,ktrato,qostar,xu)+cdep)
            + tmpvr1 * phi/(2.+phi)*(x-xu) + cdep*power.exp_m1();
    }
    (tmpvr1 * phi * (x + qostar) / (2.0 + phi))
        + (phi / (1.0 + phi)) * (b * ktrato - theta - (tmpvr1 * qostar))
        + cdep * ratio.powf(expon)
}
fn particular(a:f64,b:f64,phi:f64,theta:f64,k:f64,q:f64,x:f64)->f64{
    phi/(1.+phi)*(b*k-theta)+2.*a*k*phi/(2.+phi)*(x-q/(1.+phi))"""
        + s[b:]
    )
    src.write_text(s)
