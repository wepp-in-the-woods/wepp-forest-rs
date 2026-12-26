"""Optional refresh of the independent SSURGO checks. Keep the dated CSV for replay."""

import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
endpoint = "https://SDMDataAccess.nrcs.usda.gov/Tabular/post.rest"
inputs = pd.read_csv(HERE.parent / "conductivity/inputs.csv")
keys = sorted({int(x.split("-")[0]) for x in inputs.mapping})
query = f"""
select c.mukey,c.cokey,c.compname,h.chkey,h.hzname,h.hzdept_r,h.hzdepb_r,
h.dbthirdbar_r,h.fraggt10_r,h.frag3to10_r,h.sieveno10_r,h.wthirdbar_r,h.wfifteenbar_r,h.wsatiated_l,h.wsatiated_r,h.wsatiated_h,
f.fragvol_r,f.fragkind,f.fragsize_r,f.chfragskey
from component c inner join chorizon h on c.cokey=h.cokey
left join chfrags f on h.chkey=f.chkey
where c.mukey in ({",".join(str(i) for i in keys)})
order by c.mukey,c.cokey,h.chkey,f.chfragskey
"""
data = json.dumps({"query": query, "format": "JSON+COLUMNNAME"}).encode()
request = urllib.request.Request(endpoint, data, {"Content-Type": "application/json"})
with urllib.request.urlopen(request, timeout=60) as response:
    header, *rows = json.load(response)["Table"]
print(len(rows))
df = pd.DataFrame(rows, columns=header)
assert set(df.mukey.astype(int)) == set(keys)
df.to_csv(Path(sys.argv[1]) / "survey.csv", index=False)
