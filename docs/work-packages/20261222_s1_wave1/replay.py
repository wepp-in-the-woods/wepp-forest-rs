"""Manual paired diagnostic on the eight S0 histories only."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_s0_water"))
import build as s0

sys.path.insert(0, str(HERE.parent / "20261222_profile"))
import timing
from scores import REFERENCE, products, read

PIN = "8d642d0a67fd63667f921659beccc3078d9c6b1b"
IDS = (1143, 485, 1641, 925, 1, 1617, 1660, 459)


def patch(src):
    s0.observe(src)
    s0.sub(
        src / "erosion.rs",
        "#[derive(Clone)]\npub struct Boundary",
        "#[derive(Clone,Debug,PartialEq)]\npub struct Boundary",
    )
    s0.sub(src / "hourly.rs", "    direct: Bins,", "    pub(super) direct: Bins,")
    e = src / "erosion.rs"
    s0.sub(
        e,
        "    let result = compute_direct_wave1_continuity_quantum(",
        "    let result = length_control(",
    )
    with e.open("a") as out:
        out.write("\n" + (HERE / "length.rs").read_text())
    t = src / "erosion/timed.rs"
    s0.sub(
        t,
        "    transit: Vec<Crossing>,",
        "    s1_pending: Link,\n    transit: Vec<Crossing>,",
    )
    s0.sub(
        t,
        "            transit: Vec::new(),",
        "            s1_pending: Link::default(),\n            transit: Vec::new(),",
    )
    s0.sub(
        t,
        "    departing: Vec<Crossing>,",
        "    s1: [Link;25],\n    departing: Vec<Crossing>,",
    )
    s0.sub(
        t,
        "        let mut mixed_gross =",
        """        assert!(history.furrow.is_empty());
        let mut incoming=std::mem::take(&mut self.s1);
        let mut carry=std::mem::replace(&mut state.s1_pending,std::mem::take(&mut incoming[24]));
        let first_hour=std::mem::take(&mut incoming[0]);
        carry.append(first_hour.direct,first_hour.returned,first_hour.kg,first_hour.boundary.as_deref());
        incoming[0]=carry;
        let mut mixed_gross =""",
    )
    s0.sub(
        t,
        "            let first = next;",
        "            let begin_hour=self.departing.len(); let mut transmitted=vec![false;cells];\n            let first = next;",
    )
    s0.sub(
        t,
        "                let direct = step.outlet_depth()",
        """                for (x,strip) in transmitted.iter_mut().zip(step.strips) {
                    *x |= strip.out>0.;
                }
                let direct = step.outlet_depth()""",
    )
    s0.sub(
        t,
        "            let returned = history.returns_m3[h];",
        """            let returned = history.returns_m3[h];
            shadow(source,h,&transmitted,plane,soil,ini,day,flow,prior.0,*top_width,
                std::mem::take(&mut incoming[h]),&due[first..next],&self.departing[begin_hour..],
                returned,&mut self.s1,&hour,opening,state.class_stock().0)?;""",
    )
    with t.open("a") as out:
        out.write("\n" + (HERE / "hour.rs").read_text())


def build(root):
    dst = root / "tree"
    dst.mkdir(parents=True)
    with subprocess.Popen(
        [
            "git",
            "archive",
            PIN,
            "Cargo.lock",
            "Cargo.toml",
            "src",
            "third_party",
            "docs",
            "tests",
            "examples",
        ],
        stdout=subprocess.PIPE,
    ) as git:
        subprocess.run(["tar", "-xC", dst], stdin=git.stdout, check=True)
        if git.wait():
            raise RuntimeError("git archive failed")
    patch(dst / "src/continuous")
    shutil.copytree("target/release", dst / "target/release")
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline", "-j", "8"],
        cwd=dst,
        check=True,
    )
    shutil.copy2(dst / "target/release/wepp-forest-rs", root / "model")


def run(root, i):
    dest = root / str(i)
    result = timing.run(root, dest, i, "distributed", True)
    print(i, result, flush=True)
    if not result[-1]:
        return False
    expected = {
        r["path"]: r["sha256"]
        for r in read(REFERENCE / "products.csv")
        if int(r["id"]) == i
    }
    assert products(dest) == expected, i
    return True


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    if not __debug__:
        raise SystemExit("Run S1 with assertions enabled")
    build(root)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda i: run(root, i), IDS))
        if not all(results):
            raise SystemExit("Incomplete S1 replay")
