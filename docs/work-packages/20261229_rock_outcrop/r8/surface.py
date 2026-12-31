"""Check wet foliage, snow and no soil on the R6 null profile in a leap year."""

import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq


def check(exe, verify, folder):
    package = Path(__file__).resolve().parent.parent
    root = package.parents[2]
    folder.mkdir()
    for name in ("p4.man", "p4.cli", "p4.slp", "pmetpara.txt"):
        (folder / name).symlink_to(
            root / "diagnostics/hillslopes/disturbed/p4-one-year" / name
        )
    template = (root / "examples/run-files/p1.run.toml").read_text()
    deck = (
        template.replace("runfile-v1", "runfile-v2")
        .replace("../delicate-game/", "")
        .replace("p1.", "p4.")
        .replace("p4.sol", "rock.yaml")
    )
    (folder / "rock.toml").write_text(deck)
    header, rows = (package / "r6/boundary.soil.yaml").read_text().split("ofes:")
    (folder / "rock.yaml").write_text(
        header + "ofes:\n- source_key: " + rows.split("- source_key: ")[-1]
    )
    dest = folder / "out"
    subprocess.run([exe, "hillslopes", dest, folder / "rock.toml"], check=True)
    decoded = subprocess.check_output([verify, "1", dest / "H1.hbp"], text=True).split(
        ","
    )
    assert (
        int(decoded[1]) == 366
        and float(decoded[4]) > 0
        and all(float(x) == 0 for x in decoded[5:])
    )
    day = pq.read_table(dest / "interchange/H.wat.parquet").to_pandas()
    assert len(day) == 366
    for name in [
        "ProfileDepth",
        "SoilWaterTotal",
        "ProfilePorosityCap",
        "ProfileFCStore",
        "ProfileWPStore",
        "Dp",
        "latqcc",
        "frozwt",
    ]:
        assert (day[name] == 0).all(), name
    for name in ["Snow-Water", "Ep", "InterceptionStorage", "Q"]:
        assert day[name].max() > 0, name
    print(decoded, day[["Ep", "InterceptionStorage", "Snow-Water"]].max())


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
