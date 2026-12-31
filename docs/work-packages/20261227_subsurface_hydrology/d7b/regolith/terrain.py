"""Run REGOLITH with a scratch grid-reader type correction against matched terrain grids."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import rasterio


def nasd(z, flow, dx):
    # REGOLITH stores slopes and fluxes in single precision.
    gy, gx = np.gradient(z.astype(np.float32), dx)
    g2 = gx * gx + gy * gy
    factor = 1 - g2 / np.float32(np.tan(55 * np.float32(np.pi).item() / 180)) ** 2
    sec = np.sqrt(1 + g2)
    flow = flow.astype(np.float32)

    # Multiply before dividing to match source arithmetic at zero divergence.
    def transport(g):
        return np.divide(flow * g, factor, out=np.zeros_like(flow), where=factor != 0)

    t = np.abs(
        np.gradient(transport(gx), dx, axis=1) + np.gradient(transport(gy), dx, axis=0)
    )
    valid = (factor > 0) & (t > 0)
    h = 0.5 * sec * np.log(np.where(valid, t, 1) / (4 * sec))
    return np.where(valid, np.where(h < 0, 0.1, np.minimum(h, 5)), 0)


def terrain(r, root, name, topo, acc, offset):
    out = r / name
    out.mkdir(exist_ok=True)
    with rasterio.open(root / "dem/dem.tif") as f:
        tr = f.transform
        z = f.read(1, masked=True).astype(float).filled(np.nan)
        dx = tr.a
        assert dx == -tr.e and tr.b == tr.d == 0

    def read(path):
        with rasterio.open(root / path) as f:
            a = f.transform
            assert (
                f.shape == z.shape
                and a.a == dx
                and a.e == -dx
                and max(abs(tr.c - a.c), abs(tr.f - a.f)) < dx / 2
            )
            return f.read(1)

    ids = read("watershed/mofe.tif").astype(int)
    hills = read("dem/" + topo)
    flow = read("dem/" + acc).astype(float) - offset
    i, j = np.where(ids > 0)
    table = pq.read_table(
        root / "watershed/hillslopes.parquet", columns=["topaz_id", "wepp_id"]
    ).to_pydict()
    lookup = dict(zip(map(int, table["topaz_id"]), map(int, table["wepp_id"])))
    assert ids.max() < 100
    keys = np.array([lookup[int(t)] for t in hills[i, j]]) * 100 + ids[i, j]
    np.savez(out / "cells.npz", key=keys, y=i - i.min(), x=j - j.min())
    sl = np.s_[i.min() - 6 : i.max() + 7, j.min() - 6 : j.max() + 7]
    ij = i - sl[0].start, j - sl[1].start
    z = z[sl]
    flow = flow[sl]
    print(name, z.shape, np.nanmin(z), np.nanmax(z), flow.min(), flow.max(), flush=True)
    assert np.isfinite(z).all() and flow[ij].min() >= 0 and flow[ij].max() * dx**2 < 2e6
    gy, gx = np.gradient(z, dx)
    angle = np.degrees(np.arctan(np.hypot(gx, gy)))

    def second(axis):
        return (np.roll(z, 1, axis) + np.roll(z, -1, axis) - 2 * z) / dx**2

    curve = np.sign(
        2 * gx * gy * np.gradient(gx, dx, axis=0)
        - second(1) * gy**2
        - second(0) * gx**2
    )
    x, y = tr * (sl[1].start, sl[0].stop)
    header = f"ncols {z.shape[1]}\nnrows {z.shape[0]}\nxllcorner {x}\nyllcorner {y}\ncellsize {dx}\nNODATA_value -9999"
    for k, v in {
        "dem": z,
        "slope": angle,
        "flow": np.maximum(flow, 0),
        "curve": curve,
    }.items():
        np.savetxt(out / (k + ".asc"), v, fmt="%.12g", header=header, comments="")
    for model in ["CESD", "ESD", "NASD"]:
        deck = (
            (
                r
                / "usgs/examples"
                / ("rg_in" + ("NASD" if model == "NASD" else "CESD") + ".txt")
            )
            .read_text()
            .splitlines()
        )
        (out / model).mkdir(exist_ok=True)
        deck[1] = name
        deck[3] = model + ", .false."
        deck[16:31:2] = [
            "./dem.asc",
            "./slope.asc",
            "./flow.asc",
            "none",
            "./curve.asc" if model == "CESD" else "none",
            "none",
            "./" + model + "/",
            "probe",
        ]
        (out / "rg_in.txt").write_text("\n".join(deck) + "\n")
        if model == "CESD":
            # Record the stock executable separately. The overwrite can vary by compiler.
            (out / "parent").mkdir(exist_ok=True)
            (out / "rg_in.txt").write_text(
                ("\n".join(deck) + "\n").replace("./CESD/", "./parent/")
            )
            with (out / "parent.log").open("w") as log:
                subprocess.run(
                    [r / "original"],
                    cwd=out,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
            (out / "rg_in.txt").write_text("\n".join(deck) + "\n")
        for path in (out / model).glob("RG_*probe.asc"):
            path.unlink()
        with (out / (model + ".log")).open("w") as log:
            subprocess.run(
                [r / "usgs/src/regolith"],
                cwd=out,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        logtext = (out / (model + ".log")).read_text()
        assert "finished normally" in logtext
        assert float(logtext.split("chan_thresh, celsiz:")[1].split()[0]) == 2e6
        depth = np.loadtxt(next((out / model).glob("RG_*probe.asc")), skiprows=6)[ij]
        assert np.all(np.isfinite(depth) & (depth >= 0) & (depth <= 5))
        print(
            model,
            depth.mean(),
            np.percentile(depth, [0, 10, 50, 90, 100]),
            (depth == 0).mean(),
            flush=True,
        )
        if model != "NASD":
            a = angle[ij]
            k = 2 - 1.5 * (np.where(curve[ij] < 0, -1, 1) if model == "CESD" else 0)
            check = np.where(a > 55, 0, np.where(a < 0.1, 0.1, k * np.exp(-0.01 * a)))
            print("max err", abs(check - depth).max(), flush=True)
        else:
            check = nasd(z, np.maximum(flow, 0), dx)[ij]
            print("NASD error", abs(check - depth).max(), flush=True)
        np.testing.assert_allclose(check, depth, rtol=0, atol=5.1e-5)
        if model == "CESD":
            parent = np.loadtxt(out / "parent/RG_CESD_probe.asc", skiprows=6)[ij]
            print(
                "Original", parent.mean(), "changed", np.count_nonzero(parent != depth)
            )
        np.save(out / (model + ".npy"), 1000 * depth)


if __name__ == "__main__":
    r, c, b = map(Path, sys.argv[1:])
    terrain(r, c, "cedar", "topaz/SUBWTA.ARC", "topaz/UPAREA.ARC", 0)
    terrain(r, b, "blackwood", "wbt/subwta.tif", "wbt/floaccum.tif", 1)
