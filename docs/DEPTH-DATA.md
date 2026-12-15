# Study 06 protocol and data dictionary

[Research note](DEPTH.md) · [Offline dashboard](../release/Archive.html) · [Data terms](../depth/NOTICE.md) · [SQL](../replication/depth.sql)

## Three source layers

**Rules.** We selected the 186 [IANA archive](https://data.iana.org/time-zones/releases/) files matching `tzdata20[01][0-9][a-z]+.tar.gz` with the suffix anchored and dots literal. We joined them to the 33 pinned archives in study 02 and verified their shared hashes. This is an archive of available numbered releases. Missing alphabetic suffixes are not filled. The [manifest](../depth/iana.json) preserves release and input-member SHA-256 digests and roster counts. Edition order follows year and suffix. File server modification dates can reflect later repackaging.

Study 06 uses `zone.tab` in all editions because the earlier series predates `zone1970.tab`. Study 02 remains on its original roster. Consequently the two studies have different units, identifiers and observation periods. Do not concatenate their counts. Across the long series there are 88,570 edition-identifier keys, 468 distinct identifiers and 1,012 distinct profiles of offset and unspecified-time intervals. No inferred matches bridge name changes.

**Weather.** The [roster](../depth/stations.csv) uses station identifiers and directory names from the [Meteostat catalogue](https://data.meteostat.net/stations.parquet) pinned in [study 05](../coverage/sources.json). The exploratory design follows Cairo, Casablanca, Khartoum and Tripoli for 2010–2019 and eight selected station-years outside Africa. Sites were selected by locality and time zone, without probability weights. A listed identifier applies to every date in that station-year. No historical station relocation is inferred.

The [weather register](../depth/weather.json) records all 48 requests. There were 47 successful responses and one HTTP 404 for station 62010 in 2016. Three successful responses yielded no retained readings. We keep only nonempty temperatures labelled `isd_lite`. The [normalized data](../depth/hourly.csv) contain 246,565 observations with station as text, integer hours since 1970-01-01T00Z and integer tenths of a degree Celsius. Missing readings remain absent. Apparent precision is limited by the source, as [study 05](COVERAGE.md) shows. This sample shares a source with earlier studies.

**Documentary checks.** The [citation register](../depth/evidence.csv) lists two UTC dates per claim and the expected difference between their noon offsets in minutes. The direction is end minus start. The selected intervals bracket a documented event or a period without a scheduled shift. They test the net offset, not exact transition seconds. The comparison uses 2026f. The evidence register includes the Samoan ministry report, a Fiji gazette order, Brazil's ministry FAQ, technical support articles and a secondary chronology. See also [Brazilian Decree 9,772](https://www.gov.br/mme/pt-br/acesso-a-informacao/legislacao/decretos/2019-1/decreto-n-9-772-2019.pdf). A planned change, actual observance and software implementation can diverge. Evidence was read on 14 December 2026. Referenced pages may change. No publisher text or screenshots are archived.

## Compiling the time rules

The [source adapter](../tools/depth_source.py) reads nine rule files and `zone.tab`. It never runs archive scripts. The primary recipe uses the [same bounded compiler](../tools/snapshot.py) as the earlier calendar, with fat TZif files, a leap-free POSIX axis and a three-day guard around 1970–2025. Current zic rejects historical even/odd year predicates. For the AS rule spanning 1990–1994 the adapter expands even to 1990, 1992 and 1994, odd to 1991 and 1993. It refuses other unsupported predicates. Compiler warnings about historical abbreviations are retained during replay. The markers `___`, `zzz` and `-00` denote unknown intervals. Dates touching the conservative UTC-day guard around an unknown span are masked.

The [profile roster](../depth/roster.csv) maps edition and identifier to integer profile. [Periods](../depth/periods.csv) and [masks](../depth/masks.csv) are half-open intervals of POSIX seconds. The Rust [window kernel](../src/bin/revisions.rs) projects each distinct profile into UTC intervals for all 18,262 dates from 1970 through 2019. An interval `a:b` contains a and excludes b. Coordinates are seconds relative to UTC midnight of the labelled date. A vertical bar separates disconnected components, `skipped` denotes an empty date and `NA` denotes uncertainty. `windows.csv` stores runs with an exclusive upper day ordinal.

A second compilation reads the same pinned rules with unbounded slim zic and Python ZoneInfo. Distinct binary/profile combinations are probed at each bounded period's first, middle and last seconds and around mask boundaries. Discrepancies are expanded back to edition and identifier keys. We additionally read the bounded binary with ZoneInfo at each flagged point. Both compilations use zic and the same compatibility expansion. The method tests representation sensitivity and parser agreement at selected points. It cannot prove the absence of short unobserved transitions or supply independent evidence of historical practice. The [flag table](../depth/probe_flags.csv) pins this diagnostic for the standard build. Its rows are never used to change the primary observations.

## Analytical tables

The [database](../release/depth/depth.sqlite) contains the following relations. Summaries are also exported as CSV. The full per-origin `rotations` table, underlying `targets` and `pairs` are available in SQLite.

| Relation | Key or interpretation |
|---|---|
| `cohort` | Exact identifier, number of editions and inclusion status. Require all editions and no mask during 1970–1999 |
| `ledger` | One changed interval of dates per zone and adjacent edition pair, with an exclusive end. Sum `days` for counts. A common partition can split identical neighboring changes |
| `steps` | Every adjacent pair, including zero changes. `membership` counts changed windows preserving elapsed duration |
| `paths` | Per identifier, distinct dates ever revised, different at endpoints, returned, and changes with repetition |
| `horizon_scope` | Annual union, intersection and eligible roster. Require an unmasked year in the three editions |
| `horizons` | 6,736 matched identifier-years. Earlier and later use the last available labels in y−2 and y+2, each compared with 2026f |
| `yearly` | Yearly totals. `resolved` means earlier-only disagreement, `introduced` later-only, `persistent` both. Persistent differences can change form |
| `segments` | Only spans with at least one disagreement. The three full windows remain available |
| `prefixes` | Totals by first path component of the identifier |
| `evidence` | Source links, expected and observed offset differences and agreement flags |
| `contrasts` | Zone, year, station, date, edition pair, windows, cadence, sizes, overlap, missing count and exact numerator/denominator in °C |
| `weather` | All station-years at each zero-origin cadence. A null mean absolute change indicates no complete pairs |
| `rotations` and `timing` | Per-pair and summary results at all integer-hour origins on identical complete hourly cases |
| `probe_flags` | Primary, bounded ZoneInfo and slim ZoneInfo offsets in seconds for flagged probes |
| `diagnostics` | Full sample and an exclusion of entire identifiers ever flagged, including unrelated years |

The weather analysis keeps only dates with different early and reference windows from 2 January to 30 December inclusive, excluding skipped dates. Removing year edges avoids requesting weather outside the selected file year. This filters 3,120 candidate differences down to 3,101 targets. For step k and origin r we sample UTC hours h satisfying `h mod k = r`. Every required reading in the union must exist. Daily means are unweighted sample means. The Rust kernel stores the exact fraction described in [study 05](COVERAGE-DATA.md). In the matched experiment we condition on hourly completeness before rotating the grid. The [contract tests](../tests/depth_contract.py) independently reconstruct daily paths, horizon counts and all temperature fractions.

## Reproduction

The normal [offline build](REPRODUCE.md) reads the included numerical tables, station readings and diagnostic register. To check just the released study from the project root, use the following commands.

~~~sh
python tools/depth_source.py
python tests/depth_contract.py
~~~

For optional source replay, use Linux with the recorded zic version and matching Python environment. Only the first command with `--fetch` downloads files. It refuses different content or an existing corrupt file. If the source bytes change, the bundled offline study remains usable. Without `--fetch` it checks existing files. The recorded 404 is never fabricated or retried.

~~~sh
python tools/depth_cache.py source-cache --fetch
python tools/depth_source.py --iana source-cache/iana --weather source-cache/weather
python tests/depth_reference.py source-cache/iana
~~~

The optional source check reads the successful archives and recreates the pinned numerical tables. The reference command compares flags against the distributed list. An optional second positional argument writes a new diagnostic file at a previously unused path for examining compiler differences. The primary panel is unchanged. Provider archives, external documents and developer binaries are excluded from the ZIP. [Review the rights register](RIGHTS.md) before redistribution.
