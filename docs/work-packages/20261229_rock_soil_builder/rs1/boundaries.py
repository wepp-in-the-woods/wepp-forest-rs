"""Check whether retaining explicit restriction tops improves blocked transfers."""

import sys
from pathlib import Path

import duckdb

source, work, dest = map(Path, sys.argv[1:])
db = duckdb.connect(config={"threads": 4})
for name in ("donors", "assessed", "layers", "mixtures"):
    db.read_parquet(str(work / (name + ".parquet"))).create_view(name)
db.read_parquet(str(source / "raw/corestrictions.parquet")).create_view("restrictions")
db.execute("""
create temp table paired as
with caps as (
 select cokey,min(resdept_r)*10 as cap from restrictions
 where reskind in ('Lithic bedrock','Paralithic bedrock','Densic bedrock') and resdept_r>0 group by 1
), requests as (
 unpivot donors on local_key,external_key,survey_key,universal_key,cascade_key
 into name method value donor
), partials as (
 select method,recipient,donor,cap,l.dz, l.fc,l.wp,l.k,l.bd,l.frag,
 greatest(0, least(l.dz,cap-10*(l.top_cm-a.start_cm))) as width_mm
 from requests join caps on recipient=caps.cokey join layers l on donor=l.cokey
 join assessed a on donor=a.cokey
), clipped as (
 select method,recipient,donor,cap,sum(width_mm) as depth_mm,
 sum((fc-wp)*width_mm/100) as paw_mm,
 sum((1-bd/2.65)*(1-frag/100)*width_mm) as pore_mm,
 sum(k*width_mm)*3.6/sum(width_mm) as k_mm_h
 from partials group by all
)
select replace(c.method,'_key','') as method,c.recipient,c.donor,c.cap,
 a.depth_mm as reference_depth,b.depth_mm as raw_depth,c.depth_mm as cap_depth,
 a.paw_mm as reference_paw,b.paw_mm as raw_paw,c.paw_mm as cap_paw,
 a.pore_mm as reference_pore,b.pore_mm as raw_pore,c.pore_mm as cap_pore,
 a.k_mm_h as reference_k,b.k_mm_h as raw_k,c.k_mm_h as cap_k
from clipped c join assessed a on recipient=a.cokey join assessed b on donor=b.cokey
""")
assert (
    db.sql(
        "select count(*) from paired where cap_depth>cap or cap_depth>raw_depth or cap_depth<=0"
    ).fetchone()[0]
    == 0
)
metrics = []
for field in ("depth", "pore", "paw", "k"):
    for model in ("raw", "cap"):
        error = f"{model}_{field}-reference_{field}"
        metrics.append(f"""
        select method,'{field}' as metric,'{model}' as treatment,count(*) as pairs,
        countif(raw_depth>cap) as crossed,countif(raw_depth<cap) as shorter,
        avg({error}) as bias,avg(abs({error})) as mae,quantile_cont(abs({error}),0.9) as p90_abs,
        quantile_cont(abs({error}),0.99) as p99_abs from paired group by method""")
db.sql(" union all ".join(metrics) + " order by method,metric,treatment").df().to_csv(
    dest / "contacts.csv", index=False, float_format="%.9g"
)

# Preserve explicit nulls and measured zeros in distinct key tests.
controls = db.sql("""
select a.mukey,a.cokey,a.outcome,a.contact_cm,a.hydraulic_cm,l.chkey,l.pos,l.top_cm,l.original_cm,
 l.base_cm,l.dz,l.k,least(200,greatest(0,(l.base_cm-a.start_cm)*10))-
 least(200,greatest(0,(l.top_cm-a.start_cm)*10)) as upper_mm
from assessed a join layers l using(cokey)
where a.cokey in (select min(cokey) from layers where original_cm>base_cm
                  union select min(cokey) from layers where k=0
                  union select min(cokey) from layers where k is null
                  union select min(cokey) from layers where top_cm<20 and base_cm>20
                  union select min(cokey) from layers where base_cm=20)
or a.mukey in (1652136,61829,1689919)
order by a.cokey,l.pos
""").df()
controls.to_csv(dest / "boundaries.csv", index=False, float_format="%.10g")
