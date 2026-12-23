import gzip, json, base64
from pathlib import Path
import pandas as pd, numpy as np

o = Path("results")


def load(file):
    return pd.read_csv(o / (file + ".csv"), float_precision="round_trip")


def records(x):
    return json.loads(x.to_json(orient="records", double_precision=13))


def combined(name):
    return pd.concat([load(f"{name}_{m}").assign(mode=m) for m in "SD"])


fields = "opening direct down up back prelat debit overflow closing eligible".split()
traces = {}
for m in "SD":
    t = load(f"layers_{m}")
    for (rule, n, split), g in t.groupby(["rule", "n", "split"]):
        assert (
            len(g) == 480 * 6
            and (g.layer.to_numpy() == np.tile(np.arange(1, 7), 480)).all()
        )
        layers = records(g.iloc[:6][["dz", "capacity", "fc", "threshold"]] * 1000)
        data = g[fields].to_numpy(dtype=float)
        data[:, :-1] *= 1000
        traces[f"{m}/{rule}/{n}/{split}"] = [
            layers,
            base64.b64encode(
                gzip.compress(data.astype("<f4").tobytes(), compresslevel=3, mtime=0)
            ).decode(),
        ]
a = load("blackwood")
b = combined("matched")
summary = load("comparison")
payload = dict(
    fields=fields,
    traces=traces,
    summary=records(summary),
    real=records(a),
    matched=records(b[b.n.eq(1)]),
    timings=records(load("runtime")),
    perch=records(load("perch")),
)
s = (
    Path("code/view.html")
    .read_text()
    .replace("/*STUDY*/", json.dumps(payload, allow_nan=False, separators=(",", ":")))
)
Path("compare.html").write_text(s)
