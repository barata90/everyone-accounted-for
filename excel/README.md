# Excel tools

| File | What it does |
|---|---|
| [`compare-two-lists.xlsx`](../site/public/files/compare-two-lists.xlsx) | Paste two lists. Formulas give every difference a reason |
| [`compare-lists.ts`](compare-lists.ts) | The same work as an Office Script. A flow can start it when both lists have arrived |
| [`compare-lists.pq`](compare-lists.pq) | The same work in Power Query, for lists that come from files or from a system |
| [`headcount-pack.xlsx`](../site/public/files/headcount-pack.xlsx) | The monthly pack for leaders. Choose a unit and a month |
| [`test-script.xlsx`](../site/public/files/test-script.xlsx) | 21 tests for a new or changed report, and an empty script |
| [`report-designs.xlsx`](../site/public/files/report-designs.xlsx) | The Workday designs, ready to be typed in |

The script is tested with an invented workbook (`tests/js/office-script.test.mjs`), and Microsoft's own parser reads the query.
