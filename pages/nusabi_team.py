"""NusaBI for a team: what its small server adds, step by step, and what I measured. The pictures come from `python -m pages.images x team`."""

DOC = "https://github.com/barata90/NusaBI/blob/main/docs/SERVER.en.md"
START = """git clone https://github.com/barata90/NusaBI
cd NusaBI
docker compose -f server/example/compose.yaml up --build"""


def steps(f: dict) -> list[dict]:
    """The way from the first sign-in to the mail in the morning. `f` holds the facts of the dashboard."""
    return [
        {"step": "Sign in", "pic": "team-gate.webp", "alt": "The sign-in page with the name People reporting", "kind": "in", "name": "Everybody has their own account",
         "lines": ["People sign in with a password, or with the account that they already have at work, for example from Microsoft or Google.", "After five wrong tries the next one has to wait. The page can carry the colours and the font of the company, as here."],
         "todo": "Give every person their own account, even in a team of three."},
        {"step": "See what is new", "pic": "team-home.webp", "alt": "The list of reports with the date of the data, the next update and a sign for open points", "kind": "out", "name": "One list says what can be trusted",
         "lines": ["Every report shows the date of its data, the time of the next update, and whether its rules are met.", f"Here one rule asks for a look: {f['empty']:,} cases have no time to solve."],
         "todo": "Look at the sign before you open the report."},
        {"step": "Connect a database", "pic": "team-database.webp", "alt": "A list of database tables, and the first rows of the table that is chosen", "kind": "in", "name": "Pick a table, see its rows, use it",
         "lines": ["PostgreSQL, MySQL, SQL Server, Oracle, SQLite, DuckDB, Snowflake, BigQuery and Databricks. Also folders with Excel, CSV, Parquet or JSON files.", "NusaBI only reads. It never changes a row in the database."],
         "todo": "Ask for a database account that can only read. Then a mistake cannot change anything."},
        {"step": "Decide who sees what", "pic": "team-people.webp", "alt": "Three people, what they may do and which rows they may read", "kind": "miss", "name": "One line for each person",
         "lines": ["For every report a person sees nothing, everything, or only the rows of one role.", "The server keeps a separate data file for each role. The rows of other departments are not in it, so nobody can find them with a trick."],
         "todo": "Begin with nothing, and add rights when there is a reason that you can write down."},
        {"step": "Open it as a department lead", "pic": "team-lead.webp", "alt": "The dashboard for the lead of one department: 108,617 people", "kind": "move", "name": "The same report, only their own people",
         "lines": ["The lead of Justice sees 108,617 people. Every number, every sentence and every chart follows.", "The server calculates, and the screen only receives results. So it opens fast on a phone too."],
         "todo": "Open a report once as every role before you share it."},
        {"step": "New data every morning", "pic": "team-updates.webp", "alt": "The history of updates with rows, rules, time and the rule that asks for a look", "kind": "out", "name": "Checked before anybody sees it",
         "lines": ["At the chosen time the server reads the database, repeats the cleaning steps and checks every rule.", "When an important rule is broken, readers keep the last good data. The data team gets a message in Teams, in Slack or by email, with the reason."],
         "todo": "Choose a time after the other systems have finished their night work."},
        {"step": "Follow the database", "pic": "team-live.webp", "alt": "The window to publish a report, with the choice to follow the source every minute while somebody is reading", "kind": "move", "name": "An open page changes by itself",
         "lines": ["As long as somebody has the report open, the server reads the database again, every minute if you want. The numbers change without a click. When nobody reads, the database is left alone.", "For a very large table an update can read only the last days. With 20 million rows in PostgreSQL this took 8 seconds instead of 56."],
         "todo": "Use it for open cases or for stock. For a monthly headcount, once a day is enough."},
        {"step": "Talk about a number", "pic": "team-talk.webp", "alt": "A chart, and beside it a question from the director and the answer of the data team", "kind": "out", "name": "A question stays beside its chart",
         "lines": ["Here the director asks whether all these people really left, and the data team answers. The next reader finds both.", "A comment keeps the date of the data and what was selected. It is only shown to people who see the same rows, unless the writer shares it with everybody."],
         "todo": "Answer beside the chart, not by email. Then nobody asks the same question again."},
        {"step": "Get it by email", "pic": "team-mail.webp", "alt": "An email with the main numbers and conclusions for one department", "kind": "in", "name": "The main points come to you",
         "lines": ["Every reader can ask for a daily summary, with PowerPoint or Excel, or only for a message when a number passes a limit.", "The mail is written for one person. It holds only the rows that this person may see."],
         "todo": "Ask for a limit first. One mail that matters is read, thirty are not."},
    ]  # fmt: skip


def measured(f: dict) -> list[tuple[str, str]]:
    return [
        ("The tables of this dashboard, once from files and once from PostgreSQL, for everybody and for one department", f"All {f['numbers']} numbers and the charts of all {f['pages']} pages are the same"),
        (f"Read {f['rows']:,} rows in {f['tables']} tables, check {f['rules']} rules, write the file for the department", "2 seconds"),
        ("The same with 100 million rows of sales in three tables and two rules", "12 seconds"),
        ("Read a table of 20 million rows from PostgreSQL again: all of it, and then only the last 35 days", "56 seconds, and then 8"),
        ("One new question about 100 million rows", "0.3 to 4.6 seconds"),
        ("A page about 100 million rows that the server calculated after the update", "Less than a tenth of a second"),
        ("1,000 people sign in, 20 at the same time, and open the first page of this dashboard", "55 seconds for all of them together"),
    ]  # fmt: skip
