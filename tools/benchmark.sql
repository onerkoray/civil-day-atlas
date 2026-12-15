CREATE TABLE paired AS
SELECT a.zone,a.day,a.old_centi e0,a.new_centi e1,p.old_centi p0,p.new_centi p1,
 r.old_centi r0,r.new_centi r1,s.old_centi s0,s.new_centi s1,a.wet_move e_move,p.wet_move p_move,
 (a.delta<>0) e_change,(p.delta<>0) p_change,(r.delta<>0) r_change,
 (r.wet_move<>0) rounded_wet,(s.wet_move<>0) shifted_wet,
 (a.wet_move<>0)<>(s.wet_move<>0) label_flip,(a.delta<>0)<>(s.delta<>0) decision_flip,
 (p.delta<>0)<>(a.delta<>0) raw_disagree,(r.delta<>0)<>(a.delta<>0) rounded_disagree,
 p.delta-r.delta rounding_term,r.delta-a.delta residual_term,p.delta-a.delta gap
FROM totals a JOIN totals p USING(zone,day,sample) JOIN totals r USING(zone,day,sample) JOIN totals s USING(zone,day,sample)
WHERE a.sample='holdout' AND a.model='era5' AND p.model='power' AND r.model='rounded' AND s.model='shifted';
CREATE UNIQUE INDEX idx ON paired(zone,day);
CREATE VIEW by_zone AS SELECT zone,count(*) dates,count(distinct substr(day,1,4)) years,
 sum(e_change) era_changes,sum(p_change) power_changes,sum(r_change) rounded_changes,
 sum(e_move!=0) era_wet,sum(p_move!=0) power_wet,sum(e_move*p_move<>0) joint,
 sum(e_move!=0 or p_move!=0) either,sum(label_flip) label_flips,
 sum(raw_disagree) raw_disagreements,sum(rounded_disagree) rounded_disagreements
 FROM paired GROUP BY zone;
CREATE VIEW pooled AS SELECT count(*) zones,sum(years) years,sum(dates) dates,
 sum(era_changes) era_changes,sum(power_changes) power_changes,sum(rounded_changes) rounded_changes,
 sum(era_wet) era_wet,sum(power_wet) power_wet,sum(joint) joint,sum(either) either,
 sum(label_flips) label_flips,sum(raw_disagreements) raw_disagreements,sum(rounded_disagreements) rounded_disagreements,
 avg(era_wet*1.0/dates) equal_era,avg(power_wet*1.0/dates) equal_power FROM by_zone;
CREATE VIEW deletions AS SELECT b.zone,(p.era_wet-b.era_wet)*1.0/(p.dates-b.dates) era_rate,
 (p.power_wet-b.power_wet)*1.0/(p.dates-b.dates) power_rate,
 (p.joint-b.joint)*1.0/nullif(p.either-b.either,0) overlap FROM by_zone b CROSS JOIN pooled p;
CREATE VIEW sweep AS WITH cuts(cut) AS (VALUES(50),(100),(200),(500),(1000)),
 flags AS (SELECT cut,(e1>=cut)-(e0>=cut) e,(p1>=cut)-(p0>=cut) p FROM paired CROSS JOIN cuts)
 SELECT cut,count(*) dates,sum(e<>0) era_wet,sum(p<>0) power_wet,sum(e*p<>0) joint,
 sum(e<>0 or p<>0) either,sum(e*p=1) same_direction,sum(e*p=-1) opposite FROM flags GROUP BY cut;
CREATE VIEW events AS SELECT zone,day,e0,e1,p0,p1,e_move,p_move FROM paired WHERE e_move<>0 or p_move<>0;
CREATE VIEW attribution AS SELECT count(*) dates,sum(decision_flip) any_flips,sum(label_flip) wet_flips,
 sum(shifted_wet) shifted_wet,sum(rounded_wet) rounded_wet,sum(abs(gap)) abs_gap,
 sum(abs(rounding_term)) abs_rounding,sum(abs(residual_term)) abs_residual,sum(gap) total_gap,
 sum(rounding_term) rounding_sum,sum(residual_term) residual_sum FROM paired;
CREATE VIEW scorecard AS
 SELECT 'transfer' test,era_wet*1.0/p.dates observed,low,high,(era_wet*1.0/p.dates BETWEEN low AND high) met FROM pooled p CROSS JOIN audit
 UNION ALL SELECT 'native',(power_changes-era_changes)*1.0/dates,0,null,power_changes>era_changes FROM pooled
 UNION ALL SELECT 'rounded',(rounded_changes-era_changes)*1.0/dates,0,null,rounded_changes>era_changes FROM pooled
 UNION ALL SELECT 'overlap',joint*1.0/nullif(either,0),null,0.5,case when either>0 then joint*2<either end FROM pooled;
CREATE VIEW shift_rates AS SELECT t.sample,s.lost,s.gained,count(distinct t.zone) zones,count(*) dates,
 sum(t.wet_move<>0) era_wet,sum(p.p_move<>0) power_wet,sum(t.delta<>0) era_changes,sum(t.zone='Antarctica/Casey') casey_dates
 FROM totals t JOIN cases s USING(zone,day) LEFT JOIN paired p USING(zone,day)
 WHERE t.model='era5' GROUP BY t.sample,s.lost,s.gained;
CREATE VIEW geography AS SELECT substr(zone,1,instr(zone,'/')-1) prefix,count(*) zones,sum(years) years,sum(dates) dates,
 sum(era_wet) era_wet,sum(power_wet) power_wet,sum(joint) joint,sum(either) either FROM by_zone GROUP BY prefix;
CREATE VIEW calendar AS SELECT edition,count(distinct zone) zones,count(*) dates,count(*)*432 probes FROM cases GROUP BY edition;
