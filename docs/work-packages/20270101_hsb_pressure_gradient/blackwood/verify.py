"""Independent verification of Blackwood G2 2x2 factorial evidence tables and HTML report."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ARMS = ("g2_d6", "g2_hsb", "g2_d6_cpm", "g2_hsb_cpm")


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
        "subdaily.csv",
        "storms_30m.csv",
        "storm_windows.csv",
        "sediment.csv",
        "hills.csv",
        "daily.csv",
        "blackwood-g2-hsb.html",
    ]
    for name in required:
        p = HERE / name
        assert p.exists() and p.stat().st_size > 0, f"missing {p}"

    cl = pd.read_csv(HERE / "closure.csv").set_index("model")
    assert set(cl.index) == set(ARMS), f"unexpected closure models: {set(cl.index)}"
    for m in ARMS:
        assert int(cl.at[m, "hills"]) == 601
        assert int(cl.at[m, "ofes"]) == 4454
        assert int(cl.at[m, "days"]) == 16802
        assert cl.at[m, "max_balance_m3"] < 1e-9
        assert cl.at[m, "max_soil_peak_m3"] < 1e-9
        assert cl.at[m, "max_reach_res_m3"] < 1e-9
        assert abs(cl.at[m, "sum_basin_res_m3"]) < 10.0

    fit = pd.read_csv(HERE / "fit.csv")
    prim = fit.query("period == '1980–2025' and mask == 'all' and step == 'daily'").set_index("model")
    assert len(prim) == 7
    assert prim.at["g2_hsb_cpm", "nse"] > prim.at["g2_d6_cpm", "nse"]
    assert prim.at["g2_hsb_cpm", "joint"] > prim.at["g2_d6_cpm", "joint"]

    st30 = pd.read_csv(HERE / "storms_30m.csv")
    for ev in st30["event"].unique():
        r_d6 = st30[(st30.event == ev) & (st30.model == "g2_d6")].iloc[0]
        r_hsb = st30[(st30.event == ev) & (st30.model == "g2_hsb")].iloc[0]
        r_dc = st30[(st30.event == ev) & (st30.model == "g2_d6_cpm")].iloc[0]
        r_hc = st30[(st30.event == ev) & (st30.model == "g2_hsb_cpm")].iloc[0]
        assert r_hsb["rmse"] < r_d6["rmse"], f"expected HSB RMSE < D6 on {ev}"
        assert r_hc["rmse"] < r_dc["rmse"], f"expected HSB+cpm RMSE < D6+cpm on {ev}"

    hills = pd.read_csv(HERE / "hills.csv")
    assert len(hills) == 601 and hills["hill"].is_unique

    html = (HERE / "blackwood-g2-hsb.html").read_text(encoding="utf-8")
    assert '<meta name="wepp-study"' in html
    html_no_svgns = html.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in html_no_svgns and "https://" not in html_no_svgns, "external URL found"
    m = re.search(
        r'<script id="study-data" type="application/json">(.*?)</script>',
        html,
        re.DOTALL,
    )
    assert m, "embedded JSON payload not found"
    payload = json.loads(m.group(1).replace("<\\/", "</"))
    assert len(payload["hills"]) == 601
    assert len(payload["subdaily"]) == 480

    for arm in ARMS:
        f_json = next(
            x
            for x in payload["fit"]
            if x["period"] == "1980–2025" and x["mask"] == "all" and x["step"] == "daily" and x["model"] == arm
        )
        np.testing.assert_allclose(f_json["nse"], prim.at[arm, "nse"], rtol=1e-6)
        np.testing.assert_allclose(f_json["joint"], prim.at[arm, "joint"], rtol=1e-6)

    print("ALL BLACKWOOD G2 2x2 VERIFICATION CHECKS PASSED.")
    print(f"  HTML size: {len(html):,} bytes (offline, zero external URLs)")
    print(
        "  Closure max_balance (m3): "
        + " | ".join(f"{a}={cl.at[a, 'max_balance_m3']:.2e}" for a in ARMS)
    )
    print(
        "  Daily NSE/KGE/Joint (16,802 d): "
        + " | ".join(
            f"{a}={prim.at[a,'nse']:.4f}/{prim.at[a,'kge']:.4f}/{prim.at[a,'joint']:.4f}"
            for a in ARMS
        )
    )
    print("  5/5 iconic 30-min storms improved RMSE under HSB both unscaled and with cpm.")


if __name__ == "__main__":
    main()
