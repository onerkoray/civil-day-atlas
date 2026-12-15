-- SQLite, with release/atlas.sqlite open.
SELECT COUNT(*) AS rows_in_scope, COUNT(seconds) AS eligible, SUM(status='excluded') AS masked,
       SUM(seconds<>86400) AS exceptions, SUM(components=0) AS skipped,
       SUM(components>1) AS fragmented, SUM(hourly_error_s<>0) AS hourly_mismatches,
       SUM(quarter_error_s<>0) AS quarter_mismatches
FROM audit;

SELECT COUNT(*) AS aligned_24, COUNT(DISTINCT zone) AS zones
FROM exceptions WHERE hourly_ticks=24 AND seconds<>86400;

SELECT COUNT(*) AS possible_24, COUNT(DISTINCT zone) AS zones
FROM phase_counts WHERE period_s=3600 AND ticks=24;

SELECT zone, date, ticks, origins
FROM phase_counts WHERE period_s=3600 AND
 ((zone='Asia/Kathmandu' AND date='1986-01-01') OR
  (zone='America/St_Johns' AND date IN ('1988-10-29','1988-10-30')))
ORDER BY zone, date, ticks;

-- The following integrity query must return no rows.
SELECT p.zone,p.date,p.period_s
FROM phase_counts p JOIN exceptions e USING(zone,date)
GROUP BY p.zone,p.date,p.period_s,e.seconds
HAVING SUM(p.origins)<>p.period_s OR SUM(p.ticks*p.origins)<>e.seconds;
