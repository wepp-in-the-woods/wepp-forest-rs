"""Effect of averaging measured two-minute samples. No model calibration."""
import hashlib
from pathlib import Path
import sys

import pandas as pd

DIGESTS = {
    2017: "7f71b06fe7fc57d790a23af1165ba9a7933591755a391a8555d79ec74c222a46",
    2018: "80a087c2fe9b859899b9075f27e780bdc4926ce1da3c68e1399d85ec837e8bd2",
}


def compare(directory):
    for year, expected in DIGESTS.items():
        path = directory / f"data_{year}.csv"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
        data = pd.read_csv(path, sep=";")
        data.index = pd.DatetimeIndex(pd.to_datetime(data.iloc[:, :5]))
        assert data.index.to_series().diff().dropna().eq(pd.Timedelta(minutes=2)).all()
        rain, flow = data["P all [mm]"], data["discharge [m3/s]"]
        for day, q in flow.groupby(flow.index.date):
            p = rain.loc[q.index]
            if len(q) != 720 or q.isna().any() or p.isna().any() or p.sum() <= 0:
                continue
            mean = q.resample("10min").mean()
            yield dict(date=day, rain_mm=p.sum(), peak_2min=q.max(), at=q.idxmax().time(),
                       max_mean=mean.max(), start=mean.idxmax().time(),
                       loss_pct=100*(1-mean.max()/q.max()))


if __name__ == "__main__":
    result = pd.DataFrame(compare(Path(sys.argv[1])))
    print(result.loss_pct.describe())
    print(result.nlargest(3, "loss_pct").to_string(index=False))
    print(result.nlargest(2, "peak_2min").to_string(index=False))
