-- Study cohort only. Physical consistency of the storage approximation is
-- a screen for borrowing, never a reason to alter a reported value.
create temp table pool as
with valid as (
 select cokey from layers group by cokey
 having bool_and(fc <= 100*(1-bd/2.65)*(1-frag/100))
)
select a.*,left(md5(areasymbol),1) in ('0','1','2','3') as held,
       case when contact_cm is null then 'no mapped contact'
            when weathered_cm=end_cm then 'weathered' else 'hard contact' end as stratum
from assessed a join valid using(cokey)
where complete and compkind='Series' and comppct_r>0 and erosion_ok and series<>''
      and top_vfs>=0 and top_vfs<=top_sand and top_om>=0;

-- Treat repeated survey templates as one target within a series and area.
create temp table targets as
select * from pool where held
qualify row_number() over(partition by areasymbol,series,fingerprint order by cokey)=1;
create temp table train as
select p.* from pool p anti join targets t using(fingerprint) where not held;

-- Compare a single real profile near the middle of the national distribution
-- to using the most repeated profile of the same series in another survey.
create temp table typical as
with ranks as (
 select *,percent_rank() over(order by depth_mm) as d, percent_rank() over(order by fc_mm) as fc,
 percent_rank() over(order by wp_mm) as wp,percent_rank() over(order by pore_mm) as p,
 percent_rank() over(order by k_mm_h) as k,percent_rank() over(order by top_kf) as er
 from train
)
select *,abs(d-0.5)+abs(fc-0.5)+abs(wp-0.5)+abs(p-0.5)+abs(k-0.5)+abs(er-0.5) as distance
from ranks;
create temp table external as
select series,min(cokey) as donor from train group by series,fingerprint
qualify row_number() over(partition by series order by count(*) desc,min(cokey))=1;
create temp table local_candidates as
select areasymbol,series,fingerprint,min(cokey) as donor,
 row_number() over(partition by areasymbol,series order by count(*) desc,min(cokey)) as priority
from pool group by areasymbol,series,fingerprint;
-- Split repeated templates together. A survey fallback can see only the
-- opposite half of the local profiles, with no shared recipient template.
create temp table centers as
with ranked as (
 select areasymbol,cokey, left(fingerprint,1)<'8' as half_id,
        percent_rank() over w1 as d,percent_rank() over w2 as fc,percent_rank() over w3 as wp,
        percent_rank() over w4 as p,percent_rank() over w5 as k,percent_rank() over w6 as er
 from pool where held
 window w1 as (partition by areasymbol,(left(fingerprint,1)<'8') order by depth_mm),
 w2 as (partition by areasymbol,(left(fingerprint,1)<'8') order by fc_mm),
 w3 as (partition by areasymbol,(left(fingerprint,1)<'8') order by wp_mm),
 w4 as (partition by areasymbol,(left(fingerprint,1)<'8') order by pore_mm),
 w5 as (partition by areasymbol,(left(fingerprint,1)<'8') order by k_mm_h),
 w6 as (partition by areasymbol,(left(fingerprint,1)<'8') order by top_kf)
)
select areasymbol,half_id,cokey from ranked qualify row_number() over
 (partition by areasymbol,half_id order by abs(d-0.5)+abs(fc-0.5)+abs(wp-0.5)+abs(p-0.5)+abs(k-0.5)+abs(er-0.5),cokey)=1;

create temp table comparison as
select t.cokey as recipient, t.areasymbol,t.stratum,t.hydgrp,t.taxorder,
       if(a.fingerprint=t.fingerprint,b.donor,a.donor) as local_key,
       e.donor as external_key, g.cokey as group_key,z.cokey as survey_key,
       (select cokey from typical order by distance,cokey limit 1) as universal_key
from targets t
left join centers z on t.areasymbol=z.areasymbol and z.half_id<>(left(t.fingerprint,1)<'8')
left join local_candidates a on a.areasymbol=t.areasymbol and a.series=t.series and a.priority=1
left join local_candidates b on b.areasymbol=t.areasymbol and b.series=t.series and b.priority=2
left join external e on e.series=t.series
left join (select hydgrp,cokey from typical qualify row_number() over(partition by hydgrp order by distance,cokey)=1) g
on g.hydgrp=t.hydgrp;

-- Census of genuine data gaps. Match before applying any prediction.
create temp table availability as
with any_area as (
 select series, count(distinct areasymbol) as areas, min(areasymbol) as first_area from pool group by series
)
select a.cokey,a.mukey,a.areasymbol,a.outcome,a.material,a.compname,a.comppct_r,a.majcompflag,
       a.horizons,a.compKind,a.hydgrp,a.taxorder,a.contact_cm,a.n,a.with_texture,
       if(a.compkind='Series',l.donor,null) as local_key,
       coalesce(a.compkind='Series' and (b.areas>1 or b.first_area<>a.areasymbol),false) as external_match,
       m.eligible,m.profiled,m.status,area_pool.areasymbol is not null as survey_available
from assessed a left join (select distinct areasymbol from pool) area_pool on a.areasymbol=area_pool.areasymbol left join local_candidates l on a.areasymbol=l.areasymbol and a.series=l.series and l.priority=1
left join any_area b on b.series=a.series join mixtures m on m.mukey=a.mukey
where not a.complete;
