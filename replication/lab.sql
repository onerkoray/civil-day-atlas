-- Run on release/lab/lab.sqlite.
SELECT count(*) AS blocks, sum(n_dates) AS events, count(DISTINCT geometry) AS ordered_pairs
FROM cases;

SELECT count(*) AS compressed_trials, count(DISTINCT grid) AS grid_classes FROM trials;

SELECT cadence_s, sum(weight * (start_s=0) * extreme_bound) AS aligned_distinct,
       sum(weight * (start_s=0) * extreme_bound * (old_n=new_n)) AS aligned_equal_count,
       sum(mass) AS event_origins, sum(mass * (extreme_bound=0)) AS identical,
       sum(mass * (old_n<>new_n)) AS different_count,
       sum(mass * (old_n=new_n) * extreme_bound) AS equal_count_distinct
FROM exposure GROUP BY cadence_s ORDER BY cadence_s;

-- Rebuild experimental frequencies from exact integer differences.
WITH cell AS (
 SELECT grid,signal,count(*) AS k,sum(new_sum*old_n<>old_sum*new_n) AS mean_changed,
        sum(new_max<>old_max) AS max_changed
 FROM paired GROUP BY grid,signal
)
SELECT cadence_s,signal,round(100*sum(1.0*mass*mean_changed/k)/sum(mass),6) AS pct_mean,
       round(100*sum(1.0*mass*max_changed/k)/sum(mass),6) AS pct_max
FROM cell JOIN exposure USING(grid) GROUP BY cadence_s,signal ORDER BY cadence_s,signal;

-- A lone peak on the departing point in Cancun.
SELECT c.zone,c.start_date,c.previous,c.version,p.old_n,p.new_n,p.shared_n,
       p.delta_sum,p.delta_mean,p.delta_min,p.delta_max
FROM cases c JOIN paired p USING(geometry)
WHERE c.zone='America/Cancun' AND c.start_date='1983-01-04' AND p.cadence_s=3600
 AND p.start_s=0 AND p.signal='pulse' AND p.phase=5;

-- Two different hourly offset classes in Niue.
SELECT start_s,until_s,old_n,new_n,shared_n,mean_bound_num,mean_bound_den
FROM grids JOIN cases USING(geometry)
WHERE zone='Pacific/Niue' AND start_date='1970-01-01' AND cadence_s=3600 ORDER BY start_s;

-- Effect of sampling offset on sharp bounds for a bounded series.
SELECT cadence_s, max(mean_bound_num*1.0/mean_bound_den) AS largest_mean_bound,
       max(sum_bound) AS largest_sum_bound FROM grids GROUP BY cadence_s ORDER BY cadence_s;
