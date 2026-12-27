# Sources

| Folder | What it holds | From | Terms |
| --- | --- | --- | --- |
| `publisher/` | Totals from the publisher's own dashboard, and the release notes, copied on 27 December 2026 | [Federal Workforce Data](https://data.opm.gov), U.S. Office of Personnel Management | Public domain |
| `history/` | My results for every unit and every month since July 2011, small enough to keep here. The monthly check compares new files with them | Calculated by `people/` from the monthly files of the same publisher | Free to use, with a link to this project |

The monthly files themselves are not in the repository. All versions together have about 37 GB. `python -m people fetch` downloads the ones that are needed, about 20 GB.

Two more sources are read by the programs and never copied here:

- [Incident management process enriched event log](https://doi.org/10.24432/C57S4H), UCI Machine Learning Repository, CC BY 4.0. Amaral, C., Fantinato, M., Peres, S. (2018).
- [Job Openings and Labor Turnover Survey](https://www.bls.gov/jlt/) and the [Consumer Price Index](https://www.bls.gov/cpi/), U.S. Bureau of Labor Statistics, public domain, read through [FRED](https://fred.stlouisfed.org).
