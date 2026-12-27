# Decisions, and why

Each decision says what I chose, what I did not choose, and when I would change my mind.

## Follow people, not totals

A total can be right while two mistakes cancel each other. So the check follows every record from one month to the next and gives every difference one reason.

The public files have no employee number. Records are compared by thirteen facts that rarely change from month to month: unit, service date, job, education, pay plan, grade, step, age group, veteran status, tenure, type of contract, working time and supervisor role. How many people are found again in each round is counted in [people/quality.py](../people/quality.py), and the page [Method](https://everyone-accounted-for.vercel.app/method) shows the result and its limits.

I would change it as soon as a real employee number is there. Inside a company it is.

## One fixed order for the reasons

A person can fit two reasons, for example "moved" and "back in the file". The order decides, so that everybody is counted once. Certain records come first, assumptions come last.

## Limits of 0.5% and 1%

They come from the history, not from a rule book: in 171 of 184 months the difference was within half a percent. Above that a note is needed, above one percent the number stops. A company with 500 people needs other limits, because one person is already 0.2%. There I would start with a number of people instead of a share.

## Fewer than ten people are never shown

Not on a page, not in a file, not in an export. Small numbers of a department are put together, so that the sum stays right and no line can be worked out. Many statistical offices use limits between three and ten. I chose the strict end because the data can be combined with other public lists.

## A best estimate next to the number

When a file arrives late, the reported number is right as a report and wrong as a headcount. So I show both. The estimate adds people who were missing and came back within three months, and takes away people who are counted twice. It is an estimate, and the page says so.

## The simple rule for the question desk

I tested two rules on 30 mornings. Of the 20 cases that my rule puts first, 94.7% were late in the end. With the rule "oldest case first" it is 92.5%, and of all open cases 67.7%. I recommend the simple one to start with. It needs no calculation, and everybody understands it.

## No server

All pages are files. The browser calculates with DuckDB. That costs nothing, cannot be overloaded, and nothing that a visitor types leaves the device. The price is a first download of about seven megabytes for the report builder, and no sign-in for readers.

## One definition for two tools

Tables, measures and pages are written once, in [nusabi/report.py](../nusabi/report.py). NusaBI and Power BI get their files from it. A change in one place reaches both.

## Flows as code

A flow that was clicked together can only be tested by hand. These flows are written by [a short program](../power-platform/build.py), so the same check for "nobody answered" is in every place where it belongs, and tests can follow each path in a second.

## Data of the United States government

It is the largest set of real staff records that anybody may use: every employee, every month, with joining and leaving records. HR departments of companies do not publish such data. The structure is the same: people, units, jobs, pay, moves.
