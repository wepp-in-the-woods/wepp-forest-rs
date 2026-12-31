-- Independent contact and identity evidence stays on the source component.
create temp table evidence as
with geo as (
 select cokey, min(resdept_r) filter(reskind in ('Paralithic bedrock','Densic bedrock')) as weathered_cm,
 count(*) filter(reskind in ('Lithic bedrock','Paralithic bedrock','Densic bedrock')
                and resdept_r is null) as depth_unknown
 from corestrictions group by cokey
)
select c.*,s.taxorder,s.hydgrp,lower(trim(c.compname)) as series,
       geo.weathered_cm,least(r_cm,lithic_cm,weathered_cm) as contact_cm,
       case
       when bad_interval>0 or c.overlaps>0 or gaps>0 then 'interval review'
       when r_cm<>lithic_cm or lithic_cm<>deepest_lithic_cm or depth_unknown>0
         or r_name_only>0 or r_rows>0 and r_cm is null then 'contact review'
       when rubble_label or lower(c.compname) like '%talus%' then 'rubble'
       when rock_label and lithic_zero and r_zero then 'paired outcrop'
       when rock_label and (lithic_zero or r_zero) then 'single indicator'
       when rock_label then 'name only'
       when lithic_zero or r_zero then 'other surface contact'
       when weathered_cm=0 then 'weathered surface'
       when lower(trim(c.compname))='water' then 'water'
       when lower(trim(c.compname)) like 'urban land%' then 'urban'
       when c.compkind='Miscellaneous area' then 'other miscellaneous'
       when c.compkind is null or c.compname is null or lower(c.compname) like '%outcrop%' then 'uncertain identity'
       when s.taxorder='Histosols' then 'organic'
       when horizons is null then 'no soil horizons'
       else 'soil candidate' end as material
from components c join component s using(cokey) left join geo using(cokey);

-- Any confirmed contact clips thickness. Keep the raw coordinates in cm.
create temp table layers as
with clipped as (
 select c.cokey,h.chkey,h.hzdept_r as top_cm,h.hzdepb_r as original_cm,
        least(h.hzdepb_r,contact_cm) as base_cm, h.desgnmaster as master,
        h.sandtotal_r as sand,h.claytotal_r as clay,h.om_r as om,x.sandvf_r as vfs,
        h.dbthirdbar_r as bd, h.ksat_r as k, h.wthirdbar_r as fc,h.wfifteenbar_r as wp,
        try_cast(h.kffact as double) as kf, h.cec7_r as cec,
        case when e.fragments is null then 0 when e.fragments=e.volumes then e.frag_pct end as frag,
        e.fragments is null as no_frag_rows
 from evidence c join chorizon h using(cokey) join horizon_evidence e using(chkey)
 join supplement x using(chkey)
 where material='soil candidate' and h.hzdept_r < least(h.hzdepb_r,contact_cm)
)
select *, (base_cm-top_cm)*10 as dz, row_number() over(partition by cokey order by top_cm,chkey) as pos,
    coalesce(sand>0 and clay>0 and sand+clay<=100,false) as texture_ok,
    coalesce(k>=0 and 100>=fc and fc>=wp and wp>=0,false) as hydro_ok,
    coalesce(bd>0 and bd<2.65 and frag between 0 and 100,false) as volume_ok
from clipped where not starts_with(master,'O') and master not in ('R','W','M');

create temp table profiles as
select cokey,count(*) as n, sum(dz) as depth_mm,min(top_cm) as start_cm,max(base_cm) as end_cm,
       bool_or(original_cm>base_cm) as clipped, bool_or(no_frag_rows) as no_frag_rows,
       bool_and(texture_ok) as texture_ok,bool_and(hydro_ok) as hydro_ok,bool_and(volume_ok) as volume_ok,
       bool_and(coalesce(cec,1)>0) as cec_ok,
       bool_and(om is not null and vfs is not null and kf is not null) as erosion_ok,
       bool_and(ksat_ok) as k_ok,
       sum(fc*dz/100 order by pos) as fc_mm, sum(wp*dz/100 order by pos) as wp_mm, sum((fc-wp)*dz/100 order by pos) as paw_mm,
       sum((1-bd/2.65)*(1-frag/100)*dz order by pos) as pore_mm,
       sum(k*dz order by pos)*3.6/sum(dz) as k_mm_h,first(kf order by pos) as top_kf,
       first(sand order by pos) as top_sand,first(clay order by pos) as top_clay,
       first(vfs order by pos) as top_vfs,first(om order by pos) as top_om,
       first(bd order by pos) as top_bd,first(frag order by pos) as top_frag,
       first(fc order by pos) as top_fc,first(wp order by pos) as top_wp,
       first(k order by pos) as top_k,
       count(*) filter(k=0) as zero_layers,
       min(top_cm) filter(pos>1 and k<2) as hydraulic_cm,
       md5(string_agg(concat_ws('/',dz,coalesce(sand,-1),coalesce(clay,-1),coalesce(bd,-1),
           coalesce(k,-1),coalesce(fc,-1),coalesce(wp,-1),coalesce(frag,-1)), '|' order by pos)) as fingerprint
