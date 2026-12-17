"""Compare paired conditional simulations with the measured bottom loads."""
import csv
from pathlib import Path
import statistics as stats
import sys


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def scores(root):
    events = read(root/"events.csv")
    models = {name: read(root/(name+".csv")) for name in ("parent", "revised")}
    keys = [i for i, r in enumerate(events) if r["crop"] == "CornSilage" and float(r["hours"]) <= 24]
    assert len(keys) == 283
    for data in models.values():
        assert [int(r["index"]) for r in data] == keys
    result = []
    for period, later in (("1998–2004", False), ("2005–2016", True)):
        sample = [(j,i) for j,i in enumerate(keys) if (int(events[i]["year"])>=2005) == later]
        for setting in ("portneuf", "baseline"):
            for name, data in models.items():
                obs = [float(events[i]["kg_m"]) for _, i in sample]
                pred = [float(data[j][setting]) for j, _ in sample]
                diffs = [y-x for x,y in zip(obs,pred,strict=True)]
                worst = max(range(len(diffs)),key=lambda i:abs(diffs[i]))
                e = events[sample[worst][1]]
                result.append(dict(period=period, parameters=setting, model=name, n=len(obs),
                                   mean_observed=stats.mean(obs), mean_modeled=stats.mean(pred),
                                   median_abs_error=stats.median(map(abs,diffs)),
                                   mean_bias=stats.mean(diffs), zero_count=pred.count(0.),
                                   worst_year=e["year"], worst_day=e["day"], worst_furrow=e["furrow"],
                                   worst_observed=obs[worst], worst_modeled=pred[worst]))
    return result


if __name__ == "__main__":
    data = scores(Path(sys.argv[1]))
    writer = csv.DictWriter(sys.stdout, data[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
