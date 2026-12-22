"""Archived S3 trial using the S2 water, solver and station checks."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_s2_wave1"))
from sweep import base, sub
from sweep import patch as s2_patch

PIN = "6a5106bd58ff6ad56d5b61c5a3f70da2f83430e7"


def patch(src):
    s2_patch(src)
    t = src / "erosion/timed.rs"
    # The water history for every OFE is available before sediment.
    f = src / "driver.rs"
    key = "        let mut timed_chain = erosion::timed::Chain::default();"
    sub(
        f,
        key,
        key + "\n        timed_chain.durations=erosion::timed::durations(&days);",
    )
    sub(
        t,
        "    bins: Ledger,",
        "    pub(crate) durations: [[usize;LANES.len()];24],\n    bins: Ledger,",
    )
    sub(
        t,
        "const INTERVALS: [usize; 5] = [30, 15, 10, 5, 1];",
        (HERE / "clock.rs").read_text(),
    )
    sub(t, "for dt in INTERVALS {", "for dt in 0..LANES.len() {")
    sub(t, "sweep(source,h,plane", "sweep(self.durations[h],source,h,plane")
    sub(t, "fn sweep(\n", "fn sweep(\n    durations:[usize;LANES.len()],\n")
    sub(
        t,
        "for dt in INTERVALS {",
        "for (lane,dt) in durations.into_iter().enumerate() {\n        let name=LANES[lane];",
    )
    for key in ["(dt, start)", "(dt, start + dt)"]:
        s = t.read_text()
        assert key in s
        t.write_text(s.replace(key, key.replace("dt,", "lane,")))
    for key in ["BINS", "MASS", "TAIL", "ACCEPT"]:
        sub(t, key + " {} {} {dt}", key + " {name} {} {} {dt}")
    sub(t, "S2 {source:?} dt=", "S3 {name} {source:?} dt=")
    # Log the pulse inputs and station totals on all active intervals in the
    # S2 diagnostic hour. The time choice never sees this identity.
    sub(
        t,
        "                let (_,mass)=solve(",
        """                if source==(2,2686) && h==0 {
                    eprintln!("PULSE {name} {dt} {start} {accepted} {face} {load}");
                }
                let (_,mass)=solve(""",
    )
    sub(
        t,
        "                det = boundary.det;",
        """                if source==(2,2686) && h==0 {
                    eprintln!("PULSE_END {} {} {}",boundary.det,boundary.dep,mass*plane.fwidth);
                }
                det = boundary.det;""",
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1]).resolve()
    base.PIN = PIN
    base.patch = patch
    base.build(root)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda i: base.run(root, i), base.IDS))
        if not all(results):
            raise SystemExit("Incomplete S3 replay")
