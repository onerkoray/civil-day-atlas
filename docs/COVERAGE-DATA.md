# Study 05 protocol and field guide

[Research note](COVERAGE.md) · [Roster](../coverage/sites.csv) · [Archive manifest](../coverage/sources.json) · [Terms and attribution](../coverage/NOTICE.md)

## Selection and identification

This is an exploratory, purposive design. The selection and rounding comparisons were not preregistered. The roster is the reproducible specification of sites. The original directory search was manual. It favored named airports, locations in revised zones with sparse coverage, available archives, and a spread of locations within each 2024 region. No selection probabilities are available.

* **O** denotes the 25 original study 04 station series. **H** adds 22 Meteostat stations in zones with historical window changes. The designation `historical` in the database means the added sites alone. The `expanded` scenario combines O and H.
* **C** denotes five direct Canadian counterparts. **D** denotes a direct German counterpart. These identifiers distinguish publication paths for the same locations. Preserve leading zeros in the source identifiers. Match the Canadian sites by published station identity, airport or locality and available identifiers. Inuvik A uses climate identifier 2202570 and airport YEV for the comparison with 71957. Similar names and identifiers cannot establish uninterrupted physical sensor identity. The `counterpart` column records the exact mapping. The `substitution` scenario removes all five O series before inserting their C counterparts.
* **G** denotes a separate 48-site experiment. We selected eight stations per broad region. Region labels are analytical strata. North America includes Central America and the Caribbean in this grouping. Two earlier sites classified by Antarctic zone identifiers are grouped as Polar. No political boundaries are used. Accra and Dakar use Abidjan, Addis Ababa uses Nairobi and Oslo uses Berlin through the IANA 2026f links for the 2024 schedule. Both listed and computational identifiers are retained. No geographical matching is performed at runtime.

## Hourly inputs

The [study 04 inputs](WEATHER-DATA.md) supply O. The new `coverage/hourly.csv` contains 618,155 unique site-hour keys. The count includes alternate archives and therefore does not count distinct physical measurements. The fields are `site`, `utc_hour` (integer hours since 1970-01-01T00Z), `tenths_c` (integer temperature in tenths of a degree Celsius) and `provider`. Time labels are nominal UTC hours. Source rounding, interpolation upstream and the true observation minute may be unknown.

| Source | Retained rows | Filter |
|---|---:|---|
| H · Meteostat | 32,274 | Nonempty `temp` with `temp_source=isd_lite` in the required union |
| C · ECCC GeoMet | 177,030 | Match climate identifier and local year, take `UTC_DATE`, nonempty `TEMP` and empty `TEMP_FLAG`, keep required hours |
| G · Meteostat | 400,072 | Nonempty `temp` in the 2024 files with a permitted source label |
| D · DWD CDC | 8,779 | 2024 UTC values of `TT_TU` for 01420, omit −999, record quality code counts |

G accepts `isd_lite`, `ghcnh`, `metar`, `eccc_hourly`, `dwd_poi` and `dwd_hourly`. Other labels are excluded. The code never fills a missing hour. Source labels alone cannot guarantee homogeneous processing. DWD's parameter metadata are checked for UTC. Canadian local-year files are joined on their explicit UTC field. An absent boundary hour would remain missing. Read the [provider guide](https://meteostat.net/docs/providers) and [hourly documentation](https://meteostat.net/docs/data/timeseries/hourly) with the [source register](../coverage/sources.json).

Of 160 station-year entries, 150 were read and 10 historical requests returned HTTP 404. A 404 is a retrieval outcome at acquisition. It does not establish that no observation ever existed. The `screen` counts precede restriction to required UTC hours. Hashes pin successful responses, directory metadata and derived files. The standard build uses the normalized tables. Full external archives and metadata catalogues are excluded.

## Window arithmetic

O, H and C inherit the [study 02 event ledger](REVISIONS.md) for 1970–2019 across 33 IANA editions. Each key combines a site, local date and newer release. `previous` identifies the earlier edition. Repeated changes remain separate. These are differences in database representations of past dates. They do not establish how clocks were actually set.

