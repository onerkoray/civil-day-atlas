-- Run against release/history/revisions.sqlite. Each block carries n_dates logical observations.
SELECT sum(n_dates) AS eligible, count(DISTINCT zone) AS matched,
       sum(n_dates*ever_changed) AS ever_changed, sum(n_dates*ever_duration) AS ever_duration,
       sum(n_dates*(ever_changed-ever_duration)) AS membership_only,
       sum(n_dates*net_changed) AS net_changed, sum(n_dates*(ever_changed-net_changed)) AS returned
FROM panel;

SELECT count(*) AS steps, sum(changed>0) AS active, sum(changed) AS changes,
       sum(duration) AS duration, sum(membership_only) AS same_length, sum(ticks_changed) AS hourly_count_changed
FROM steps;

SELECT sum(n_dates*hidden_first) AS first, sum(n_dates*hidden_last) AS latest,
       sum(n_dates*hidden_all) AS always, sum(n_dates*hidden_any) AS ever
FROM panel;

SELECT zone,start_date,version,old_s,new_s,old_ticks,new_ticks FROM events
WHERE block IN (SELECT block FROM panel WHERE hidden_first!=hidden_last OR (ever_changed AND NOT net_changed))
ORDER BY start_date,version;

SELECT previous,version,matched,eligible,changed,duration,outside_roster
FROM pairwise WHERE outside_roster>0 ORDER BY version;

SELECT zone,eligible,changed,duration FROM pair_zones
WHERE previous='2020a' AND version='2026f' AND balanced=0;

SELECT previous,version,zone,start_date,until_date,n_dates,old_window,new_window
FROM events ORDER BY n_dates DESC LIMIT 3;

SELECT zone,count(*) AS editions,count(DISTINCT window) AS windows
FROM trajectories WHERE zone='Asia/Tehran' AND start_date<='1979-05-27'
AND until_date>'1979-05-27' GROUP BY zone;
