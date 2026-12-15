-- Read-only queries for release/depth/depth.sqlite
SELECT status,count(*) AS identifiers FROM cohort GROUP BY status ORDER BY status;

SELECT count(*) AS stable_identifiers,sum(ever>0) AS affected,sum(ever) AS ever_revised,
sum(endpoint) AS endpoints,sum(returned) AS reverted,sum(changes) AS revisions FROM paths;

SELECT count(*) AS transitions,sum(changed>0) AS active,sum(changed) AS changes,
sum(membership) AS same_length,sum(changed-membership) AS different_length FROM steps;

SELECT * FROM paths ORDER BY returned DESC,ever DESC LIMIT 6;

SELECT sum(tested) AS n,sum(early_diff) AS early,sum(late_diff) AS later,
sum(resolved) AS early_only,sum(persistent) AS both,sum(introduced) AS later_only FROM yearly;

SELECT * FROM segments WHERE early_window=reference_window ORDER BY zone,start_date;

SELECT * FROM prefixes ORDER BY prefix;

SELECT zone,sum(late_diff) AS residual FROM horizons GROUP BY zone ORDER BY residual DESC,zone LIMIT 6;

SELECT zone,sum(early_diff) AS early,sum(targeted) AS targeted,sum(complete) AS complete,
sum(changed) AS changed FROM weather WHERE step_h=1 GROUP BY zone ORDER BY zone;

SELECT step_h,sum(targeted) AS targeted,sum(complete) AS complete,sum(changed) AS changed
FROM weather GROUP BY step_h ORDER BY step_h;

SELECT count(*) AS complete,sum(delta_num<>0) AS changed FROM contrasts
WHERE zone LIKE 'Africa/%' AND step_h=1 AND delta_num IS NOT NULL;

SELECT * FROM timing ORDER BY step_h,origin_h;

SELECT zone,count(*) AS probes,min(edition) AS first_flag,max(edition) AS last_flag
FROM probe_flags GROUP BY zone ORDER BY zone;

SELECT * FROM diagnostics ORDER BY sample;

SELECT zone,start_date,end_date,publisher,expected_min,observed_min,agrees
FROM evidence ORDER BY zone,start_date;
