"""Build the two offline map layers from the station inventory, S12 geometry and USGS 3DEP."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, transform

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
FIX = REPO / "tests/fixtures"
CRS = "EPSG:32610"
# UTM metres. Cover CSS Lab to Rubicon, with space around the station labels.
EXTENT = (721500, 4317800, 757500, 4359800)
TILES = {
    "n39w121": "267e98836117538c19965279e0c95d2fec3978c9214ec26e0f726aaf956488cf",
    "n40w121": "9d423a7cecd4032c8a33d38164f2e5964251d6f8a856f9bafb2a34a51073096e",
}
SHAPES = {
    "bound": "f7a773ecc75be9d270869ef094a2c821e94cf0d1d3d9ae1ab7a976f1f7e50560",
    "subcatchments": "20e4bfafdc94f5db48c376a7cff9c472a45a0fbad3c0033fdfd851ffed4945c6",
    "outlet": "c5c01dea72f3266b1093699755363c5ae76b37ed0743e97107b9d0c9a1422858",
}


def verify(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Different source revision: {path}")


def point(lon, lat):
    x, y = transform("EPSG:4326", CRS, [lon], [lat])
    return {"lon": lon, "lat": lat, "x": round(x[0], 1), "y": round(y[0], 1)}


def geometry(project):
    def features(name):
        path = project / f"dem/wbt/{name}.geojson"
        verify(path, SHAPES[name])
        return json.loads(path.read_bytes())["features"]

    sites = pd.read_csv(
        HERE.parents[1] / "20261222_s8_blackwood/calibration/storm/sites.csv"
    )
    stations = {
        int(r.stationTriplet[:3]): point(r.longitude, r.latitude)
        for r in sites.itertuples()
    }
    provenance = FIX / "snotel_observed/observations/provenance/snotel_css_lab_ca.json"
    meta = json.loads(provenance.read_bytes())["raw_files"][1]
    source = Path(meta["path"])
    verify(source, meta["sha256"])
    (css,) = json.loads(source.read_bytes())
    stations[428] = point(css["longitude"], css["latitude"])
    hills = {
        r.wepp_id: point(r.centroid_lon, r.centroid_lat)
        for r in pd.read_csv(FIX / "blackwood_snow/hills.csv").itertuples()
        if r.wepp_id in (149, 195, 210, 417)
    }
    for row in pd.read_csv(HERE.parent / "snow/inventory.csv").itertuples():
        a, b = stations[row.site], hills[row.hill]
        lat, lon, y, x = np.radians([a["lat"], a["lon"], b["lat"], b["lon"]])
        h = (
            np.sin((lat - y) / 2) ** 2
            + np.cos(lat) * np.cos(y) * np.sin((lon - x) / 2) ** 2
        )
        np.testing.assert_allclose(12742 * np.arcsin(np.sqrt(h)), row.km, rtol=1e-9)

    # The S12 polygons follow a 30 m raster grid. Retain disconnected parts.
    def path(feature):
        geom = feature["geometry"]
        assert geom["type"] in ("Polygon", "MultiPolygon")
        parts = (
            geom["coordinates"]
            if geom["type"] == "MultiPolygon"
            else [geom["coordinates"]]
        )
        return "".join(
            "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in ring) + "Z"
            for part in parts
            for ring in part
        )

    (basin,) = features("bound")
    (outlet,) = features("outlet")
    for f in features("subcatchments"):
        hill = f["properties"]["WeppID"]
        if hill in hills:
            hills[hill]["path"] = hills[hill].get("path", "") + path(f)
    assert all("path" in p for p in hills.values())
    return {
        "extent": EXTENT,
        "stations": stations,
        "hills": hills,
        "boundary": path(basin),
        "outlet": outlet["geometry"]["coordinates"],
    }


def relief(tiles, dest):
    # A cartographic backdrop only. No model input uses this DEM.
    west, south, east, north = EXTENT
    cell = 30
    grid = rasterio.transform.from_origin(west, north, cell, cell)
    z = np.full(
        ((north - south) // cell, (east - west) // cell), np.nan, dtype="float32"
    )
    for key, digest in TILES.items():
        tile = tiles / f"{key}.tif"
        verify(tile, digest)
        with rasterio.open(tile) as src:
            reproject(
                rasterio.band(src, 1),
                z,
                dst_transform=grid,
                dst_crs=CRS,
                resampling=rasterio.enums.Resampling.bilinear,
                init_dest_nodata=False,
            )
    assert np.isfinite(z).all()
    # Northwest illumination, 45 degrees above the horizon. Elevation
    # tints grade from sage to sandstone. Tahoe is flat in the source DEM.
    dy, dx = np.gradient(z, cell)
    light = (1 + (dx + dy) / np.sqrt(2)) / np.sqrt(1 + dx**2 + dy**2)
    tint = np.clip((z - 1900) / 1050, 0, 1)[..., None]
    rgb = [194, 213, 193] + tint * [54, 17, 14] + (light[..., None] - 1) * 92
    lake = point(-120.08, 39.1)
    level = z[rasterio.transform.rowcol(grid, lake["x"], lake["y"])]
    rgb[z == level] = [157, 206, 223]
    with rasterio.open(
        dest,
        "w",
        driver="JPEG",
        height=z.shape[0],
        width=z.shape[1],
        count=3,
        dtype="uint8",
        quality=92,
    ) as out:
        out.write(np.clip(rgb, 0, 255).astype("uint8").transpose(2, 0, 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["project", "tiles", "dest"]:
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    args.dest.mkdir(exist_ok=True)
    (args.dest / "locations.json").write_text(
        json.dumps(geometry(args.project), indent=2) + "\n"
    )
    relief(args.tiles, args.dest / "relief.jpg")
