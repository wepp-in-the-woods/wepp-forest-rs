"""Repeat the inherited D25 treatment with the 45 available PRISM years."""

import sys
from pathlib import Path
import pandas as pd
from prepare import digest, CAL
from cases import N5, case_path


def stage(w):
    ref = case_path(w, "D25") / "runs"
    home = case_path(w, "Q25")
    root = w / "weather/h4"
    inputs = home / "runs"
    inputs.mkdir(parents=True)
    (home / "output").mkdir()
    manifest = pd.read_csv(root / "manifest.csv").set_index("file")
    assert manifest.index.is_unique and len(manifest) == 602
    for src in sorted(ref.iterdir()):
        out = inputs / src.name
        if src.suffix == ".cli":
            climate = root / "climate" / (src.name + ".parquet")
            assert digest(climate) == manifest.at[climate.name, "sha256"]
            (inputs / climate.name).symlink_to(climate)
        elif src.suffix == ".toml":
            text = src.read_text()
            assert text.count("years = 46") == text.count('.cli"') == 1
            out.write_text(
                text.replace("years = 46", "years = 45").replace(
                    '.cli"', '.cli.parquet"'
                )
            )
        else:
            out.symlink_to(src)


def account(w):
    # Reuse the N5 independent account with the shorter calendar and same flight dates.
    sys.path.insert(0, str(N5))
    import hills
    import account
    from stocks import DATES

    home = case_path(w, "Q25")
    hills.INDEX = CAL.get_indexer(DATES)
    assert (hills.INDEX >= 0).all()
    hills.calendar = account.calendar = lambda _: CAL
    import inspect

    read = inspect.getsource(hills.read)
    assert read.count(" - 1980]") == 1
    exec(read.replace(" - 1980]", " - 1981]"), hills.__dict__)
    hills.aggregate(home, 4)
    account.connected(home)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    {"stage": stage, "account": account}[sys.argv[2]](w)
