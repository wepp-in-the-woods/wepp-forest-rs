"""N3 small connected controls in scratch, for use with instrument.py."""

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from verify import BASE, HP, MODEL, compare, invoke, metrics, save


def stage(folder, forcing, mode, case):
    folder.mkdir()
    for name in ["p1.man", "p1.sol", "p1.slp", "pmetpara.txt"]:
        shutil.copy(Path("examples/delicate-game") / name, folder)
    for name in ["pw0.chn", "pw0.str", "pw0.slp", "chan.inp"]:
        shutil.copy(BASE / name, folder)
    for name in ["channel.man", "channel.sol"]:
        shutil.copy(Path("tests/fixtures/channel-runon") / name, folder)
    climate = (
        Path("tests/fixtures/climate-v3/site.cli.parquet")
        if forcing == "v3"
        else BASE / "p1.cli"
    )
    shutil.copy(climate, folder)
    hill = (BASE / "p1.run.toml").read_text()
    hill = hill.split("[inputs.snow]")[0] + "[outputs]" + hill.split("[outputs]")[1]
    hill = "distributed_hydrology=" + str(mode == "D").lower() + "\n" + hill
    ws = (
        (BASE / "pw0.run.toml")
        .read_text()
        .replace("../../tests/fixtures/channel-runon/", "")
    )
    for role, template in [("h", hill), ("w", ws)]:
        text = template.replace("../delicate-game/", "").replace("p1.cli", climate.name)
        if forcing == "v3":
            text = text.replace("years = 1", "years = 2")
        if case != "omitted":
            text += "\n[inputs.snow]\n"
            if case == "explicit":
                text += "snowpack_model='legacy_forest'\n"
            if case in ("pack", "both", "full"):
                text += MODEL + "\n"
            if case in ("hp", "both", "full"):
                text += HP + "\n"
            if case == "full":
                text += "albedo=0.50\nfresh_snow_density_kg_m3=100.0\ncompaction_rate_multiplier=1.0\nhp_phase_temperature_offset_c=0.0\n"
        (folder / (role + ".toml")).write_text(text)


def simulate(root, exe, threads=1):
    for role in "hw":
        invoke(exe, root, role, threads)


def audit(root, role, eps):
    lines = (root / (role + ".log")).read_text().splitlines()

    def rows(label, fields):
        values = [
            list(map(float, line.split(",")[1:]))
            for line in lines
            if line.startswith(label + ",")
        ]
        if values:
            return pd.DataFrame(values, columns=fields.split())
        return None

    a = rows("arrival", "year j hour p snow rain before omitted")
    h = rows("ledger", "after out melt freeze cold rain_heat heat excess temp")
    assert len(a) % 24 == 0 and not a.duplicated(["year", "j", "hour"]).any()
    assert np.allclose(a.snow + a.rain, a.p, rtol=eps, atol=0.0)
    z = {
        "dispatch": len(a) // 24,
        "arrivals": a.p.gt(0).sum(),
        "accepted_mm": 1000 * a.p.sum(),
        "snowfall_mm": 1000 * a.snow.sum(),
        "rain_mm": 1000 * a.rain.sum(),
        "trace_mm": 1000 * a.omitted.iloc[::24].sum(),
    }
    assert (h is not None) == any(case in root.name for case in ("-both-", "-pack-"))
    if h is not None:
        assert len(a) == len(h)
        np.testing.assert_array_equal(a.before, h.after.shift(fill_value=0))
        water = a.before + a.p - h.after - h.out
        ice = a.before + a.snow + h.freeze - h["melt"] - h.after
        fresh = (2.1 / 333.4) * a.snow * h.temp.clip(upper=0)
        heat = (
            fresh
            + a.rain
            + h.rain_heat
            + h.heat
            - h.excess
            - h.out
            + h.cold.diff().fillna(h.cold)
        )
        if root.name.startswith("v3-D-both-"):
            event = a.year.eq(2019) & a.j.eq(3)
            v = a[event].copy()
            for name in ["after", "out", "melt", "freeze", "cold", "temp"]:
                v[name] = h.loc[event, name]
            assert len(v) == 24
            save(root.parent, "january-" + role, v)
        scale = a.before + a.p
        assert (water.abs() <= 64 * eps * scale).all() and (
            ice.abs() <= 64 * eps * scale
        ).all()
        assert (
            heat.abs() <= 128 * eps * (scale + h.heat.abs() + h.rain_heat.abs())
        ).all()
        z.update(
            max_water_mm=1000 * water.abs().max(),
            max_ice_mm=1000 * ice.abs().max(),
            max_heat_mm=1000 * heat.abs().max(),
            sum_water_mm=water.sum() * 1000,
            sum_heat_mm=heat.sum() * 1000,
            melt_mm=h["melt"].sum() * 1000,
            freeze_mm=h.freeze.sum() * 1000,
        )
    return z, a.set_index(["year", "j", "hour"]).p


