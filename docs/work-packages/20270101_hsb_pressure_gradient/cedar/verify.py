"""Independent verification of Cedar Creek HSB evidence tables and HTML report."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def main() -> None:
    required = [
        "closure.csv",
        "fit.csv",
        "uncertainty.csv",
        "budget.csv",
        "cycle.csv",
        "dry.csv",
        "events.csv",
        "floods.csv",
        "storm_windows.csv",
        "hills.csv",
        "daily.csv",
        "cedar-hsb.html",
    ]
    for name in required:
        p = HERE / name
        assert p.exists() and p.stat().st_size > 0, f"missing {p}"

    # 1. Closure & parity
    cl = pd.read_csv(HERE / "closure.csv").set_index("model")
    assert set(cl.index) == {"d6", "hsb"}
    for m in ("d6", "hsb"):
        assert int(cl.at[m, "hills"]) == 864
        assert int(cl.at[m, "ofes"]) == 1904
        assert int(cl.at[m, "days"]) == 8766
        assert abs(cl.at[m, "area_m2"] - 19_258_143.32) < 0.01
        assert cl.at[m, "max_balance_m3"] < 1e-9
        assert cl.at[m, "max_soil_peak_m3"] < 1e-9
        assert cl.at[m, "max_hill_gw_m3"] < 1e-3
        assert abs(cl.at[m, "sum_solver_m3"]) < 15.0

    # 2. Fit table consistency & D6 vs D7b parity
    fit = pd.read_csv(HERE / "fit.csv")
    prim = fit.query("period == '1982–2003' and mask == 'all' and step == 'daily'").set_index("model")
    assert len(prim) == 5
    assert abs(prim.at["d6", "nse"] - prim.at["d7b_map", "nse"]) < 5e-4
    assert abs(prim.at["d6", "kge"] - prim.at["d7b_map", "kge"]) < 5e-4
    assert abs(prim.at["d6", "bias_pct"] - prim.at["d7b_map", "bias_pct"]) < 1e-2

    # 3. Events & 23 autumn floods
    ev = pd.read_csv(HERE / "events.csv")
    assert len(ev[ev.model == "hsb"]) == 100
    a_d6 = ev[(ev.model == "d6") & (ev.is_autumn == 1)].set_index("date")
    a_hsb = ev[(ev.model == "hsb") & (ev.is_autumn == 1)].set_index("date")
    assert len(a_d6) == 23 and len(a_hsb) == 23
    assert (a_hsb["best"] < a_d6["best"]).all(), "expected all 23 autumn peaks lower under HSB"
    assert (a_hsb["opening_soil"] < a_d6["opening_soil"]).all(), "expected all 23 autumn storms drier opening"

    win = pd.read_csv(HERE / "storm_windows.csv")
    assert len(win) == 23 * 15
    assert win["event"].nunique() == 23

    # 4. Hills spatial table
    hills = pd.read_csv(HERE / "hills.csv")
    assert len(hills) == 864 and hills["hill"].is_unique
    assert abs(hills["area"].sum() - 19_258_143.32) < 0.01

    # 5. HTML offline & embedded JSON parity check
    html = (HERE / "cedar-hsb.html").read_text(encoding="utf-8")
    assert '<meta name="wepp-study"' in html
    html_no_svgns = html.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in html_no_svgns and "https://" not in html_no_svgns, "external URL found in HTML"
    m = re.search(
        r'<script id="study-data" type="application/json">(.*?)</script>',
        html,
        re.DOTALL,
    )
    assert m, "embedded JSON payload not found"
    payload = json.loads(m.group(1).replace("<\\/", "</"))
    assert len(payload["hills"]) == 864
    assert len(payload["windows"]) == 23 * 15
    assert len(payload["events"]) == 500

    # Cross-check embedded Oct 1994 & Nov 1999 numbers against CSV
    for dt in ("1994-10-27", "1999-11-25"):
        e_json = next(x for x in payload["events"] if x["model"] == "hsb" and x["date"] == dt)
        np.testing.assert_allclose(e_json["best"], a_hsb.at[dt, "best"], rtol=1e-6)

    print("ALL CEDAR HSB VERIFICATION CHECKS PASSED.")
    print(f"  HTML size: {len(html):,} bytes (offline, zero external URLs)")
    print(f"  864/864 hills closed: max balance D6={cl.at['d6','max_balance_m3']:.3e}, HSB={cl.at['hsb','max_balance_m3']:.3e} m3")
    print(f"  Daily Joint (7,942 d): D6={prim.at['d6','joint']:.4f}, HSB={prim.at['hsb','joint']:.4f}")
    print(f"  23 Oct-Nov autumn peaks: all 23 lower under HSB (1994-10-27: {a_d6.at['1994-10-27','best']:.2f} -> {a_hsb.at['1994-10-27','best']:.2f} m3/s; 1999-11-25: {a_d6.at['1999-11-25','best']:.2f} -> {a_hsb.at['1999-11-25','best']:.2f} m3/s)")


if __name__ == "__main__":
    main()
