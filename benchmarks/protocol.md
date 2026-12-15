# Study 09 · Locked evaluation plan

14 December 2026. Internal plan written before requesting new outcomes. No external registration. We know the study 07 and 08 results. The split is geographical by exact IANA identifier.

Take all eligible study 08 frame units whose identifier never entered the study 07 primary roster or the study 08 draw, across all years. Keep the same coordinates, eligible dates, early editions and 2026f. Use every qualifying year. No substitution. Record any retrieval failure and withhold complete-frame claims if any pair is missing. Freeze the request list before acquisition. Use ERA5 via Open-Meteo and NASA POWER corrected precipitation in UTC. Daily amounts are sums of complete intervals. A wet day has at least 1 mm.

1. Calendar invariant. Reconstruct daily UTC hour membership by forward conversion with independently compiled slim TZif files and Python ZoneInfo for study 08 and the new evaluation dates. Require exact agreement for both editions. Keep offsets and observations on a POSIX axis.
2. Arithmetic invariant. Require the independent Rust aggregation and Python raw-source replay to agree on every total and all threshold flags. Recheck all original public study 08 daily rows and the weighted estimate.
3. Transfer check. Compare the new ERA5 wet-switch fraction with the original study 08 nominal 95% design interval, inclusive. Treat this as a descriptive benchmark. The original interval is not a prediction interval for excluded zones.
4. Directional replication. POWER should change more rain totals than ERA5, both before and after rounding individual POWER hours to the nearest tenth of a millimetre, with ties upward. Report both checks independently.
5. Event agreement. Among location-dates flagged for a wet switch by at least one product, expect fewer than half to be flagged by both. Report the intersection, union and directions. If the union is empty, mark this test undefined.

Report date-weighted values first. Check equal-zone weighting, deleting one zone at a time, threshold sensitivity at 0.5, 1, 2, 5 and 10 mm and an intentionally incorrect ERA5 clock convention. Treat these as diagnostics. Do not use weather acceptance criteria as software exit conditions. Neither product is a truth label. Keep source credits in the distribution.
