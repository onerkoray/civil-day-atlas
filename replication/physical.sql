-- Run on release/physical/physical.sqlite. See physical/NOTICE.md for credits.
-- Weather data by https://open-meteo.com/ and NASA POWER.
SELECT cohort, count(distinct site) AS locations, count(*) AS site_years
FROM sites GROUP BY cohort ORDER BY cohort;

SELECT reason, count(*) AS excluded FROM exclusions GROUP BY reason ORDER BY reason;

SELECT cohort,product,metric,aligned,n,changed,definite,uncertain,wet_switch,wet_definite,round(mae,6) AS mean_abs
FROM summary ORDER BY cohort,metric,aligned DESC,product;

SELECT * FROM sweep ORDER BY cohort,cut_centi;

-- Check dependence on one location. Drop all years of each site in turn.
WITH per_site AS (
  SELECT cohort,site,count(*) n,sum(power_move!=0) p,sum(era5_move!=0) e
  FROM wet WHERE cut_centi=100 GROUP BY cohort,site
), remaining AS (
  SELECT cohort,site,sum(n) OVER w - n dates, sum(p) OVER w - p power, sum(e) OVER w - e era
  FROM per_site WINDOW w AS (PARTITION BY cohort)
)
SELECT cohort,count(*) sites,min(dates) min_dates,max(dates) max_dates,
       min(power-era) min_count_gap,max(power-era) max_count_gap,sum(power=era) equal_counts
FROM remaining GROUP BY cohort ORDER BY cohort;

SELECT zone,day,power_old,power_new,era5_old,era5_new,power_move,era5_move
FROM crossings WHERE cut_centi=100 AND cohort='linked' ORDER BY day,site LIMIT 5;

SELECT * FROM concordance ORDER BY cohort,metric;
SELECT * FROM resolution ORDER BY cohort;
SELECT * FROM label_summary ORDER BY cohort,metric;
SELECT * FROM matched ORDER BY product,metric,aligned;
SELECT product,count(*) AS dates,sum(old_value>0 AND new_value>0) AS positive,
       sum(changed) changes,sum(lower_delta<>0 OR upper_delta<>0) nonzero_bound
FROM main WHERE metric='solar' GROUP BY product ORDER BY product;
SELECT zone,day,early,old_window,new_window,product,old_value,new_value,delta
FROM year_edges WHERE metric='solar' AND delta<>0 ORDER BY product;

