"""Census, sensitivity and crosswalks. Preserve map-unit and component denominators."""

import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
R = HERE.parents[1] / "20261229_rock_outcrop"
work, dest = map(Path, sys.argv[1:])
db = duckdb.connect(config={"threads": 4})
for t in ("assessed", "availability", "mixtures", "layers", "comparison", "donors"):
    db.read_parquet(str(work / (t + ".parquet"))).create_view(t)
db.read_csv(str(dest / "native.csv")).create_view("native")
db.read_csv(str(R / "r0/results/footprints.csv")).create_view("footprints")
db.read_csv(str(R / "r0/results/ofes.csv")).create_view("ofes")


def export(name, q):
    out = db.sql(q).df()
    out.to_csv(dest / (name + ".csv"), index=False, float_format="%.10g")
    return out


export(
    "materials",
    """
select outcome, count(*) as components,count(distinct mukey) as units,countif(majcompflag='Yes') as major,
 countif(comppct_r>0) as positive,countif(comppct_r=0) as zero_share,countif(comppct_r is null) as unknown_share,
 countif(horizons is null) as no_horizons,countif(majcompflag='Yes' and horizons is null) as major_no_horizons,
 countif(clipped) as cut_in_layer,countif(zero_layers>0) as includes_zero_k,
 countif(hydraulic_cm is not null) as hydraulic_break, min(cokey) as example
from assessed group by all order by components desc,outcome
""",
)
export(
    "decisions",
    """
select decision,count(*) as units,countif(rock) as rock_label,countif(rubble_label) as rubble_label,
 countif(choices>1) as different_tied_templates,countif(profiled=0) as no_horizons,
 countif(eligible=0) as no_candidate,countif(no_soil>0) as missing_soil,
 countif(unresolved>0) as unknown_share_or_material,min(mukey) as example
from mixtures group by all order by units desc
""",
)
export(
    "gaps",
    """
select material,coalesce(compkind,'Unreported') as kind,count(*) as components,
 countif(comppct_r>0) as positive,countif(majcompflag='Yes') as major,
 countif(profiled=0 and comppct_r>0) as none_in_unit,
 countif(eligible=0 and comppct_r>0) as no_complete_in_unit,min(cokey) as example
from availability where horizons is null group by all order by material,kind
""",
)
db.execute("""
create temp table gaps as select *,
 case when local_key is not null then 'local'
      when external_match then 'external' when survey_available then 'survey'
      else 'universal' end as path
from availability where material='no soil horizons' and comppct_r>0;
""")
export(
    "fallback",
    """
select path,count(*) as components,count(distinct mukey) as units,
 countif(eligible=0) as no_candidate,countif(profiled=0) as empty_unit,
 countif(majcompflag='Yes') as major,countif(hydgrp is not null) as group_known,
 countif(contact_cm>0) as mapped_contact,min(cokey) as example
from gaps group by path order by path
""",
)
export(
    "fallback_units",
    """
with needed as (
 select mukey,eligible>0 as in_unit,profiled=0 as empty_unit,
 bool_or(path='local') as local_match,bool_or(path='external') as external_match,
 bool_or(path='survey') as survey_match
 from gaps group by all)
select case when in_unit then 'existing' when local_match then 'local' when external_match then 'external'
 when survey_match then 'survey' else 'universal' end as path,
 count(*) as units,countif(empty_unit) as empty_units,min(mukey) as example
from needed group by 1 order by 1
""",
)
export(
    "missing_fields",
    """
select outcome,count(*) as components,countif(local_key is not null) as same_survey,
 countif(local_key is null and external_match) as other_survey_only,
 countif(with_texture) as texture_present,countif(with_texture and local_key is not null) as both,
 countif(eligible=0) as no_candidate
from availability where comppct_r>0 and outcome in
 ('incomplete texture or CEC','incomplete hydraulics or volume','no soil horizons')
group by all order by 1
""",
)
export(
    "no_profile_units",
    """
select case when profiled=0 then 'empty' when no_rows>0 then 'some missing' else 'other' end as category,
 count(*) as units,countif(eligible=0) as no_candidate,countif(no_soil>0) as soil_gaps,
 countif(major_missing) as major_missing,countif(paired+single_signal+named>0) as rock,
 countif(rubble>0) as with_rubble,countif(status<>'sum_100') as incomplete
from mixtures group by 1 order by 1
""",
)
export(
    "area",
    """
select areasymbol,count(*) as units,countif(profiled=0) as empty,
 countif(rock) as named_rock,countif(paired>0) as paired,
 countif(status<>'sum_100') as incomplete,countif(no_soil>0) as soil_gaps,
 countif(no_soil>0 and eligible=0) as need_donor,countif(eligible>0) as has_candidate,
 countif(leaders>1) as ties from mixtures group by 1 order by 1
""",
)
export(
    "cases",
    """
select n.basin,m.*,n.status as native_status,n.compname as native_name,n.cokey as native_key,
 n.retained_r,n.last_cm,n.top_k_mm_h
from native n join mixtures m using(mukey) order by n.basin,m.mukey
""",
)
export(
    "candidates",
    """
select a.mukey,a.cokey,a.compname,a.comppct_r,a.outcome,a.horizons,a.lithic_cm,a.r_cm,a.weathered_cm,
 a.start_cm,a.end_cm,a.depth_mm,a.hydraulic_cm,a.clipped,
 if(a.volume_ok,a.pore_mm,null) as pore_mm,
 if(a.hydro_ok,a.fc_mm,null) as fc_mm, if(a.hydro_ok,a.wp_mm,null) as wp_mm,
 if(a.hydro_ok,a.paw_mm,null) as paw_mm,if(a.k_ok,a.k_mm_h,null) as k_mm_h,
 a.top_kf,v.local_key,v.external_match
from assessed a left join availability v using(cokey)
where a.mukey in (select mukey from native)
 or a.cokey in (select distinct universal_key from comparison)
 or a.cokey in (select min(cokey) from gaps group by path)
order by a.mukey,a.comppct_r desc,a.cokey
""",
)
# The Cedar comparison keeps recipient K, depth, clay, OM, CEC and fragment volume.
export(
    "aschoff",
    """
select a.mukey,a.cokey,l.chkey,l.pos,l.top_cm,l.base_cm,l.sand,l.clay,l.vfs,l.cec,l.k,l.bd,
 l.frag,l.fc,l.wp,l.kf,l.om,l.dz
from layers l join assessed a using(cokey)
where a.cokey in (28066755,28066775,(select local_key from availability where cokey=28066775))
order by a.cokey,l.pos
""",
)
export(
    "cedar",
    """
select f.hill,f.ofe,sum(f.pixels) as pixels,first(o.mapped_rock order by f.mukey) as R0_fraction,
 sum(f.pixels*m.paired)/sum(f.pixels)/100 as paired_fraction,
 sum(f.pixels*(m.single_signal+m.named))/sum(f.pixels)/100 as additional_outcrop_fraction,
 sum(f.pixels*m.rubble)/sum(f.pixels)/100 as rubble_fraction,
 sum(f.pixels*m.soil)/sum(f.pixels)/100 as soil_fraction,
 sum(f.pixels*m.other)/sum(f.pixels)/100 as other_fraction,
 sum(f.pixels*m.unresolved)/sum(f.pixels)/100 as unresolved_fraction
from footprints f join mixtures m using(mukey) join ofes o using(hill,ofe)
group by f.hill,f.ofe order by f.hill,f.ofe
""",
)
# Compare no capacity in rubble to a nominal upper scenario in which
# rubble receives the mineral storage of a named reference. No reallocation.
export(
    "sensitivity",
    """
with cases as (
 select m.mukey,a.cokey,a.compname,a.depth_mm,a.pore_mm,a.fc_mm,a.paw_mm,
        m.soil/100 as soil_fraction,m.rubble/100 as rubble_fraction
 from mixtures m join assessed a on
   (m.mukey=1652136 and a.mukey=m.mukey and a.complete)
   or (m.mukey=61829 and a.cokey in (28066755,(select local_key from availability where cokey=28066775)))
   or (m.mukey=61859 and a.cokey=m.leader)
 where m.mukey in (1652136,61829,61859))
select *,soil_fraction*pore_mm as pore_without_rubble_mm,
 (soil_fraction+rubble_fraction)*pore_mm as pore_soil_like_rubble_mm,
 soil_fraction*paw_mm as paw_without_rubble_mm,
 (soil_fraction+rubble_fraction)*paw_mm as paw_soil_like_rubble_mm
from cases order by mukey,cokey
""",
)
export(
    "limits",
    """
select count(*) as units,countif(eligible>0) as candidate,countif(eligible=0 and textured>0) as only_textured,
 countif(eligible=0 and no_soil>0) as missing_soil,
 countif(profiled=0) as no_horizons,countif(choices>1) as tied_templates,
 countif(leaders>1) as tied_components,
 countif(paired=100 and status='sum_100') as all_rock,
 countif(paired+single_signal=100 and status='sum_100') as all_rock_with_single,
 countif(paired+single_signal+named=100 and status='sum_100') as all_rock_with_names
from mixtures
""",
)
export(
    "hidden_contact",
    """
select rock_label, lithic_zero, count(*) as with_horizons,
 countif(r_zero) as surface_r, countif(r_zero and bad_interval=0) as surface_r_valid_interval,
 countif(r_cm>0) as buried_r, countif(r_cm is null) as absent_r
from assessed where horizons is not null
group by all order by 1,2
""",
)
export(
    "residual",
    """
select a.mukey,a.cokey,a.areasymbol,a.compname,a.compkind,a.comppct_r,a.majcompflag,a.outcome,
 a.horizons,a.hydgrp,a.taxorder
from assessed a where mukey in (select mukey from gaps where eligible=0 group by 1 having bool_and(path='universal'))
order by mukey,cokey
""",
)
export(
    "contacts_summary",
    """
select countif(complete) as complete, countif(complete and clipped) as partial,
 countif(complete and zero_layers>0) as reported_zero, countif(complete and hydraulic_cm is not null) as hydraulic,
 countif(complete and no_frag_rows) as any_absent_fragments,
 countif(complete and fc_mm>pore_mm) as above_pore,
 countif(outcome='uncertain identity' and horizons is null) as unidentified_no_rows
from assessed
""",
)
