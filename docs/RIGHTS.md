# Rights and provenance

**Review date 15 December 2026 · edition 1.2.0**

This package is a private distribution. No public deposit, registration, attribution agreement, licence request or institutional endorsement has been made. The intended publication terms for original contributions are MIT for software and documentation and CC0 1.0 Universal for the calendar, historical comparison and synthetic datasets. Study 04 and the original empirical contributions in studies 05, 06, 07, 08 and 09 carry CC BY 4.0 terms. Direct Canadian observations retain the Open Government Licence – Canada. The rights holder controls the decision to publish under those terms. CC0 is intended to be irrevocable once applied. Nothing here purports to relicense third-party material.

## Upstream decision

The calendar uses the [IANA timezone database, 2026f](https://data.iana.org/time-zones/releases/tzdata2026f.tar.gz). Its [release-specific notice](https://data.iana.org/time-zones/tzdb-2026f/LICENSE) states that the files are in the public domain, with three named code exceptions if present. None of `date.c`, `newstrftime.3` or `strftime.c` is used. The [notice is preserved verbatim](../input/LICENSE.iana). The embedded dataset can be rebuilt offline without a portal account, API token or further permission request under the published terms reviewed for these inputs.

Only nine rule and link files, the zone1970.tab identifier column, the release designator and the notice enter the extraction. The adapter removes comments and blank lines from rule inputs and retains the machine-readable records and their ordering. Identifiers are sorted. Coordinates, territorial codes, personal correspondence, cited third-party publications and the source archive itself are absent. The offset and mask tables, civil-date exposure measures and sampling distributions are computed by the project.

## Historical comparison

The revision study uses 33 releases from [2020a](https://data.iana.org/time-zones/tzdb-2020a/LICENSE) through [2026f](https://data.iana.org/time-zones/tzdb-2026f/LICENSE) of the same IANA database. Each archive was read from the [official index](https://data.iana.org/time-zones/releases/). The licence files are byte-identical across the sample. The three exceptions are absent from the retained material. The same identifier-only and comment-removal policy applies to each release. The rights basis for retained records is the upstream public-domain notice. The extraction uses public files with no registration, correspondence or application step.

[Archive pins](../history/sources.json) · [Original member and transformed rule hashes](../history/rules.json) · [Input fingerprints](../history/lock.json) · [Replay checks](../checks/history-source.txt). Checksums record integrity from initial acquisition. They do not authenticate an independent publisher. All upstream notices are represented by the identical copy in `input/LICENSE.iana`. The calendar readers embed that copy. This calendar layer excludes basemaps, boundaries and coordinates. The empirical layers include site coordinates with separate source credits.

## Calendar archive SHA-256 for 2026f

~~~text
01b4a91cec5167ed48c11e8ab78f2048cead78ce94b0cafcad0ae8c5a3044d3d
~~~

The release archive and the rolling download from IANA returned identical bytes during preparation. Both endpoints are operated by the same provider. No claim of independent authenticity verification or signature validation is made. [Source manifest](../input/snapshot.json) · [Extraction tool](../tools/snapshot.py).

## Release boundaries

| Material | Basis and handling |
|---|---|
| IANA source records and notice | Public domain under the versioned notice. Retain the notice and edition for reproducibility |
| Original Rust, Python, HTML, CSS, JavaScript, SQL and documentation | [MIT licence](../LICENSE). Preserve the notice with software copies. The standalone reader embeds it |
| Study 09 benchmark | [Benchmark notice](../benchmarks/NOTICE.md). CC BY 4.0 for applicable empirical contributions. Keep source credits and the change description with extracts |
| Study 08 survey | [Survey notice](../inference/NOTICE.md). CC BY 4.0 for weather and catalogue inputs and applicable project data rights. Preserve service and provider credits |
| Study 07 gridded weather and derivatives | [Measurement notice](../physical/NOTICE.md). CC BY 4.0 with source credits, service versions, change descriptions and the Copernicus disclaimer |
| Study 06 archive, observations and reader | [Archive notice](../depth/NOTICE.md). CC0 for original calendar comparisons, CC BY 4.0 for weather data and empirical results. Documentary sources linked for verification |
| Study 05 data and reader | Keep [the coverage notice](../coverage/NOTICE.md). CC BY 4.0 for Meteostat, DWD and applicable project contributions. Open Government Licence – Canada for direct ECCC information |
| Study 04 weather inputs, empirical databases, tables and weather data in the reader | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain the [attribution notice](../observations/NOTICE.md) and mark modifications |
| Original data for studies 01–03, including corresponding reader data | [CC0 1.0 Universal](../licenses/CC0-1.0.txt) for the publisher's applicable rights. [Deed](https://creativecommons.org/publicdomain/zero/1.0/). Scholarly citation is requested |
| Linked standards and research | Bibliographical references and links only. No imported tables, diagrams or scans |
| Compiler, interpreter, zic, SQLite engine, DuckDB, Playwright and Chromium | External tools. No binaries, wheels, packages, browser files or runtime libraries distributed. Review separately if repackaging them |
| Interface assets | Original inline SVG and CSS. Inter and JetBrains Mono are bundled in `release/fonts` under the SIL Open Font License 1.1, with both licence texts. No external images, fonts, tiles, analytics or remote APIs |

No user observations, tracking or contact information are required. The local inspector performs calculations in the browser. The audit program reads only the user-selected CSV and local database. Only explicit source acquisition commands download source archives. External links contact their own sites when followed.

## Laboratory inputs and local files

The third study reuses the reviewed change ledger. The constant, two triangles, peak and dip are project-generated sequences. The included Cancún series and its results are synthetic. The trial records and analytical outputs follow the original-data terms in the table. No new third-party source, observed sensor dataset or external asset has been added. No request to a data provider is part of this workflow.

The optional CSV comparison tool processes a file locally. The project makes no claim to a researcher's observations and applies no licence to those inputs. Any publication of user-supplied measurements or results must respect the user's own applicable terms. Avoid placing private series in a public repository.

## Weather study

The fourth study adds a separate rights layer. We use [Meteostat's redistributed station series](https://meteostat.net/docs/data/timeseries/hourly) and [directory](https://meteostat.net/docs/data/weather-stations). The [provider licensing page](https://meteostat.net/docs/license) applies CC BY 4.0 to Meteostat redistribution. It calls for credit to Meteostat and its providers. [Terms](https://meteostat.net/docs/terms) · [Legal code](https://creativecommons.org/licenses/by/4.0/legalcode.en). This review concerns the files redistributed by Meteostat. It does not extend to downloads from other sources or imply Meteostat owns individual station observations.

The workflow uses public station dumps with no account, access key, application or correspondence. The retained measurements are attributed to Meteostat and NOAA ISD Lite. The [weather notice](../observations/NOTICE.md) records transformations and licence links. Preserve it with exports and keep the weather component separate when labelling datasets. Do not describe the entire package as CC0. The weather reader credits both providers, and its CSV export carries attribution and modifications. This edition is a research instrument. It is unsuitable for operational or safety decisions. The source pages and licence scope must be reviewed afresh before changing suppliers.

## Maintenance rule

A changed upstream hash stops the refresh. For another edition, check the exact notice, named exclusions, active input list and licence scope again. Document changes before updating the pin. New datasets, bundled dependencies, hosted collection of user inputs and external assets are outside this review. No blanket assurance about all jurisdictions, future terms, trademarks or hosted services is given.

## Coverage and archive checks

The [coverage notice](../coverage/NOTICE.md) and [source register](../coverage/sources.json) identify the direct Canadian and German sources and the redistributed station records. The Canadian [catalogue record](https://open.canada.ca/data/en/dataset/df2e6e1a-6057-4c4d-a509-94aa57705a8c) identifies the Open Government Licence – Canada. Preserve the required statement and credit the provider. Direct German inputs follow the [DWD CDC terms](https://opendata.dwd.de/climate_environment/CDC/Terms_of_use.pdf). For Meteostat redistribution, preserve attribution to [Meteostat and its providers](https://meteostat.net/docs/license). Identify modifications and keep links to the terms. Provider names are used solely for attribution.

The study used public endpoints without applications or correspondence. No institutional logos or proprietary base maps are included. The software licence and the CC0 dedication for the first three study datasets do not replace the source terms for either weather study. The citation file lists licences for project data contributions only. This register records the review for the pinned edition and does not guarantee rights in other versions or downstream combinations.

## Long archive

The [219-release manifest](../depth/iana.json) identifies every input archive and the selected members. See the [IANA database history and status](https://www.iana.org/time-zones/tz-link). The new layer includes computed facts and identifiers. Older packages vary in their notices. No earlier code, source commentary or maps have been copied into this addition.

The [weather register](../depth/weather.json) covers 48 requested station-years from the same Meteostat distribution channel reviewed in study 04. Keep the [study 06 notice](../depth/NOTICE.md) with the reader, database and empirical outputs. Preserve credits to Meteostat and NOAA NCEI ISD Lite and state subsequent changes. Documentary checks include links, original summaries and numerical hypotheses. No publisher documents are distributed. The optional download utility contacts public IANA and Meteostat endpoints without an account or application. The standard study is offline. The register is specific to this edition.

## Study 07 gridded weather

The [notice](../physical/NOTICE.md) accompanies original responses and analytical outputs. Keep the [Open-Meteo link](https://open-meteo.com/) visible beside displayed data. Preserve the NASA Langley POWER project, funding, service version and access date as well as the ERA5 DOI, modification statement and Copernicus disclaimer. The [POWER guide](https://power.larc.nasa.gov/docs/referencing/) requests notification of publication and redistribution. We treat this as a request for scientific communication. No notification has been sent. The [Open-Meteo data licence](https://open-meteo.com/en/licence) and [live API service terms](https://open-meteo.com/en/terms) have distinct scopes. The free service is for non-commercial use. This package includes no live service client or API keys. Reproduction uses the bundled responses. Consult the linked terms before arranging new retrievals.

## Study 08 sampling and inference

The [sampling notice](../inference/NOTICE.md) covers a copy of the study 05 Meteostat directory, a selected projection and 117 additional ERA5 responses. The [Open-Meteo link](https://open-meteo.com/) accompanies displayed results. Keep this credit visible, identify the modifications and retain the Copernicus disclaimer when exporting the research tables. The study 07 notice also applies to the paired experiments. The download manifest records the URLs for provenance. No retrieval or correspondence is needed to reproduce the release. The free service conditions apply to new requests. The selection design conveys no endorsement by the providers.

## Study 09 replication and transfer

The [benchmark notice](../benchmarks/NOTICE.md) covers 216 archived responses and empirical derivatives. The [survey notice](../inference/NOTICE.md) applies to the earlier inputs and the anchor catalogue. The compiled clock files come from 19 editions in the [IANA archive manifest](../depth/iana.json). They contain rule data compiled with zic. The three code exceptions listed in the [IANA notice](../input/LICENSE.iana) are absent.

The local reader uses the packaged data. Keep the Open-Meteo link visible with displayed weather data, preserve NASA POWER and Meteostat credits, indicate changes and retain the Copernicus disclaimer. The [NASA referencing guide](https://power.larc.nasa.gov/docs/referencing/) requests notification of publication and redistribution. No notification was sent. The [API service terms](https://open-meteo.com/en/terms) apply separately to any future retrieval. The offline tests do not call these services.
