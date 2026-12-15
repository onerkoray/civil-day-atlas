-- Run against release/coverage/coverage.sqlite. The designs overlap.
SELECT design, sites, contributing, screened, n, changed,
       round(100*pooled_share,3) AS pooled_pct, round(100*station_share,3) AS station_pct,
       round(100*balanced_share,3) AS region_pct, round(pooled_mae_c,6) AS mean_abs_c,
       round(100*largest_weight,3) AS largest_pct, round(effective_sites,3) AS effective_sites,
       round(100*lower_share,3) AS lower_pct, round(100*upper_share,3) AS upper_pct
FROM totals ORDER BY design;

SELECT s.name, t.n, t.changed FROM station_table t JOIN sites s USING(site)
WHERE t.design='historical' AND t.n>0 ORDER BY t.n DESC;

SELECT name, remaining, pooled_share, pooled_mae_c FROM omitted JOIN sites ON omitted=site
WHERE omitted.design='expanded' ORDER BY remaining LIMIT 1;

SELECT * FROM crosscheck ORDER BY site;

SELECT mode, sum(overlap_hours) AS hours, sum(prior_whole) AS original_whole,
       sum(native_whole) AS direct_whole, sum(equal_hours) AS exact_hours,
       sum(joint) AS pairs, sum(equal_contrast) AS exact_pairs, sum(switches) AS disagreements
FROM precision GROUP BY mode ORDER BY mode;

SELECT * FROM threshold_summary ORDER BY paired DESC,mode;

SELECT day,version,mode,prior_old/10.0 AS orig_old,prior_new/10.0 AS orig_new,
       old_min_tenths/10.0 AS direct_old,new_min_tenths/10.0 AS direct_new
FROM threshold WHERE site='C2202570' AND day='1979-09-17' ORDER BY mode;

-- Replace readings on common support, then expand support. This path is descriptive.
WITH original AS (SELECT n,changed FROM totals WHERE design='expanded'),
change AS (SELECT sum((direct<>0)-(prior<>0)) AS inc FROM matched
           WHERE design='archive' AND direct IS NOT NULL AND prior IS NOT NULL),
path AS (
 SELECT 1 AS step,'baseline' AS sample,n,changed FROM original
 UNION ALL SELECT 2,'common support',n,changed+inc FROM original,change
 UNION ALL SELECT 3,'all direct cases',n,changed FROM totals WHERE design='substitution')
SELECT step,sample,n,changed, round(100.0*changed/n,4) AS pct,
       round(100.0*changed/n-lag(100.0*changed/n) OVER (ORDER BY step),4) AS step_pp
FROM path ORDER BY step;

SELECT * FROM regions WHERE design='shift' ORDER BY region;

SELECT providers,count(*) AS complete,sum(d_mean<>0) AS changed
FROM panel WHERE design='shift' AND d_mean IS NOT NULL GROUP BY providers ORDER BY providers;

SELECT omitted_region,round(100*share,3) AS pct,round(mae_c,6) AS abs_c
FROM sensitivity WHERE design='shift' ORDER BY omitted_region;
