"""Independent verification of Cedar Creek 2x2 evidence tables and HTML report."""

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

    cl = pd.read_csv(HERE / "closure.csv").set_index("model")
    assert set(cl.index) == {"d6", "hsb", "d6_cpm", "hsb_cpm"}
    for m in ("d6", "hsb", "d6_cpm", "hsb_cpm"):
        assert int(cl.at[m, "hills"]) == 864
        assert int(cl.at[m, "ofes"]) == 1904
        assert int(cl.at[m, "days"]) == 8766
        assert abs(cl.at[m, "area_m2"] - 19_258_143.32) < 0.01
        assert cl.at[m, "max_balance_m3"] < 1e-9
        assert cl.at[m, "max_soil_peak_m3"] < 1e-9
        assert cl.at[m, "max_hill_gw_m3"] < 1e-3
    assert cl.at["d6_cpm", "porosity_cap_mm"] < 600.0
    assert cl.at["d6", "porosity_cap_mm"] > 1000.0

    fit = pd.read_csv(HERE / "fit.csv")
    prim = fit.query("period == '1982–2003' and mask == 'all' and step == 'daily'").set_index("model")
    assert abs(prim.at["d6", "nse"] - prim.at["d7b_map", "nse"]) < 5e-4
    assert prim.at["hsb_cpm", "joint"] > prim.at["d6_cpm", "joint"] > prim.at["d6", "joint"]

    unc = pd.read_csv(HERE / "uncertainty.csv")
    u_hc = unc[(unc.period == "1982–2003") & (unc.candidate == "hsb_cpm") & (unc.control == "d6_cpm")].iloc[0]
    assert u_hc["joint_lo"] > 0, "expected statistically significant positive HSB+cpm vs D6+cpm"

    html = (HERE / "cedar-hsb.html").read_text(encoding="utf-8")
    assert '<meta name="wepp-study"' in html
    html_no_svgns = html.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in html_no_svgns and "https://" not in html_no_svgns
    m = re.search(
        r'<script id="study-data" type="application/json">(.*?)</script>',
        html,
        re.DOTALL,
    )
    assert m
    payload = json.loads(m.group(1).replace("<\\/", "</"))
    assert len(payload["hills"]) == 864
    assert len(payload["windows"]) == 23 * 15

    print("ALL CEDAR 2x2 VERIFICATION CHECKS PASSED.")
    print(f"  HTML size: {len(html):,} bytes (offline)")
    print(f"  Daily Joint: d6={prim.at['d6','joint']:.4f}, hsb={prim.at['hsb','joint']:.4f}, d6_cpm={prim.at['d6_cpm','joint']:.4f}, hsb_cpm={prim.at['hsb_cpm','joint']:.4f}")
    print(f"  HSB+cpm - D6+cpm Joint delta: +{u_hc['joint_delta']:.4f} (95% CI [+{u_hc['joint_lo']:.4f}, +{u_hc['joint_hi']:.4f}])")


if __name__ == "__main__":
    main()
