# The dashboard, made with NusaBI

[NusaBI](https://nusabi.vercel.app) is my own version of Power BI. I built it alone, and I am still developing it. It runs in the browser, has its own data model and a formula language close to that of Power BI, and needs no licence. [Its code](https://github.com/barata90/NusaBI) has its own repository.

| File | What it does |
| --- | --- |
| [`tables.py`](tables.py) | 22 tables from the results, with small groups put together |
| [`report.py`](report.py) | 60 formulas and 9 pages. The Power BI project is written from the same file |
| [`embed.py`](embed.py) | Puts NusaBI and the report into the site, under `/report` |
| [`additions.patch`](additions.patch) | What I added to NusaBI for its last dashboards and have not merged yet: a headcount walk, moves between units, a board of checks, two groups by age, an explanation after every click, and the rule that hides small groups inside the calculation |

`python -m nusabi.report` writes the report again. `python -m nusabi.embed path/to/NusaBI/dist` needs a build of NusaBI with the additions: apply the patch to the branch `papan-baca`, then `NUSABI_BASE=/report/ VITE_DUCKDB_URL=/duckdb npx vite build`.
