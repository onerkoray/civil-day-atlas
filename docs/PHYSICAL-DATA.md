# Study 07 field guide

[Research note](PHYSICAL.md) · [Design](../physical/design.md) · [Source register](../physical/sources.json) · [Notice](../physical/NOTICE.md) · [SQLite](../release/physical/physical.sqlite) · [SQL](../replication/physical.sql)

## Inputs and hour conventions

The [location table](../physical/sites.csv) uses text identifiers from the study 06 catalogue. The key is (site, year). Region values are study groupings. The selection counts differing daily windows in the study 06 horizon table. For each extension site, take the maximum in 2002–2009 and break ties by earliest year. The year-edge check adds [ten adjacent years](../physical/guards.csv) only for input coverage. Requested coordinates and returned coordinates need not match.

Weather data by [Open-Meteo.com](https://open-meteo.com/) and [NASA POWER](https://power.larc.nasa.gov/). See the [POWER time convention](https://power.larc.nasa.gov/docs/faqs/other/) and [Open-Meteo hourly definitions](https://open-meteo.com/en/docs/historical-weather-api). All requests use UTC. POWER specifies the RE community. Open-Meteo specifies ERA5, nearest cell and `elevation=nan` to avoid downscaling to a requested elevation.

| Field for UTC interval [t, t+1 hour) | NASA POWER | ERA5 via Open-Meteo |
|---|---|---|
| Precipitation, mm | PRECTOTCORR at t, one hour | precipitation at t+1 hour |
| Incoming shortwave energy, Wh/m² | ALLSKY_SFC_SW_DWN at t | shortwave_radiation at t+1 hour, mean W/m² times one hour |
| Pressure, hPa | PS at label t, kPa multiplied by 10 | surface_pressure at label t, hPa |

Pressure uses the arithmetic mean of labels inside each window. ERA5 labels denote instants for this variable. POWER labels denote hour starts. The result is a labelled sample statistic within each product. We make no equivalence assumption about temporal support or height across products.

The [response archive](../physical/responses.zip) holds 78 primary and 20 supporting JSON responses. The register records URLs, response metadata and raw and normalized SHA-256 digests. `physical/hourly.csv` contains 683,664 primary and 175,440 supporting product-hour records. The key is (product, site, label_hour), measured in hours since 1970-01-01 00:00 UTC. Labels retain the original convention. Numeric values are hundredths of the units above. This storage scale does not imply measurement accuracy. The build rejects incomplete inputs by digest and audits source structure on replay. The calculation requires complete coverage of the union for a given measure. No interpolation fills gaps.

## Calendar and arithmetic

[Targets](../release/physical/targets.csv) use the same early and 2026f windows as [study 06](DEPTH-DATA.md). `mid` is the nominal UTC midnight in epoch hours. Each `start:end` pair gives a half-open interval in seconds relative to that midnight. A vertical bar separates disjoint intervals. `aligned=1` means every endpoint of both windows lies on an hourly boundary. [Exclusions](../release/physical/exclusions.csv) retain both year edges and empty dates.

For a measured nonnegative amount q over one hour H, the point estimate for a window W is q times the number of overlapping seconds divided by 3,600. This assumes uniform intensity only when an hour is split. To bound the change, evaluate the coefficient 1(new) − 1(old) within H. Multiply q by its smallest and largest attainable values over positive-duration segments. Sum these bounds over hours. The same hourly mass must supply both windows. For instance, an hour split identically across the two schedules has zero possible change, even when each individual total is uncertain.

[Integer estimates](../release/physical/estimates.csv) store all numerators over `den`, including `old_lo`, `old_hi`, `new_lo` and `new_hi`. Interval totals use 360,000. Pressure uses 100 times the product of the two sample counts, allowing different counts. Exact integer comparisons determine changes. Human-readable CSV values and SQL averages use floating point. Use the integer fields for exact replication.

## Data dictionary

The [release directory](../release/physical/) contains CSV exports and one SQLite file. Start with `main`, keyed by (site, day, product, metric), 32,790 primary records. Values and differences use the units above.

| Relation | Interpretation |
|---|---|
| `targets`, `exclusions`, `sites` | Input coordinates, dates, edition labels and unpaired dates |
| `estimates`, `panel` | Numerical evidence, including the deliberately misaligned ERA5 measures suffixed `_naive` |
| `main` | `old_value` early, `new_value` reference, `delta` reference minus early, `direction` −1, 0 or 1. `missing` counts absent inputs |
| `main` flags | `changed` means nonzero point estimate of the change. `definite` means the difference interval excludes zero. `uncertain` means its endpoints differ. These flags are not complements |
| `wet_switch`, `wet_definite` | Rain only. A switch changes membership in the inclusive 1 mm class. A certain switch requires one window's lower bound at least 1 and the other upper bound below 1 |
| `summary`, `by_site` | Stratified counts and mean absolute difference (`mae`). `screened` counts candidate pairs after the calendar screen, `n` counts evaluable pairs |
| `paired`, `concordance` | Common whole-hour dates. `same_sign` includes two zeroes. `opposite` requires two nonzero, opposing changes |
| `temperatures`, `matched` | Study 06 complete hourly temperature comparisons joined on site and date. `has_temp` and `temp_changed` keep absence separate from equality |
| `label_test`, `label_summary` | ERA5 correct versus deliberately shifted interval assignment. Decision compares any change, direction includes zero, wet compares the presence of a 1 mm crossing |
| `resolution` | Exploratory comparison after rounding each POWER precipitation hour to 0.1 mm, with half ties upward |
| `thresholds`, `wet`, `crossings`, `sweep` | Full-hour dates and seven thresholds in hundredths of a millimetre. Movement is +1 entering wet, −1 leaving wet, 0 otherwise. Crossings retain the union of flagged dates |
| `year_edges` | Exploratory 28 dates, two products, three measures. Kept outside all primary summaries |

## Offline verification

From the extracted project root, run the following with standard Python. No keys, accounts or requests to providers are needed.

~~~sh
python verify.py
python tools/physical_source.py --bundled
python tests/physical_contract.py
~~~

The Python oracle uses quarter-hour cells after checking that every relevant endpoint is divisible by 900 seconds. It compares exact fractions with the [Rust kernel](../src/bin/physical.rs). The 43,944 checks cover eight estimates per main and year-edge date, including two deliberately shifted measures. The threshold panel has 4,587 × 7 = 32,109 rows. See [checks](../checks/physical.txt) and [query output](../checks/physical-claims.txt).

For original responses held separately use `python tools/physical_source.py --archive-dir PATH --strict-bytes`. Without strict mode the tool reports byte differences while still requiring pinned data and selected metadata. The [build protocol](REPRODUCE.md) reruns the study from normalized inputs. File hashes check integrity within the package. Independent publisher authentication and independent meteorological validation remain outside these tests.
