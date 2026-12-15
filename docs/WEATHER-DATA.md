# Reproducing the weather study

[Study](WEATHER.md) · [Station roster](../observations/stations.csv) · [Source pins](../observations/sources.json) · [Licence and attribution](../observations/NOTICE.md)

## Selection and source chain

The [Meteostat station catalogue](https://meteostat.net/docs/data/weather-stations) was inspected by name, identifier and time zone. The fixed roster contains 25 station IDs mapped to historical change events. It is an exploratory selection, not a census. Leading zeros matter. We kept one selected Iqaluit series and did not combine overlapping station identifiers to increase completeness. We retained catalogue name and time zone without importing coordinates. In 23 cases the study zone is the catalogue value. For two stations we used the explicitly named tzdb zone for the site. The comparison in the study includes an exact-match sensitivity check.

| Station | Listed | Assigned | Basis |
|---|---|---|---|
| 89611 Casey | Antarctica/Davis | Antarctica/Casey | Named entry for Casey in the 2026f representative roster |
| 94998 Macquarie Island | Australia/Hobart | Antarctica/Macquarie | Named entry for Macquarie Island in the same roster |

The roster can be checked against the `zone1970.tab` member of the [2026f release](https://data.iana.org/time-zones/releases/tzdata2026f.tar.gz). The member digest is preserved in [the snapshot](../input/snapshot.json). A present-day station name and zone assignment may be imperfect historical proxies.

For each selected identifier, every changed date in the fixed revision study enters the candidate list. We request the union of nominal UTC hours in both reference windows, including any applicable neighbouring years. The final manifest covers 147 necessary station-years. Of these, 91 annual files were available and 56 returned HTTP 404 at acquisition. A missing file is evidence of an unsuccessful lookup only. We preserve the failures in the manifest and the corresponding missing hours in the coverage calculation. Of the 91 files, 86 supply at least one retained reading.

The study uses [Meteostat's redistributed annual station CSVs](https://meteostat.net/docs/data/timeseries/hourly). We read the UTC calendar fields and the `temp` and `temp_source` fields. We retain nonempty `isd_lite` temperatures only. [Provider list](https://meteostat.net/docs/providers) · [Units and UTC](https://meteostat.net/docs/formats) · [Quality and models](https://meteostat.net/docs/quality). No model data are substituted. The source audit counts 10,208 DWD MOSMIX and 16 reanalysis values excluded within requested hours. The retained file contains 159,964 unique station-hour labels from 20 stations. The 694,387 requested station-hour keys count each UTC slot once per station, even where the two windows overlap.

The adapter uses decimal arithmetic to convert Celsius to tenths. Duplicate accepted station hours, unexpected schema, source year mismatches, non-tenth values or temperatures outside a broad review range of −90 to +60 °C stop extraction. The retained range is −33 to +42 °C. No local interpolation, station merging, temporal smoothing, lapse-rate correction or outlier replacement is applied. A provider tag does not certify each observation's accuracy. See the [NOAA ISD Lite technical document](https://www.ncei.noaa.gov/pub/data/noaa/isd-lite/isd-lite-technical-document.pdf).

## Files and units

The [SQLite database](../release/weather/weather.sqlite) and [tables](../release/weather/) are supplied alongside the station-hour [input CSV](../observations/temperature.csv).

- `stations` lists names, the metadata zone, the zone used for the analysis and the assignment method. `readings` holds signed integer hours since 1970-01-01 00:00 UTC and signed tenths of °C. Both use text station keys.
- `targets` contains the addressable station-date revisions. Join by station, day and new version. The block key links to the historical ledger. Base hour is UTC midnight on the date label. The windows use signed seconds relative to that midnight. Start is included. End is excluded.
- `pairs` adds step_h of 1, 3 or 6. old_n and new_n count scheduled points. shared_n counts the intersection. missing_n counts absent readings in the union. The six old/new aggregate columns hold integer sums, minima and maxima in tenths. Divide sums by ten and the relevant sample count for the two means. The exact mean change in °C is delta_num / delta_den. These eight fields are empty for incomplete pairs.
- `comparisons` adds metadata and normalized differences. `complete` restricts it to complete pairs. `matched` uses the hourly-complete sample on every schedule. `bound_c` uses the observed union range and set overlap. `distinct_points` concerns set membership. `equal_count` concerns cardinality.
- `contrasts` restricts the population to different scheduled sets and separates complete, edges and unknown status. The fraction num / den is a mean difference in °C. For edges, individual means remain unidentified. `identification` reports unresolved cases and conservative lower and upper fractions. Its denominator can differ by schedule.
- `station_results`, `schedules` and `influence` give station, pooled and leave-one-station-out measures. The CSV `matched_summary.csv` reports the common hourly sample. `mae_c` is the mean absolute difference between releases, with no assumed ground truth. No schedule should be pooled with another.
- The reader exports one date at a time with a row for each scheduled UTC label in the union. Each row records membership, source credit, licence and changes. Missing temperatures remain blank. These audit files have a different schema from the complete-series importer in study 03.

## Checks

From the root directory run

~~~sh
python tools/weather_source.py
python tests/weather_test.py
python tools/build.py build
~~~

The verified normalized inputs suffice offline. A second method checks the UTC labels, membership, raw aggregates, missingness, differences, cancellation rule and bounds. It also compares the hourly sets against the frozen laboratory. Run [these queries](../replication/weather.sql) against `release/weather/weather.sqlite` and compare with [the recorded results](../checks/weather-claims.txt).

The original annual archives and full station directory are not bundled. To replay extraction from separately cached copies, name available files exactly as in the manifest, for example `08509-1977.gz`. Run `python tools/weather_source.py --archive-dir PATH`. This checks both compressed and decompressed fingerprints against the frozen edition, then reproduces the input table. The roster CSV is a fixed project input. Historical 404 statuses are held fixed. Provider URLs may later change or disappear. An updated archive or repacked gzip requires review. The release was checked against the available acquisition copies. Hashes provide integrity and do not establish independent authenticity.

Weather data from Meteostat and NOAA ISD Lite. Filtered and adapted by Civil Day Atlas. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
