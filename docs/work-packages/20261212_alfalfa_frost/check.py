"""Compare the hourly balance ice output against the fine mesh on every day."""
from pathlib import Path
import sys

fine, stock = {}, {}
for line in Path(sys.argv[1]).read_text().splitlines():
    row = line.split()
    if row and row[0] in ("FINE", "STOCK"):
        target = fine if row[0] == "FINE" else stock
        key = tuple(map(int, row[1:4]))
        assert key not in target
        target[key] = list(map(float, row[4:]))

assert len(stock) == 1826 and stock.keys() == fine.keys()
bad = []
for key in sorted(stock):
    front, liquid, published, *layers = stock[key]
    ice = sum(fine[key])
    if abs(ice - published) <= 1e-8:
        continue
    bad.append(key)
    print(key, "reported ice, fine ice, expected total (mm)",
          published * 1000, ice * 1000, (liquid + ice) * 1000)
    if len(bad) == 1:
        recorded = [front]
        for i, amount in enumerate(fine[key]):
            recorded.extend(layers[6*i:6*i+6] + [amount])
        assert recorded == list(map(float, Path(__file__).with_name("stock.txt").read_text().split()))
if bad:
    raise SystemExit(f"{len(bad)} daily ice discrepancies")
