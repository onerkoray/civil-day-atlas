-- SQLite. Open release/inference/inference.sqlite. Retain inference/NOTICE.md.
-- Weather data by https://open-meteo.com/ and NASA Langley POWER.
SELECT sum(calendar_days) AS comparisons,sum(revised) AS revised,sum(edges) AS edges,
       sum(skipped) AS skipped,sum(fractional) AS partial_hours,sum(whole-eligible) AS unlinked,
       sum(eligible) AS eligible,sum(units) AS units,sum(selected) AS sampled,sum(observed) AS observed
FROM scope;

SELECT substr(stratum,1,instr(stratum,'-')-1) AS prefix,sum(whole) AS aligned,
       sum(previous) AS prior_dates,sum(eligible) AS frame_dates,sum(observed) AS sample_dates
FROM scope GROUP BY prefix ORDER BY prefix;

SELECT count(distinct zone) AS zones,count(distinct site) AS sites,count(*) AS units,
       sum(wet>0) AS reporting_switches FROM clusters;
SELECT count(*) AS switches,sum(new_centi>=100) AS into_wet,sum(new_centi<100) AS out_of_wet FROM switches;

-- Reconstruct the point estimate directly from weighted unit totals.
WITH basis AS (SELECT sum(eligible) AS denominator FROM scope)
SELECT round(100.0*sum(wet*1.0*population/draws)/denominator,6) AS wet_pct,
       round(100.0*sum(changed*1.0*population/draws)/denominator,6) AS total_pct,
       round(100.0*sum(duration*1.0*population/draws)/denominator,6) AS duration_pct
FROM clusters CROSS JOIN basis GROUP BY denominator;

SELECT metric,sample_events,round(100*raw,4) AS raw_pct,round(100*ratio,4) AS ratio_pct,
       round(100*estimate,4) AS design_pct,round(100*low,4) AS lower_pct,round(100*high,4) AS upper_pct,
       round(100*boot_low,4) AS bootstrap_low,round(100*boot_high,4) AS bootstrap_high
FROM estimates ORDER BY metric;
SELECT * FROM validation;
SELECT * FROM lag_pairs ORDER BY lag;
SELECT cohort,metric,method,blocks,round(100*gap,4) AS gap_pp,round(100*boot_low,4) AS lower_pp,
       round(100*boot_high,4) AS upper_pp FROM sensitivity ORDER BY cohort,metric,method;

