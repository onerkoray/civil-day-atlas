-- Run these queries against release/weather/weather.sqlite.
SELECT step_h, candidates, eligible, stations, zones, changed_mean, changed_min, changed_max, signed_c, mae_c, largest_c FROM schedules ORDER BY step_h;

SELECT step_h, count(*) n, sum(distinct_points) changed_sets, sum(delta_num<>0) changed_mean,
       round(avg(abs(d_mean)),9) mae_c FROM matched GROUP BY step_h ORDER BY step_h;

SELECT * FROM identification ORDER BY step_h;

SELECT count(*) equal_count_swaps, sum(delta_num<>0) changed_mean
FROM complete WHERE step_h=1 AND equal_count AND distinct_points;

SELECT station, day, previous, version, old_min/10.0, new_min/10.0, d_mean
FROM complete WHERE step_h=1 AND (old_min<0)<>(new_min<0);

SELECT station, day, version, missing_n, num, den, num*1.0/den AS identified_c
FROM contrasts JOIN comparisons USING(station,day,version,step_h)
WHERE station='76648' AND day='1991-10-21' AND step_h=1;

SELECT station, count(*) n, round(avg(abs(d_mean)),6) mae_c FROM complete WHERE step_h=1 GROUP BY station ORDER BY n DESC;

SELECT min(mae_c),max(mae_c),min(1.0*changed_mean/remaining),max(1.0*changed_mean/remaining)
FROM influence WHERE step_h=1;

SELECT step_h, count(*) n, sum(delta_num<>0) changed, round(avg(abs(d_mean)),9) mae_c
FROM complete WHERE assignment='exact' GROUP BY step_h ORDER BY step_h;

SELECT count(*) AS violations FROM complete WHERE abs(d_mean)>bound_c+1e-12;
