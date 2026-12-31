"""Build isolated fixtures from D5 sources in a new scratch directory."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OLD = BASE / "d5_spatial"


def replace(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


def block(s, a, b, new):
    assert s.count(a) == 1 and s.count(b) == 1
    return s[: s.index(a)] + new + s[s.index(b) :]


def main(work):
    dst = work / "src"
    dst.mkdir()
    for path in [
        HERE / "integral.rs",
        HERE / "stress.rs",
        BASE / "d4/loss.rs",
        BASE / "d5/link.rs",
        OLD / "face.rs",
    ]:
        shutil.copyfile(path, dst / path.name)

    def read(name):
        return (
            (OLD / name)
            .read_text()
            .replace("../d4/loss.rs", "loss.rs")
            .replace("../d5/link.rs", "link.rs")
        )

    def save(name, src):
        (dst / name).write_text(src)

    probe = block(
        read("probe.rs"),
        "            let kh = if method",
        "            let y = x +",
        """            let stencil=if method==1 && i>0 && i+1<n {[w[i-1],x,w[i+1]]}else{[x;3]};
            let law=BinLaw{dt,kv:0.,kh:1./dx,vertical:0.,horizontal:1./dx};
            let q=dx*law.integrated(stencil,incoming/dt/dx,f64::INFINITY).1;
""",
    )
    save("probe.rs", probe.replace("face.rs", "integral.rs"))
    bounds = read("bounds.rs").replace("for method in 0..3", "for method in 0..4")
    bounds = replace(
        bounds,
        "let next = losses(x, incoming, dt, 0., k, 0., 100.).1;",
        """let next = if method==3 {
        BinLaw{dt,kv:0.,kh:1.,vertical:0.,horizontal:100.}.integrated([left,x,right],incoming,f64::INFINITY).1
        }else{losses(x,incoming,dt,0.,k,0.,100.).1};""",
    )
    bounds = replace(
        bounds,
        "let end = x + incoming * dt - next;",
        "let k=if method==3{f64::NAN}else{k}; let end = x + incoming * dt - next;",
    )
    save("bounds.rs", 'include!("integral.rs");\n' + bounds)
    src = read("replay.rs").replace("face.rs", "integral.rs")
    src = replace(
        src, "let mut slopes = vec![[0.; Z]; n];", "let mut starting=state.clone();"
    )
    src = block(
        src,
        "            // All reconstructed",
        "            let mut arriving",
        """            starting.copy_from_slice(&state);
""",
    )
    src = replace(src, "let kh = slopes[i];", "let kh = f[4];")
    src = block(
        src,
        "                    let (q, r) = losses(",
        "                    let change = (supply",
        """                    let same=|j:usize|(1..=6).all(|a|f[a][z]==rows[j][a][z]);
                    let signed=|j:usize|starting[j][z]-guard[z];
                    let stencil=if method==1 && i>0 && i+1<n && same(i-1) && same(i+1) {
                        [signed(i-1),signed(i),signed(i+1)]
                    }else{[signed(i);3]};
                    let law=BinLaw{dt,kv:if (1..=3).contains(&mode){kv[z]}else{0.},kh:kh[z],vertical:caps[z],horizontal:h[z]};
                    let (q,r)=law.integrated(stencil,supply[z]+down/dt,room[z]-s[z]);
""",
    )
    save("replay.rs", src)
    save("contacts.rs", read("contacts.rs"))
    for name in ["contacts", "bounds", "stress", "probe", "replay"]:
        args = ["--crate-type", "cdylib"] if name == "replay" else []
        output = work / (name + ".so" if args else name)
        subprocess.run(
            [
                "rustc",
                "--edition",
                "2024",
                "-O",
                *args,
                dst / (name + ".rs"),
                "-o",
                output,
            ],
            check=True,
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
