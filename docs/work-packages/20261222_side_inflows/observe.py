"""Extend the three-reach scratch check to side admissions and suspended loads."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run import CASES, HERE

# isort: split
# run adds the confluence scripts to sys.path.

from probe import build, change
from replay import route

PIN = "3d9ab36bca3ca2392067d493521cb63f76a01a16"


def observe(root):
    check = root / "check.rs"
    shutil.copy(HERE.parent / "20261222_confluence/check.rs", check)
    anchor = "expected[k].hill = row[k + 1];"
    change(
        check,
        anchor,
        anchor
        + """
                    if reaches[m].hills[2] == 0 {
                        expected[k].side = row[k + 1];
                    }""",
    )
    # The side flag is a subset of first-pass hillslope load. Once the
    # sediment leaves this reach, it becomes a head input downstream.
    change(check, "v.valid()", "v.valid() && v.side == 0.")
    anchor = "        previous[m] ="
    change(
        check,
        anchor,
        """
        let side = m < 2 && reaches[m].hills[2] == 0;
        let ledger = &histories[m].day;
        let held = |a: Load| {
            assert_eq!(a.side, if side {a.hill} else {0.});
            [a.hill, a.channel, a.stored_hill, a.stored_channel, a.side]
        };
        let add = r[m].flux.exchange_m3.iter().map(|v| v.max(0.)).sum::<f64>();
        let loss = r[m].flux.exchange_m3.iter().map(|v| (-v).max(0.)).sum::<f64>();
        eprintln!("BANK {year} {j} {m} {} {add} {loss} {:?} {:?} {:?}",
            u8::from(side),
            ledger.each_ref().map(|v| v.incoming.side),
            ledger.each_ref().map(|v| held(v.suspended_start)),
            ledger.each_ref().map(|v| held(v.suspended_end)));
"""
        + anchor,
    )
    binary = build(root, pin=PIN, check=check)
    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                lambda case: route(root / case / "1143", binary, "probe", 8), CASES
            )
        )


if __name__ == "__main__":
    observe(Path(sys.argv[1]).resolve())
