-- Each many-side reduces to its own parent before joining independent evidence.
create temp table restriction_summary as
select cokey, count(*) as restrictions,
       count(*) filter (reskind='Lithic bedrock') as lithic_rows,
       min(resdept_r) filter (reskind='Lithic bedrock') as lithic_cm,
       max(resdept_r) filter (reskind='Lithic bedrock') as deepest_lithic_cm,
       count(*) filter (resdept_r is null or reskind is null) as incomplete_restrictions
from corestrictions group by cokey;

create temp table horizon_evidence as
with fragments as (
    select chkey, count(*) as fragments, count(fragvol_r) as volumes, sum(fragvol_r) as frag_pct
    from chfrags group by chkey
), textures as (
    select chkey, count(*) as groups_n, count(*) filter (rvindicator='Yes') as representatives
    from chtexturegrp group by chkey
)
select h.chkey, h.cokey, hzdept_r, hzdepb_r,
       max(hzdepb_r) over (partition by h.cokey order by hzdept_r,hzdepb_r,h.chkey
                           rows between unbounded preceding and 1 preceding) as previous_bottom,
       upper(trim(desgnmaster))='R' as master_r, upper(trim(hzname))='R' as name_r,
       ksat_r, wthirdbar_r, wfifteenbar_r, sandtotal_r, silttotal_r, claytotal_r, dbthirdbar_r,
       fragments, volumes, frag_pct, groups_n, representatives
from chorizon h left join fragments using(chkey) left join textures using(chkey);

create temp table horizon_summary as
select cokey, count(*) as horizons, min(hzdept_r) as top_cm,
       min(hzdept_r) filter (master_r) as r_cm, count(*) filter (master_r) as r_rows,
       count(*) filter (name_r and not coalesce(master_r,false)) as r_name_only,
       count(*) filter (master_r and ksat_r is not null) as r_k,
       count(*) filter (ksat_r is null) as missing_k,
       count(*) filter (hzdept_r is null or hzdepb_r is null or hzdepb_r<=hzdept_r) as bad_interval,
       count(*) filter (previous_bottom>hzdept_r) as overlaps,
       count(*) filter (previous_bottom<hzdept_r) as gaps,
       count(*) filter (wfifteenbar_r>wthirdbar_r) as retention_inversions,
       count(*) filter (frag_pct>100) as excess_fragments,
       count(*) filter (groups_n is null or representatives<>1) as texture_review
from horizon_evidence group by cokey;

create temp table components as
select l.areasymbol, m.mukey, c.cokey, compname, compkind, comppct_r, majcompflag,
       coalesce(lower(trim(compname)) like 'rock outcrop%',false) as rock_label,
       coalesce(lower(trim(compname)) like 'rubble land%',false) as rubble_label,
       coalesce(r.lithic_cm=0,false) as lithic_zero, coalesce(h.r_cm=0,false) as r_zero,
       r.* exclude(cokey), h.* exclude(cokey)
from component c left join mapunit m using(mukey) left join legend l using(lkey)
left join restriction_summary r using(cokey) left join horizon_summary h using(cokey);

create temp table units as
with shares as (
    select mukey, count(*) as components_n, count(comppct_r) as known, sum(comppct_r) as total_pct,
           min(comppct_r) as low_pct, max(comppct_r) as high_pct,
           bool_or(rock_label) as rock, bool_or(rubble_label) as rubble,
           bool_or(lithic_zero) as surface_lithic, bool_or(r_zero) as surface_r,
           bool_or(lithic_zero and r_zero) as paired,
           bool_or(rock_label and lithic_zero and r_zero) as triple,
           bool_or(rock_label and not (lithic_zero and r_zero)) as label_review,
           bool_or(not rock_label and (lithic_zero or r_zero)) as other_surface,
           bool_or(lithic_cm>0) as buried, bool_or(horizons is null) as missing_horizon,
           sum(case when rock_label then comppct_r else 0 end) as known_rock_pct,
           sum(case when rubble_label then comppct_r else 0 end) as known_rubble_pct
    from components group by mukey
)
select l.areasymbol, m.mukey, musym, muname, s.* exclude(mukey),
       case when components_n is null then 'no_components'
            when known<components_n then 'missing_share'
            when low_pct<0 or high_pct>100 then 'invalid_share'
            when total_pct<100 then 'below_100' when total_pct>100 then 'above_100'
            else 'sum_100' end as status
from mapunit m left join legend l using(lkey) left join shares s using(mukey);
