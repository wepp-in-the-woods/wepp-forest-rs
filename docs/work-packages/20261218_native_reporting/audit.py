"""Independent reductions of original files. Optional pinned comparison uses scratch copies."""
import argparse
from hashlib import sha256
import math
from pathlib import Path
import sys
import tempfile

import duckdb
import numpy as np
import pyarrow.parquet as pq

parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--parent", type=Path)
parser.add_argument("--subset", type=Path)
parser.add_argument("--ids", nargs="+", type=int)
parser.add_argument("--gw", nargs=3, type=float, metavar=("MM", "BF", "DS"))
parser.add_argument("--pin", action="store_true")
args = parser.parse_args()
folder = args.output / "interchange"
report = args.subset or folder / "totalwatsed3.parquet"
assert bool(args.ids) == bool(args.subset)
t = pq.read_table(report)
db = duckdb.connect(config={"threads": 2})
eps = sys.float_info.epsilon


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


if args.parent:
    files = sorted(p.relative_to(args.parent) for p in args.parent.rglob("*") if p.is_file())
    for path in files:
        a, b = args.parent / path, args.output / path
        if path.suffix == ".parquet":
            x, y = pq.ParquetFile(a), pq.ParquetFile(b)
            assert x.schema_arrow.equals(y.schema_arrow)
            assert all(i.equals(j) for i, j in zip(x.iter_batches(), y.iter_batches(), strict=True)), path
        else:
            assert digest(a) == digest(b), path
    print("unchanged", len(files))

for key in ("wat", "soil", "pass", "element"):
    rel = db.read_parquet(str(folder / f"H.{key}.parquet"))
    if args.ids:
        rel = rel.filter("wepp_id in (" + ",".join(map(str, args.ids)) + ")")
    rel.create_view(key)
db.sql("""create view planes as
    select wepp_id, ofe_id, min(Area) a, max(ofe_id) over(partition by wepp_id) terminal
    from wat group by wepp_id, ofe_id having min(Area)=max(Area) and min(Area)>0""")
n = db.sql("select count(*) from planes").fetchone()[0]
assert n
annual = db.sql("""
with daily as (
    select wepp_id, year, julian, year + cast(month>=10 as integer) wy,
        sum(a) area, fsum(P*a)/sum(a) precip, fsum(Dp*a)/sum(a) perc,
        max(Q) filter(ofe_id=terminal) outlet,
        max(latqcc*a) filter(ofe_id=terminal)/sum(a) lat,
        fsum((Ep+Es+Er)*a)/sum(a) et
    from wat join planes using(wepp_id,ofe_id) group by all
)
select wepp_id, wy, min(area), fsum(precip), fsum(perc), fsum(outlet), fsum(lat), fsum(et)
from daily group by wepp_id, wy order by 1,2""").fetchall()
actual = pq.read_table(folder / "H.wat.annual.parquet").to_pylist()
if args.ids:
    actual = [r for r in actual if r["wepp_id"] in args.ids]
assert list(actual[0]) == ["wepp_id","water_year","Area","P","Dp","Q","latqcc","ET"]
worst = (0,)
for row, values in zip(actual, annual, strict=True):
    assert values[:2] == (row["wepp_id"],row["water_year"])
    for name, x in zip(list(row)[2:],values[2:]):
        y = row[name]
        assert math.isclose(x,y,rel_tol=(366 + 2*n + 8)*eps), (name,x,y)
        worst = max(worst,(abs(x-y),row["wepp_id"],row["water_year"],name,x,y))
print("annual",len(annual),"worst",worst)

# PASS concentrations times each contributing volume, before summing.
classes = ",".join(f"fsum(sedcon_{k}*runvol)" for k in range(1,6))
flux = db.sql(f"""select year,julian,sim_day_index,month,day_of_month,water_year,
    fsum(runvol),fsum(sbrunv),fsum(tdet),fsum(tdep),{classes}
    from pass group by all order by year,julian""").fetchall()
volumes = "P RM Q Dp latqcc QOFE Ep Es Er".split()
stocks = ["UpStrmQ","SubRIn","Total-Soil Water","SoilWaterTotal","ProfileDepth",
          "ProfilePorosityCap","ProfileFCStore","ProfileWPStore","InterceptionStorage",
          "frozwt","Snow-Water","Tile","Irr"]
terms = [f'fsum("{k}"*a)/1000' for k in volumes]
terms[volumes.index("latqcc")] = "fsum(latqcc*a) filter(ofe_id=terminal)/1000"
terms.extend(f'fsum("{k}"*a)/fsum(a)' for k in stocks)
water = db.sql(f"""select year,julian,fsum(a),{','.join(terms)}
    from wat join planes using(wepp_id,ofe_id) group by year,julian order by year,julian""").fetchall()
