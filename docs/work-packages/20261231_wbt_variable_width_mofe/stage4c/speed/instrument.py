"""Instrument an isolated 393823976 archive. Preserve the solver and record accepted work."""

import sys
from pathlib import Path

f = Path(sys.argv[1]) / "src/continuous/driver.rs"
s = f.read_text()


def insert(before, body):
    global s
    assert s.count(before) == 1
    s = s.replace(before, body + before)


insert(
    "        let opening = distributed.then(|| {",
    "        let started = std::time::Instant::now();\n",
)
insert(
    "        let mut chain = erosion::HourlyChain::default();",
    "        let hydrology = started.elapsed().as_nanos();\n",
)
insert(
    "                    (state.rill_width_m, sediment, boundary) = timed_chain",
    "                    let routing = std::time::Instant::now();\n",
)
insert(
    "                } else if irs_active {\n                    (state.rill_width_m, sediment, boundary) = chain",
    """                    let ns = routing.elapsed().as_nanos();
                    let faces = history.steps.replay();
                    let mut records = 0;
                    let mut direct = 0;
                    let mut active = 0.;
                    for (face, _) in faces {
                        if face.depth > 0. {
                            direct += 1;
                            active += face.dt;
                        }
                        records += 1;
                    }
                    eprintln!("WORK {julian} {} {hydrology} {ns} {} {records} {} {direct} {active} {} {} {}",
                        index+1,history.water_steps,history.intake.len(),history.returns_m3.iter().sum::<f64>(),
                        history.intake.iter().map(|x|x.volume()).sum::<f64>(), flow.water.iter().sum::<f64>()*f64::from(local_area));
""",
)
f.write_text(s)
