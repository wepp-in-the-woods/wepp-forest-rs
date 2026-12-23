"""Repeat S0 on a pinned S7 tree. Apply the same private water projection."""

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S0 = HERE.parent / "20261222_s0_water"
sys.path.insert(0, str(S0))
import build
import isolate
from build import cut, sub

prior = isolate.isolate


def water(src):
    # Minute depths only feed Wave-1. Retain S0's separate peak grid.
    cut(
        src / "hourly.rs",
        "            minute: if matches!",
        "            area_m2: area,",
    )
    cut(
        src / "driver.rs",
        "        if DISTRIBUTED {\n            timed_chain.prepare",
        "        let mut profile_length",
    )
    if sys.argv[2] != "ref" and sys.argv[4:] != ["initial"]:
        # The initial projection left an empty Vec and three tests for
        # recording erosion. Fully remove that observer from water-only
        # builds, restoring the original S0 hydraulic loop and history.
        hourly = src / "hourly.rs"
        sub(hourly, "    pub minute: Vec<Minute>,\n", "")
        cut(
            hourly,
            "                        if !history.minute.is_empty()",
            "                        partition.direct[h] +=",
        )
        cut(
            hourly,
            "                if water > 0. && !history.minute.is_empty()",
            "                partition.rain[h] +=",
        )
        cut(
            hourly,
            "            if net > 0. && !history.minute.is_empty()",
            "            partition.rain[h] +=",
        )
        # Both callers are unreachable in the isolated build.
        sub(src / "erosion/timed.rs", "&history.minute[h * 60..(h + 1) * 60]", "&[]")
        sub(
            src / "erosion/timed/distributed.rs",
            "|x| x.minute.as_slice()",
            "|_| &[][..]",
        )
    prior(src)
    sub(
        src / "erosion/timed.rs",
        "Boundary {\n            slopes,",
        "Boundary {\n            composition:None,\n            slopes,",
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "verify":
        sys.path.insert(0, str(HERE.parent / "20261222_profile"))
        import scores

        scores.REFERENCE = HERE.parent / "20261222_s5_coupled"
        runpy.run_path(str(S0 / "verify.py"), run_name="__main__")
    elif sys.argv[2] == "mask":
        from replay import IDS, timing

        (root / "mask").mkdir()
        for i in IDS:
            log = root / "ref/check" / str(i) / "log"
            bits = bytearray(
                int(line.split()[1])
                for line in log.open()
                if line.startswith("VISIBLE ")
            )
            assert len(bits) == sum(
                1 for line in log.open() if line.startswith("WATER ")
            )
            (root / "mask" / str(i)).write_bytes(bits)
            print(i, timing.digest(root / "mask" / str(i)), sum(bits))
    else:
        isolate.isolate = water
        observe = build.observe

        def trace(src):
            observe(src)
            if sys.argv[2] == "ref":
                sub(
                    src / "erosion/timed.rs",
                    "        if peak_shear == 0.",
                    """        eprintln!("VISIBLE {}",u8::from(det+dep+kg!=0.));
        if peak_shear == 0.""",
                )

        build.observe = trace
        build.build(root, sys.argv[2], sys.argv[3])