def outputs(root, name):
    return pd.read_parquet(root / "output" / "interchange" / (name + ".parquet"))


def pair(folder, parent, current, trace, forcing, mode):
    base = {}
    for case in ["omitted", "explicit", "hp", "pack", "both", "full"]:
        root = folder / f"{forcing}-{mode}-{case}"
        stage(root, forcing, mode, case)
        simulate(root, current)
        base[case] = root
        if case in ["omitted", "hp", "both"]:
            alt = root.with_name(root.name + "-repeat")
            stage(alt, forcing, mode, case)
            simulate(alt, current if case == "both" else parent, 3)
            compare(root, alt)
    compare(base["explicit"], base["omitted"])
    compare(base["both"], base["full"])
    # Reuse the original hill pass, changing only local channel physics.
    split = folder / f"{forcing}-{mode}-split"
    stage(split, forcing, mode, "both")
    (split / "output").mkdir()
    origin = base["hp"] / "output/H1.hbp"
    path = split / "output/H1.hbp"
    shutil.copy(origin, path)
    invoke(current, split, "w")
    assert origin.read_bytes() == path.read_bytes()
    # A changed hillslope pass must affect channel runon. Compare only
    # the locally generated snow and liquid fields across those passes.
    snow = ["P (mm)", "Snow Water (mm)", "RM (mm)"]
    local = outputs(split, "chnwb")[snow]
    pd.testing.assert_frame_equal(
        local, outputs(base["both"], "chnwb")[snow], check_exact=True
    )
    assert not local.equals(outputs(base["hp"], "chnwb")[snow])
    for flag in ["--snowpack-model", "--compaction-rate-multiplier"]:
        trial = subprocess.run(
            [current, "hillslopes", "rejected", "h.toml", flag, "1"],
            cwd=split,
            check=False,
            capture_output=True,
        )
        assert trial.returncode and not (split / "rejected").exists()
    arrivals = {}
    for case in ["omitted", "hp", "pack", "both"]:
        root = base[case]
        trial = root.with_name(root.name + "-audit")
        stage(trial, forcing, mode, case)
        simulate(trial, trace)
        compare(root, trial)
        outlet = outputs(root, "ebe_pw0")
        budget = pd.read_csv(root / "output/sediment_budget.csv")
        for role, source, p, swe, rm in [
            ("h", "H.wat", "P", "Snow-Water", "RM"),
            ("w", "chnwb", "P (mm)", "Snow Water (mm)", "RM (mm)"),
        ]:
            g = outputs(root, source)
            assert len(g) == (731 if forcing == "v3" else 365)
            eps = np.finfo("f8" if role == "h" and mode == "D" else "f4").eps
            sums, series = audit(trial, role, eps)
            arrivals[case, role] = series
            ref = arrivals["hp" if case in ("hp", "both") else "omitted", role]
            changes = series.subtract(ref, fill_value=0)
            yield {
                "forcing": forcing,
                "precision": mode,
                "case": case,
                "role": role,
                **metrics(g, p, swe, rm),
                **sums,
                "different_hours": changes.ne(0).sum(),
                "abs_change_mm": 1000 * changes.abs().sum(),
                "outlet_m3": outlet.runoff_volume.sum(),
                "outlet_peak_m3_s": outlet.peak_runoff.max(),
                "sediment_kg": budget.outlet_kg.sum(),
                "max_sediment_residual_kg": budget.residual_kg.abs().max(),
                "max_channel_water_residual_m3": budget.water_residual_m3.abs().max(),
            }


if __name__ == "__main__":
    folder, parent, current, trace = (Path(v).resolve() for v in sys.argv[1:])
    folder.mkdir(parents=True)
    results = []
    for forcing in ["daily", "v3"]:
        for mode in "DS":
            results.extend(pair(folder, parent, current, trace, forcing, mode))
            print(forcing, mode, flush=True)
    save(folder, "connected", results)
