# Everyone Accounted For

**More people joined than left. The report says headcount fell.**

In September 2026, a real employer with two million people reported 7,811 fewer people than the month before. Its own records say that 22,163 people joined and 14,350 left. This project follows every record of 184 months, finds out where everybody went, and decides whether a headcount can be published.

**Open the site: [everyone-accounted-for.vercel.app](https://everyone-accounted-for.vercel.app)**

![The first page: 30,232 people disappeared from this report. Every badge is one of them.](site/public/img/card.png)

## Where to start

| You have | Open | You see |
| --- | --- | --- |
| One minute | [Start](https://everyone-accounted-for.vercel.app) | Click a group of badges and read who these people are |
| Five minutes | [Headcount check](https://everyone-accounted-for.vercel.app/check) | Any month, any unit: every reason, the decision, the note and the question to the unit |
| Ten minutes | [Dashboard](https://everyone-accounted-for.vercel.app/report) | Twelve pages in NusaBI, my own version of Power BI. Every click gets an explanation, and [Walk me through it](https://everyone-accounted-for.vercel.app/report?tour) explains a page by itself |
| A question | [Build a report](https://everyone-accounted-for.vercel.app/build) | Ask in plain English. Two million records are counted in your browser |
| A job ad | [Skills](https://everyone-accounted-for.vercel.app/skills) | Paste the ad and find a page that shows each requirement |

## What came out

| Question | Answer |
| --- | --- |
| Did headcount really fall in September 2026? | Hardly. The best estimate is 2,024,217 people, 615 fewer than in August. The file shows 2,017,021 |
| Where are the 30,232 people who disappeared? | 11,086 left, and a record says so. 6,581 were missing and came back in October. 12,565 have no record yet |
| Can the number go out? | With a note. The checks also say that the turnover of two departments has to wait |
| Do the checks work? | They were run on the first version of each file, as readers saw it on the day. In June 2026 they stop a file in which 77,743 people were missing |
| What else was wrong in the published data? | 13,027 people counted twice, leaving records that were not sent, and a retired code that made 67,231 records invalid |
| Which question comes first at the desk? | The oldest one. This simple rule finds 92.5% of the cases that end late, my own rule 94.7% |

## Made for a reporting team

| Part | What it is | How it is tested |
| --- | --- | --- |
| [Monthly check](people/gate.py) | Looks every working day for a new month, follows every record, runs six checks, writes a draft and calls a person | Two runs from nothing give the same result, in less than a minute |
| [Dashboard](nusabi/) | NusaBI, my own version of Power BI, with twelve new kinds of charts, rules for the data, a dictionary, SQL and files for PowerPoint, Excel, Power BI and dbt. A small server adds accounts, databases, comments, and new data every morning or every minute. Every chart fits a phone without extra work. I built it alone, and it is still being developed. [Compared with Power BI and Tableau](https://everyone-accounted-for.vercel.app/nusabi#compared), [NusaBI for a team](https://everyone-accounted-for.vercel.app/nusabi#team) | NusaBI has 1,279 tests of its own, and 84 more in a real browser |
| [Power BI project](powerbi/) | The same tables and formulas, and nine of the pages, written from the same definitions | Microsoft's own library reads the model |
| [Workday designs](workday/) | 13 reports, 15 calculated fields, 2 discovery boards, 6 metrics | Every calculated field has an example with its result |
| [Power Platform](power-platform/) | 3 flows, a request form, 6 lists | 30 tests follow the flows, and Microsoft's own tool packs them |
| [Salesforce package](salesforce/) | The question desk: fields, rules, queue, reports, code | Salesforce's own library reads the package |
| [Excel files](excel/) | Monthly pack, comparison of two lists, test script, report designs | 19,927 formulas without an error |
| [Training](files/) | Slides with notes, user guide, monthly guide, word list | Eight practice cases with real months |

I had no paid system for this project. The page [Workday, Power Platform, Salesforce and Excel](https://everyone-accounted-for.vercel.app/systems) says what was tested, and what is still open.

## Small groups stay hidden

No page and no file shows a group of fewer than ten people. Small numbers go into one common line, so that the sum stays right and nobody can work out a single group. The rule is one short file, [`people/privacy.py`](people/privacy.py), and tests look for exceptions in every table.

## How it is made

```text
people/           from the publisher's files to the results: follow every person, give a reason, run the checks
gate/             the drafts of the monthly check
nusabi/           the dashboard for NusaBI: tables, formulas, pages, rules and the meaning of every number
powerbi/          the same dashboard as a Power BI project
workday/          report designs, calculated fields, boards and settings
power-platform/   flows, request form and lists, with a small program that runs the flows step by step
salesforce/       the question desk as a package
excel/, files/    workbooks, guides, slides and the programs that write them
pages/, site/     the pages of the site. No server: DuckDB calculates in the browser
docs/             decisions, privacy note, messages to units, the first 90 days
tests/            rules on invented cases, every number against the data, every click in a real browser
```

## Run it yourself

The checks and the site need no download of data. Python 3.13 and Node 22:

```bash
git clone https://github.com/barata90/everyone-accounted-for
cd everyone-accounted-for
pip install -e ".[pages,files,dev]"
cd site && npm ci && npm run build && cd ..
python -m tests.serve            # the site on http://127.0.0.1:8123
python -m pytest                 # all tests, with a real browser
```

One month from the original files, about 300 MB and one minute:

```bash
python -m people.gate 202610
```

Everything since 2011, about 20 GB and one hour on two processors:

```bash
python -m people
```

## Data and limits

Staff records: [Federal Workforce Data](https://data.opm.gov), U.S. Office of Personnel Management, public domain. The people are real, and nobody is named. Desk cases: [Incident management process enriched event log](https://doi.org/10.24432/C57S4H), UCI Machine Learning Repository, CC BY 4.0. Other employers: [U.S. Bureau of Labor Statistics](https://www.bls.gov/jlt/), public domain.

The files have no employee numbers, so a person is followed by facts that rarely change. My totals match 57 of 57 figures that the publisher shows with the same definition. What nobody can know from outside is why one single person is missing. The page [Method and limits](https://everyone-accounted-for.vercel.app/method) lists what I could not check.

This is an independent study. The publishers have not reviewed it.

## Who made this

Amrin Barata, statistician with more than ten years in official statistics, and master's student in artificial intelligence. [More projects](https://github.com/barata90)

Code and texts: MIT licence. The font Mona Sans has its own licence, the SIL Open Font License.
