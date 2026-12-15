# Study 08 sampling protocol

Fixed before retrieval of the new weather panel on 14 December 2026. This is an internal design record. It builds on the known findings of study 07. No external registration is claimed.

Take all study 06 early versus 2026f disagreements. Exclude year edges, empty dates and partial UTC hours in that order. For each exact zone name, choose one fixed coordinate by ascending SHA-256 of anchor|zone|station from the study 05 Meteostat catalogue. No aliases or manual replacements. Keep each zone-year with eligible days and an anchor. Define strata by IANA prefix and period (2002–2009 or 2010–2019). Order units within stratum by SHA-256 of seed|zone|year with seed f80f40a211861ac2a4a73041d4bd8714 drawn from the operating system. Select the first ceil(N/5) units with a minimum of four, taking all when N is smaller. Include every eligible day of each selected unit.

Primary outcome is a switch in ERA5 precipitation classification at 1 mm inclusive. Secondary outcomes are any changed precipitation total and a calendar duration change with known census value. Use unrounded hourly API outputs at returned precision. Multiply each sampled unit total by N/n and divide the sum by the known eligible anchor-date count. Compute a stratified finite population standard error. Also report unweighted and ratio estimates. Report missingness explicitly. Do not replace failed draws or claim full-response inference if missing.

The study 07 paired product bootstrap is separate and exploratory. No generalization to global population, geographical area, local instruments or all calendar dates.