from (select *, coalesce(k>=0,false) as ksat_ok from layers)
group by cokey;

create temp table assessed as
select c.*,p.* exclude(cokey),
    coalesce(depth_mm=(end_cm-start_cm)*10 and (contact_cm is null or contact_cm=end_cm),false) as continuous,
    continuous and texture_ok and hydro_ok and volume_ok and cec_ok as complete,
    continuous and texture_ok and cec_ok as with_texture,
    case when material<>'soil candidate' then material
         when n is null then 'no mineral interval'
         when not continuous then 'depth review'
         when not texture_ok or not cec_ok then 'incomplete texture or CEC'
         when not hydro_ok or not volume_ok then 'incomplete hydraulics or volume'
         when weathered_cm=end_cm then 'soil to weathered contact'
         when contact_cm is not null then 'soil to hard contact'
         else 'soil without mapped contact' end as outcome
from evidence c left join profiles p using(cokey);

create temp table mixtures as
with ranked as (
 select *,max(comppct_r) filter(complete and comppct_r>0) over(partition by mukey) as best_pct
 from assessed
), sums as (
 select mukey,
 sum(coalesce(comppct_r,0)) filter(material='paired outcrop') as paired,
 sum(coalesce(comppct_r,0)) filter(material='single indicator') as single_signal,
 sum(coalesce(comppct_r,0)) filter(material='name only') as named,
 sum(coalesce(comppct_r,0)) filter(material='rubble') as rubble,
 sum(coalesce(comppct_r,0)) filter(material='soil candidate') as soil,
 sum(coalesce(comppct_r,0)) filter(material in ('water','urban','other miscellaneous','organic')) as other,
 sum(coalesce(comppct_r,0)) filter(horizons is null) as no_rows,
 sum(coalesce(comppct_r,0)) filter(material='no soil horizons') as no_soil,
 count(*) filter(complete and comppct_r=best_pct) as leaders,
 count(distinct fingerprint) filter(complete and comppct_r=best_pct) as choices,
 min(cokey) filter(complete and comppct_r=best_pct) as first_leader,
 count(*) filter(with_texture and comppct_r>0) as textured,
 count(*) filter(complete and comppct_r>0) as eligible,
 count(*) filter(horizons is not null) as profiled,
 bool_or(horizons is null and majcompflag='Yes') as major_missing
 from ranked group by mukey
)
select u.areasymbol,u.mukey,status,u.total_pct,u.rock,u.rubble as rubble_label,
       coalesce(s.paired,0) as paired,coalesce(single_signal,0) as single_signal,coalesce(named,0) as named,
       coalesce(s.rubble,0) as rubble,coalesce(soil,0) as soil,coalesce(other,0) as other,
       100-coalesce(s.paired,0)-coalesce(single_signal,0)-coalesce(named,0)-coalesce(s.rubble,0)
       -coalesce(soil,0)-coalesce(other,0) as unresolved,
       coalesce(no_rows,0) as no_rows,coalesce(no_soil,0) as no_soil,
       eligible,textured,leaders,choices,if(leaders=1,first_leader,null) as leader,profiled,major_missing,
       case when status<>'sum_100' then 'incomplete shares'
            when s.paired=100 then 'all paired outcrop'
            when eligible=0 and textured>0 then 'only texture candidates'
            when eligible=0 then 'no complete candidate'
            when leaders>1 then 'leading tie'
            else 'unique leader' end as decision
from units u join sums s using(mukey);