soil = db.sql("""select year,julian,fsum(TSMF*a)/fsum(a)
    from soil join planes using(wepp_id,ofe_id) group by year,julian order by year,julian""").fetchall()
events = {(y,j):(rain,snow) for y,j,rain,snow in db.sql("""
    select year,julian,fsum(QRain*a)/fsum(a),fsum(QSnow*a)/fsum(a)
    from element join planes using(wepp_id,ofe_id) group by year,julian""").fetchall()}
storage,bf,ds = args.gw or (0.,0.,0.)
base = 0.
for index,(row,p,w,s) in enumerate(zip(t.to_pylist(),flux,water,soil,strict=True)):
    assert p[:2] == w[:2] == s[:2]
    assert p[:6] == tuple(row[k] for k in ("year","julian","sim_day_index","month","day_of_month","water_year"))
    expected = dict(zip(["runvol","sbrunv","tdet","tdep",*(f"seddep_{k}" for k in range(1,6))],p[6:]))
    expected.update(zip(["Area",*volumes,*stocks],w[2:]))
    expected["TSMF"] = s[2]
    expected["QRain"],expected["QSnow"] = events.get(p[:2],(None,None))
    solids = math.fsum(m/d for m,d in zip(p[10:],(2600,2650,1800,1600,2650)))
    expected["sed_del"] = math.fsum(p[10:])
    expected["sed_vol_conc"] = expected["sed+ash_vol_conc"] = solids/p[6] if p[6] else 0.
    for label,keys in {"Runoff":["runvol"],"Lateral Flow":["latqcc"],"Percolation":["Dp"],
                       "Precipitation":["P"],"Rain+Melt":["RM"],"Evaporation":["Es","Er"],
                       "Transpiration":["Ep"],"ET":["Ep","Es","Er"]}.items():
        expected[label] = math.fsum(expected[k] for k in keys)*1000/w[2]
    if args.gw and index:
        storage = storage*(1-ds)-base+expected["Percolation"]
        base = storage*bf
    expected.update({"Baseflow":base,"Reservoir Volume":storage,
                     "Aquifer losses":storage*ds if index+1<len(t) else 0.,
                     "Streamflow":base+expected["Runoff"]+expected["Lateral Flow"]})
    for k in list(row)[56:] + ["Interception"]:
        expected.setdefault(k,0.)
    assert set(expected) == set(list(row)[6:])
    for key,x in expected.items():
        y = row[key]
        assert (y is None if x is None else math.isclose(x,y,rel_tol=eps*(2*n+8*(1+index)))), (p[:2],key,x,y)
print("daily",len(t),"fields",len(t.schema),"area",w[2])
for key in ["runvol","Runoff","sed_del","Baseflow","Streamflow"]:
    print(key,math.fsum(t[key].to_pylist()))

if args.pin:
    import wepppyo3.wepp_interchange as pin
    assert digest(Path(pin.__file__).with_name("wepp_interchange_rust.so")) == "0803db0fbea346792760eff535a1912010027d3f17c4739f41598874c49133ba"
    with tempfile.TemporaryDirectory() as temp:
        def copy(key):
            name = f"H.{key}.parquet"
            dest = Path(temp)/name
            original = pq.read_table(folder/name)
            pq.write_table(original,dest,row_group_size=16384)
            assert original.equals(pq.read_table(dest))
            return str(dest)
        path = str(Path(temp)/"ref.parquet")
        pin.totalwatsed3_to_parquet(copy("pass"),copy("wat"),path,*(args.gw or (0.,0.,0.)),
                                    1,2,copy("soil"),copy("element"),wepp_ids=args.ids)
        ref = pq.read_table(path)
    assert ref.schema.equals(t.schema)
    for key in t.column_names:
        assert ref[key].is_null().equals(t[key].is_null())
        a,b = ref[key].to_numpy(),t[key].to_numpy()
        if ref[key].equals(t[key]):
            continue
        i = int(np.nanargmax(abs(a-b)))
        print("pin",key,t["year"][i],t["julian"][i],a[i],b[i],abs(a[i]-b[i]),np.nansum(a),np.nansum(b))
        if not args.gw and key=="Reservoir Volume":
            assert not b.any()
        else:
            np.testing.assert_allclose(a,b,rtol=eps*(2*n+8*len(t)),atol=0,equal_nan=True)