G and D use regular 24-hour dates from `tables/runs.csv` in 2026f, from 2 January through 30 December 2024 inclusive. Excluding both year boundaries protects the UTC input window. Exceptional dates are absent. The synthetic label `plus1` translates the start and end one hour later. The 24-point means differ by the incoming value minus the outgoing value, divided by 24. Both means require all 25 union readings for this protocol.

Each window is a union of half-open UTC intervals measured in seconds relative to UTC midnight of the date label. See [window encoding](HISTORY-DATA.md). The Rust weather kernel samples integer UTC hours. A pair with a missing union point has null contrasts, even if study 04 recovers a difference by cancellation. For old and new integer sums S₀ and S₁ and counts n₀ and n₁, the exact mean change in Celsius is

`(S₁ × n₀ − S₀ × n₁) / (10 × n₀ × n₁)`.

We test the numerator against zero and compare fractions by cross multiplication. Integer extrema are differenced and divided by ten. Each precision intervention rounds individual observations to the nearest whole degree before aggregation. For −0.5 °C, half away gives −1, half upward and half even give 0. For +0.5 °C, half even gives 0 and the other two give 1. Native retains the original precision. In the threshold table minima remain in tenths.

## Evidence tables

[SQLite](../release/coverage/coverage.sqlite) includes the input roster, targets, pair statistics and scenario rows. The [panel](../release/coverage/panel.csv) has 61,958 keys across the five input arms. Never pool the five arms as independent cases.

* `panel` exposes old and new windows, scheduled counts, common and missing counts, the exact fraction and changes in the mean, minimum and maximum in °C. `providers` counts distinct permitted labels present across the G union. Zero is a possible count. Blank denotes inapplicability.
* `matched` aligns C and D with the corresponding O and G targets. `same_difference` compares signed changes and `switch` compares the zero versus nonzero classification. `crosscheck` summarizes the joint pairs.
* `precision` counts shared site-hours independently of complete pairs, then compares signed mean changes only on joint pairs. `rounding.csv` pools the counts. `threshold` in SQLite holds the direct and original minimum values. `threshold_summary` separates paired and newly complete direct comparisons.
* `scenarios` includes overlapping designs. Filter by a single design. `station_table`, `regions` and `totals` report results at each aggregation level. The pooled share is the count of nonzero differences divided by complete pairs. Equal-station weighting averages site shares. Balanced weighting averages within each represented region over contributing sites and then equally over those regions. Mean absolute changes use the same weights. Empty sites have no vote. Effective sites equals 1 / Σw² using each site's share of complete pairs. This measures concentration only.
* `omitted` removes one contributing site from the pooled estimate. `sensitivity` removes one contributing region from the balanced estimate. If c of n complete pairs change among N screened, bounds are c/N and (c + N − n)/N. These bounds ignore any additional partial identification.

## Reproduction

From the package root with the distributed release present, run the following checks. Python 3.12 and Rust are used for the [full offline build](REPRODUCE.md). No network request is made by the commands below.

~~~sh
python tools/coverage_source.py
python tests/coverage_contract.py
python tools/build.py build
~~~

The [independent arithmetic checks](../tests/coverage_contract.py) use Python fractions and decimal rounding. They share the source files and window definitions with the Rust implementation. Run [the queries](../replication/coverage.sql) on the released coverage database using any recent SQLite client. Compare the [saved results](../checks/coverage-claims.txt).

Optional archive verification uses `python tools/coverage_source.py --archive-dir PATH`. Place each successful response at its manifest-relative path under PATH, preserving the original compressed bytes where applicable. The command re-extracts the readings and verifies response hashes and the derived table. It assumes the recorded 404 list, roster and metadata selections. It does not redownload catalogues or retry old failures. Upstream changes may prevent a future raw replay. A new snapshot should receive a new manifest and release identifier.
