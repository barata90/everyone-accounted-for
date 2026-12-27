# The dashboard, made with NusaBI

[NusaBI](https://everyone-accounted-for.vercel.app/report?new) is my own version of Power BI. I built it alone, and I am still developing it. It runs in the browser, has its own data model and a formula language close to that of Power BI, and needs no licence. [Its code](https://github.com/barata90/NusaBI) has its own repository.

| File | What it does |
| --- | --- |
| [`tables.py`](tables.py) | 24 tables from the results, with small groups put together |
| [`report.py`](report.py) | 82 formulas, 12 pages, 21 rules for the data and one example of a role. The Power BI project is written from the same file |
| [`meaning.py`](meaning.py) | What every number and every column means. The program stops when a meaning is missing |
| [`embed.py`](embed.py) | Puts NusaBI and the report into the site, under `/report` |
| [`team.py`](team.py) | Puts the 24 tables into a PostgreSQL database and writes the settings for the server of NusaBI: the dashboard behind a sign-in, with one role that sees only its own department. The pictures of [NusaBI for a team](https://everyone-accounted-for.vercel.app/nusabi#team) come from it |
| [`about.py`](about.py) | Counts the charts, functions and tests of NusaBI for the page about it |

`python -m nusabi.report` writes the report again. `python -m nusabi.embed path/to/NusaBI/dist` needs a build of NusaBI: `NUSABI_BASE=/report/ VITE_DUCKDB_URL=/duckdb npx vite build` in its repository.
