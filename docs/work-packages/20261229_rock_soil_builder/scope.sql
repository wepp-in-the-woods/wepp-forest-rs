-- Planning counts only. Prefix matches are discovery aids, never material rules.
-- Drive the denominator from mapunit so missing children remain visible.
WITH components AS (
    SELECT mukey, count(*) AS n, count(comppct_r) AS known,
           sum(comppct_r) AS pct, min(comppct_r) AS least_pct,
           max(comppct_r) AS greatest_pct,
           max(lower(trim(compname)) LIKE 'rock outcrop%') AS rock_label,
           max(lower(trim(compname)) LIKE 'rubble land%') AS rubble_label,
           sum(CASE WHEN lower(trim(compname)) LIKE 'rock outcrop%' THEN comppct_r ELSE 0 END) AS rock,
           sum(CASE WHEN lower(trim(compname)) LIKE 'aschoff%' THEN comppct_r ELSE 0 END) AS aschoff
    FROM component GROUP BY mukey
), units AS (
    SELECT m.mukey, c.*,
           CASE WHEN n IS NULL THEN 'no_components'
                WHEN known < n THEN 'missing_share'
                WHEN least_pct < 0 OR greatest_pct > 100 THEN 'invalid_share'
                WHEN pct < 100 THEN 'below_100'
                WHEN pct > 100 THEN 'above_100'
                ELSE 'sum_100' END AS status
    FROM mapunit AS m LEFT JOIN components AS c ON m.mukey=c.mukey
)
SELECT status, count(*) AS units, sum(n) AS components,
       sum(rock_label) AS rock_named, sum(rubble_label) AS rubble_named,
       sum(pct=100) AS sql_sum_100,
       sum(pct=100 AND rock>0) AS positive_rock_sum_100,
       sum(pct=100 AND rock>0 AND aschoff>0) AS with_aschoff,
       sum(pct=100 AND rock>=50 AND rock<100) AS mixed_rock_50_to_under_100,
       group_concat(CASE WHEN pct=100 AND rock>=50 AND rock<100 AND aschoff>0
                         THEN mukey END) AS mixed_keys_with_aschoff
FROM units GROUP BY status ORDER BY status;
