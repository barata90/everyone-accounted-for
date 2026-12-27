# Report designs for Workday

Thirteen reports, fifteen calculated fields, two discovery boards and six metrics, written down so that a colleague can type them in without asking.

| File | What it holds |
| --- | --- |
| [`reports.yml`](reports.yml) | For each report: the question it answers, type, data source, fields, prompts, filters, security domain and the day on which it runs |
| [`calculated-fields.yml`](calculated-fields.yml) | For each field: function, setup, and an example with its result. Use a field only after the example came out as written |
| [`boards.yml`](boards.yml) | Two discovery boards, and six metrics with a target and a next step |
| [`settings.yml`](settings.yml) | The settings that change a headcount without anybody noticing, such as the one for people who leave on the last day of a month |

All of it is also in one [Excel file](../site/public/files/report-designs.xlsx), and one design after the other on [the page about the systems](https://everyone-accounted-for.vercel.app/systems#workday).

The names of fields and functions follow the public guides of Workday and of universities that publish their own. Names can differ between tenants, so compare them before you start. Nothing here was typed into a real tenant, because there is no public one.
