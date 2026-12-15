-- Run in release/benchmark/benchmark.sqlite with SQLite 3.
-- Reconstruct the primary comparison from paired totals.
WITH flags AS (
  SELECT zone,day,(e1>=100)-(e0>=100) AS e,(p1>=100)-(p0>=100) AS p FROM paired
)
SELECT count(DISTINCT zone) AS zones,count(*) AS dates,sum(e<>0) AS era5,
       sum(p<>0) AS power,sum(e*p<>0) AS both,sum(e<>0 OR p<>0) AS either,
       sum(e*p=1) AS same_direction,round(100.0*avg(e<>0),4) AS era_percent
FROM flags;

SELECT zone,day,e0,e1,p0,p1,e_move,p_move FROM paired
WHERE zone='America/Mexico_City' AND day='2003-10-14';

SELECT dates,matched,estimate,low,high FROM audit;
SELECT test,observed,met FROM scorecard ORDER BY test;
SELECT * FROM sweep ORDER BY cut;

SELECT zone,era_rate,power_rate FROM deletions CROSS JOIN audit
WHERE era_rate BETWEEN low AND high ORDER BY zone;

SELECT round(100*avg(era_wet*1.0/dates),4) AS equal_zone_era,
       round(100*avg(power_wet*1.0/dates),4) AS equal_zone_power FROM by_zone;
SELECT sample,lost,gained,dates,era_wet,casey_dates FROM shift_rates
WHERE lost=gained ORDER BY sample,lost;
SELECT sum(e0<>e1) AS era_changes,sum(p0<>p1) AS power_changes,
       sum(r0<>r1) AS rounded_changes,sum(label_flip) AS wet_label_flips,
       sum(gap<>rounding_term+residual_term) AS identity_errors FROM paired;

SELECT count(*) AS pairs FROM totals;
SELECT sum(dates) AS aligned_dates,sum(probes) AS zoneinfo_checks FROM calendar;

-- Addendum 1.2.0. Do the two products disagree about the mechanism or only about the threshold?
-- Overlap of the two switch sets against the overlap expected if they were independent.
WITH f AS (SELECT (e_move<>0) AS e,(p_move<>0) AS p FROM paired)
SELECT sum(e) AS era5,sum(p) AS power,sum(e*p) AS both,
       round(sum(e)*1.0*sum(p)/count(*),2) AS independent_expectation,
       round(sum(e*p)*1.0*count(*)/(sum(e)*sum(p)),2) AS ratio_to_independent
FROM f;

-- Direction of the change in daily total, on dates where both products change by at least a given amount.
WITH d AS (SELECT e1-e0 AS de,p1-p0 AS dp FROM paired), cuts(centi) AS (VALUES (1),(10),(50),(100))
SELECT centi AS min_change_centi_mm,count(*) AS dates,sum((de>0)=(dp>0)) AS same_direction,
       round(100.0*avg((de>0)=(dp>0)),2) AS same_percent
FROM d CROSS JOIN cuts WHERE abs(de)>=centi AND abs(dp)>=centi GROUP BY centi ORDER BY centi;

-- Squared Pearson correlation of the two changes and of the two earlier totals, from sums.
WITH s AS (
  SELECT count(*) AS n,
         sum(e1-e0) AS sx,sum(p1-p0) AS sy,sum((e1-e0)*(e1-e0)) AS sxx,sum((p1-p0)*(p1-p0)) AS syy,sum((e1-e0)*(p1-p0)) AS sxy,
         sum(e0) AS tx,sum(p0) AS ty,sum(e0*e0) AS txx,sum(p0*p0) AS tyy,sum(e0*p0) AS txy
  FROM paired)
SELECT n,
       round((n*sxy-sx*sy)*1.0*(n*sxy-sx*sy)/((n*sxx-sx*sx)*1.0*(n*syy-sy*sy)),4) AS change_r_squared,
       round((n*txy-tx*ty)*1.0*(n*txy-tx*ty)/((n*txx-tx*tx)*1.0*(n*tyy-ty*ty)),4) AS earlier_total_r_squared
FROM s;

-- Single-product switches: what the other product did on the same date.
WITH s AS (
  SELECT 'era5_only' AS kind,e1-e0 AS own,p1-p0 AS other,p0 AS o0,p1 AS o1 FROM paired WHERE e_move<>0 AND p_move=0
  UNION ALL
  SELECT 'power_only',p1-p0,e1-e0,e0,e1 FROM paired WHERE p_move<>0 AND e_move=0)
SELECT kind,count(*) AS dates,sum(other<>0 AND (other>0)=(own>0)) AS other_same_direction,
       sum(other<>0 AND (other>0)<>(own>0)) AS other_opposite,sum(other=0) AS other_unchanged,
       sum(o0>=100 AND o1>=100) AS other_wet_both,sum(o0<100 AND o1<100) AS other_dry_both
FROM s GROUP BY kind ORDER BY kind;
