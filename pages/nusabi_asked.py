"""What job ads for data work ask for, how NusaBI answers, and how it compares with the two best known paid tools.

The counts come from 22 ads that I read in December 2026. Prices and limits come from the official pages of Microsoft and Tableau,
read on 27 and 28 December 2026. Every line of the comparison names its page.
"""

from urllib.parse import quote, urlencode

ADS = 22
ASK = "/report?" + urlencode(
    {
        "edit": "sql",
        "sql": """SELECT "Why", SUM("People") AS "People who left"
FROM "Leaving"
WHERE "Month" > (SELECT MAX("Month") FROM "Leaving") - INTERVAL 12 MONTH
GROUP BY 1
ORDER BY 2 DESC""",
    },
    quote_via=quote,
)
READ = "27 and 28 December 2026"


def asked(facts: dict) -> list[dict]:
    """The words of the ads, how many of them ask for it, and the screen of NusaBI that answers. `facts` are counted in the data."""
    f = facts
    return [
        {"ask": "Python", "n": 14, "kind": "in", "pic": "nusabi-sql.webp", "alt": "The SQL screen with its answer and the button Take it to Python", "name": "Every answer leaves as a Python program",
         "lines": ["Ask a question on the SQL screen and press Take it to Python. You get the program and its data in one file.", "The program gives the same rows as the screen. I ran it to make sure."],
         "todo": "Use it when a colleague wants to go on with the numbers in Python.", "go": ["Open this screen", ASK]},
        {"ask": "Data quality", "n": 11, "kind": "miss", "pic": "nusabi-rules.webp", "alt": "The list of rules, with a sign for met or not met and the rows that break a rule", "name": "Rules find wrong data before a reader does",
         "lines": ["A rule says what must be true, for example: no month twice, no empty field, no date in the future. NusaBI can propose rules after reading the data.", f"This report has {f['rules']} rules. One of them asks for a note: {f['empty']:,} cases have no time to solve."],
         "todo": "Run the rules before every meeting about numbers.", "go": ["Open the rules", "/report?edit=quality"]},
        {"ask": "Cloud platforms", "n": 11, "kind": "move", "pic": "nusabi-daily.webp", "alt": "The documentation page of the daily project, with the meaning and the status of a table", "name": "A report can start in a cloud database, or move into one",
         "lines": ["The server of NusaBI reads Snowflake, BigQuery and Databricks. I tested BigQuery with its emulator and the other two with stand-ins, because I have no paid account.", f"NusaBI also writes a report as a project for dbt, a free program that runs SQL in a database. All {f['rows']:,} rows and {f['numbers']} numbers were the same there. For a cloud database some functions must be written in another way."],
         "todo": "Use it when a report has to grow from one computer to a whole company.", "go": ["See the server", "/nusabi#team"]},
        {"ask": "Training", "n": 11, "kind": "out", "pic": "nusabi-tour.webp", "alt": "The walk through the page points at one chart and says what it shows", "name": "The page explains itself",
         "lines": ["Walk me through it points at one chart after the other and says in one sentence what it shows.", "The sentences come from the numbers on the screen, so they stay right after every click and every new month."],
         "todo": "Use it in the first hour with a new colleague, or to present a page on a big screen.", "go": ["Start the walk", "/report?tour"]},
        {"ask": "Data pipelines", "n": 10, "kind": "move", "pic": "team-updates.webp", "alt": "The history of updates with rows, rules, time and the rule that asks for a look", "name": "The same steps run again every morning",
         "lines": ["Cleaning a table in NusaBI is a list of steps. The server reads the database at a chosen time, runs the steps again and checks every rule. For a very large table it can read only the last days.", "When an important rule is broken, readers keep the last good data, and the data team gets the reason."],
         "todo": "Build the report once by hand, then let the steps do the work.", "go": ["See how it works", "/nusabi#team"]},
        {"ask": "Monitoring", "n": 9, "kind": "miss", "pic": "nusabi-about.webp", "alt": "The window About the data with the result of every rule", "name": "Readers can check the data themselves",
         "lines": ["About the data runs all rules again, on the data that the reader has open, and shows the result.", "The server checks them after every update too. It sends the reason to Teams, Slack or by email when something is wrong."],
         "todo": "Open it when somebody asks whether a number can be trusted.", "go": ["Open the window", "/report?about"]},
        {"ask": "Reports that people use", "n": 9, "kind": "out", "pic": "nusabi-click.webp", "alt": "After a click, a box explains the number in words", "name": "Every click gets an answer in words",
         "lines": ["Signs show what can be clicked. After a click, a box explains the number, its share, its rank and the next step. The other charts show the same month or department, and the box says how many of them do. A chart can also keep all its bars and mark the part that was clicked.", "The page also works on a phone, and nobody needs an account."],
         "todo": "Send the address to somebody who never opens dashboards, and ask what was unclear.", "go": ["Open the dashboard", "/report"]},
        {"ask": "Power BI", "n": 8, "kind": "in", "pic": "nusabi-menu.webp", "alt": "The menu Download with PowerPoint, Excel, Power BI project and a summary in words", "name": "A report leaves as a Power BI project",
         "lines": ["One click writes the tables, their links, the formulas, the rights and the pages. Charts that Power BI does not have become the closest one, and a list names what was left out.", "Microsoft's own library reads the model without an error. I have not opened it in Power BI Desktop, because that program needs Windows."],
         "todo": "Build a first version in NusaBI, and go on in Power BI when the company uses it.", "go": ["Open the dashboard, then Download", "/report"]},
        {"ask": "Presentations", "n": 8, "kind": "out", "pic": "nusabi-slide.webp", "alt": "A PowerPoint slide with a chart and its main point in one sentence", "name": "One click makes the slides",
         "lines": ["Every chart becomes a slide, and its main point becomes the sentence under the title.", "The charts are real PowerPoint charts. You can change colours, numbers and words there."],
         "todo": "Make the slides first, then delete the ones that nobody needs.", "go": ["Open this page, then Download", "/report#turnover"]},
        {"ask": "Machine learning", "n": 8, "kind": "in", "pic": "nusabi-alike.webp", "alt": "Departments as points in three groups, with what each group has in common", "name": "The computer finds what is alike",
         "lines": ["NusaBI puts departments with the same pattern into groups and says in words what they have in common.", "Line charts can also look ahead. NusaBI first tests the forecast on months that are already known, and shows how far off it was."],
         "todo": "Let similar departments talk to each other. They often have the same problem.", "go": ["Open the groups", "/report#side"]},
        {"ask": "Governance", "n": 7, "kind": "move", "pic": "nusabi-words.webp", "alt": "The dictionary with the meaning, the owner, the status and the formula of a number", "name": "Every number has a meaning and an owner",
         "lines": ["The dictionary says what a table, a column or a number means, who is responsible, whether it was checked, and where it is used.", f"In this report all {f['entries']} entries are filled in. The dictionary can be downloaded for Excel or as a page."],
         "todo": "Agree on the meaning first. Most arguments about numbers are arguments about words.", "go": ["Open the dictionary", "/report?edit=catalog"]},
        {"ask": "Access and security", "n": 7, "kind": "miss", "pic": "team-people.webp", "alt": "Three people, what they may do and which rows they may read", "name": "Other people's rows are not in the file",
         "lines": ["On the server everybody signs in, also with the account of the company. A role names the rows that somebody may see.", "NusaBI writes one data file for each role and leaves all other rows out. Rows that are only hidden can be found again. Rows that are not in the file cannot."],
         "todo": "Look at the report as this role before you share it.", "go": ["Open the roles", "/report?edit=access"]},
        {"ask": "Statistical tests", "n": 7, "kind": "miss", "pic": "nusabi-test.webp", "alt": "Late cases with and without a question back to the requester, and how sure the difference is", "name": "Is a difference real, or chance?",
         "lines": [f"Cases that waited for an answer were late in {f['waited']:.1%} of all cases, the others in {f['not_waited']:.1%}. NusaBI tests the difference and says how large it is at least.", "When there is too little data, it says so, and how many cases would be needed."],
         "todo": "Look at the test before you change a rule because of a chart.", "go": ["Open the test", "/report#desk"]},
        {"ask": "SQL", "n": 6, "kind": "in", "pic": "nusabi-sql.webp", "alt": "The SQL screen with a question, the answer and a sentence about it", "name": "Ask the tables directly",
         "lines": [f"All {f['tables']} tables can be asked in SQL, and every chart can show the SQL behind it. The answer comes with a sentence about it.", "The screen can only read. Nobody can change the data by mistake."],
         "todo": "Turn a good answer into a table of the report with one button.", "go": ["Open this screen", ASK]},
        {"ask": "Scenarios", "n": 5, "kind": "move", "pic": "nusabi-plan.webp", "alt": "Sliders for leaving, hiring, empty jobs and cost, with the result next to them", "name": "What happens if we change something?",
         "lines": ["Move a slider, and every number on the page follows. Here it is the plan for the next year: people who leave, people who join, months until a job is filled.", "NusaBI also works out which slider matters most, and how far it must move to reach a goal."],
         "todo": "Take the page into the budget meeting and let the leaders move the sliders.", "go": ["Open the plan", "/report#plan"]},
        {"ask": "Version control", "n": 4, "kind": "out", "pic": "nusabi-compare.webp", "alt": "A list of what changed between two versions of the report, with the formula before and after", "name": "What changed since last time?",
         "lines": ["Give NusaBI an older file of the same report. It names every page, chart, table and formula that is new, gone or different.", "A formula is shown before and after the change. The report itself is one text file, so it can also live in Git."],
         "todo": "Read the list before you publish a new version.", "go": ["Open the editor, then File", "/report?edit"]},
        {"ask": "Lineage", "n": 3, "kind": "out", "pic": "nusabi-source.webp", "alt": "The way of one number from two files to ten charts on two pages", "name": "Where does this number come from?",
         "lines": ["Pick a number and see its way: the file, the table, the column, the formula, the chart, the page.", "It also works in the other direction. Pick a column and see every page that changes with it."],
         "todo": "Look here before you rename or delete a column.", "go": ["Follow a number", "/report?edit=lineage"]},
        {"ask": "Regression and trees", "n": 3, "kind": "in", "pic": "nusabi-tree.webp", "alt": "All leavers, then by reason, then by department, then by kind of work", "name": "A number, taken apart step by step",
         "lines": ["The breakdown starts with one number and splits it again and again. The reader chooses the next split, or lets NusaBI find the one that separates best, as a decision tree does.", "Scatter charts draw the line of a regression and say in words how strong the link is."],
         "todo": "Follow the largest part first. It often explains most of the change.", "go": ["Open the breakdown", "/report#why"]},
    ]  # fmt: skip


BI, TAB = "https://learn.microsoft.com/en-us/power-bi/", "https://help.tableau.com/current/"
PAGES = {
    "bi_price": ["Power BI prices", "https://www.microsoft.com/en-us/power-platform/products/power-bi/pricing"],
    "tab_price": ["Tableau prices", "https://www.tableau.com/pricing/cloud"],
    "bi_words": ["Copilot in Power BI, what it needs", BI + "create-reports/copilot-introduction"],
    "tab_words": ["Data Stories in Tableau, retired", TAB + "online/en-us/data_stories.htm"],
    "tab_test": ["Extension for significance in Tableau", "https://exchange.tableau.com/products/1082"],
    "bi_test": ["Extension for significance in Power BI", "https://marketplace.microsoft.com/ja-jp/product/power-bi-visuals/datama1591255760056.datama-light-assess"],
    "bi_rules": ["Data quality in Microsoft Purview", "https://learn.microsoft.com/en-us/purview/data-governance-billing"],
    "tab_rules": ["Data Management in Tableau", TAB + "online/en-us/dm_overview.htm"],
    "bi_line": ["Lineage in Power BI", BI + "collaborate-share/service-data-lineage"],
    "bi_versions": ["Deployment pipelines in Power BI", BI + "guidance/powerbi-implementation-planning-usage-scenario-self-service-content-publishing"],
    "tab_versions": ["Older versions in Tableau", TAB + "pro/desktop/en-us/qs_revision_history.htm"],
    "bi_slides": ["PowerPoint from Power BI", BI + "collaborate-share/end-user-powerpoint"],
    "tab_slides": ["PowerPoint from Tableau", TAB + "pro/desktop/en-us/save_export_image.htm"],
    "bi_limits": ["Limits of the Power BI licences", "https://learn.microsoft.com/en-us/office365/servicedescriptions/power-bi-service-description"],
    "tab_limits": ["Limits of Tableau Cloud", TAB + "online/en-us/to_site_capacity.htm"],
    "bi_sources": ["Sources that Power BI can read", "https://learn.microsoft.com/en-us/power-query/connectors/"],
    "tab_sources": ["Sources that Tableau can read", TAB + "pro/desktop/en-us/gallery_connectors.htm"],
    "bi_page": ["Automatic page refresh in Power BI", BI + "create-reports/desktop-automatic-page-refresh"],
    "tab_page": ["Fresh data in Tableau Cloud", TAB + "online/en-us/data_freshness_policy.htm"],
    "tab_auto": ["Extension that refreshes a Tableau dashboard", "https://exchange.tableau.com/en-GB/products/933"],
    "bi_comment": ["Comments in Power BI", BI + "explore-reports/end-user-comment"],
    "tab_comment": ["Comments in Tableau", TAB + "pro/desktop/en-us/comment.htm"],
    "bi_react": ["How charts react to each other in Power BI", BI + "create-reports/service-reports-visual-interactions"],
    "tab_react": ["Filter actions in Tableau", TAB + "pro/desktop/en-us/actions_filter.htm"],
    "tab_mark": ["Marking a part of a chart in Tableau", TAB + "pro/desktop/en-us/actions_sets.htm"],
    "bi_alert": ["Alerts in Power BI", BI + "explore-reports/business-user-set-alerts"],
    "tab_alert": ["Alerts in Tableau", TAB + "server/en-us/data_alerts_admin.htm"],
}
COMPARED = [
    {"need": "One person builds reports", "nusabi": "Nothing to pay", "bi": "$14 a month", "tab": "$75 a month", "best": "nusabi",
     "why": ["Power BI calls this licence Pro. Tableau calls it Creator, here in the Standard edition. Both are paid for a whole year.", "Every company with Tableau needs at least one Creator."], "from": ["bi_price", "tab_price"]},
    {"need": "One person reads a shared report", "nusabi": "Nothing to pay", "bi": "$14 a month, or a paid capacity for the whole company", "tab": "$15 a month", "best": "nusabi",
     "why": [f"For 100 readers this is ${100 * 14 * 12:,} a year in Power BI and ${100 * 15 * 12:,} a year in Tableau, at the list price.", "A report of NusaBI is a web page. A reader needs the address and a browser."], "from": ["bi_price", "tab_price"]},
    {"need": "The main point of every chart, in words", "nusabi": "Built in, for every kind of chart", "bi": "A text chart that somebody adds. Copilot writes more, with a paid capacity", "tab": "Ended in January 2025. Pulse writes about single key figures", "best": "nusabi",
     "why": ["Most readers want the sentence first and the chart second. In NusaBI the sentence is there without work, and it changes with every filter and every click.", "Fixed rules write it from the numbers, so it cannot invent anything."], "from": ["bi_words", "tab_words"]},
    {"need": "A test whether a difference is real", "nusabi": "Built in, with the number of cases that it needs", "bi": "An extension or your own formulas", "tab": "An extension or your own formulas", "best": "nusabi",
     "why": ["Without a test, a chance difference looks like a finding.", "The tests of NusaBI give the same results as SciPy, which scientists use for statistics in Python."], "from": ["bi_test", "tab_test"]},
    {"need": "Rules for the data, with the rows that break them", "nusabi": "Built in, ten kinds of rules", "bi": "In another product, Microsoft Purview, paid by use", "tab": "Warnings, in the Enterprise edition", "best": "nusabi",
     "why": ["In Tableau a person sets a warning, or it appears when a refresh fails. NusaBI and Purview check the rows themselves."], "from": ["bi_rules", "tab_rules"]},
    {"need": "The way of a number back to its file", "nusabi": "Built in, down to a single chart", "bi": "Online, with a Pro licence, down to the report", "tab": "In the Enterprise edition", "best": "nusabi",
     "why": ["Before somebody changes a column, everybody should know which pages change with it."], "from": ["bi_line", "tab_rules"]},
    {"need": "What changed since the last version", "nusabi": "Built in. Names every change, formulas before and after", "bi": "Compares two stages, with a paid capacity or the Premium licence", "tab": "Opens and restores older versions", "best": "nusabi",
     "why": ["A changed formula is the most common reason why a number is different this month. It should be written down."], "from": ["bi_versions", "tab_versions"]},
    {"need": "Slides for a meeting", "nusabi": "PowerPoint charts that can be changed", "bi": "One picture for each page", "tab": "Pictures", "best": "nusabi",
     "why": ["The night before a meeting somebody always wants another colour or a shorter title. With a real chart this takes a minute."], "from": ["bi_slides", "tab_slides"]},
    {"need": "A file that must not leave the computer", "nusabi": "Opens in the browser and stays there", "bi": "Works in Power BI Desktop, on Windows", "tab": "Works in Tableau Desktop", "best": "nusabi",
     "why": ["In the browser version nothing is sent anywhere. The calculation runs inside the browser."], "from": []},
    {"need": "New data every morning, checked before anybody sees it", "nusabi": "Built in. Bad data is held back, and the last good data stays", "bi": "New data is built in, eight times a day with Pro. The checks are in another product", "tab": "New data is built in. The checks are in the Enterprise edition", "best": "nusabi",
     "why": ["New data is easy. The hard part is the morning on which it is wrong, and nobody notices before the meeting.", "This needs the small server of NusaBI."], "from": ["bi_limits", "bi_rules", "tab_rules"]},
    {"need": "An open page that changes by itself", "nusabi": "Built in, every minute. Nobody has to click", "bi": "Every 30 minutes with Pro, every second with a paid capacity", "tab": "Somebody clicks Refresh, or adds an extension", "best": "nusabi",
     "why": ["On a screen in the office, or during a long meeting, nobody should have to press a button to see today's numbers.", "With a paid capacity Power BI can ask the database every second. NusaBI cannot be faster than once a minute."], "from": ["bi_page", "tab_page", "tab_auto"]},
    {"need": "A message when a number passes a limit", "nusabi": "Every reader, for every number, with PowerPoint or Excel", "bi": "For single tiles of a dashboard. For a report only with a paid capacity", "tab": "Built in, but not for people who can only view", "best": "nusabi",
     "why": ["The people who wait for a number are often those who only read. They should not have to ask a specialist for a message."], "from": ["bi_alert", "tab_alert"]},
    {"need": "Everybody signs in and sees only their own rows", "nusabi": "Built in, also with the accounts of the company", "bi": "Built in, with the accounts of the company", "tab": "Built in, also with the accounts of the company", "best": "same",
     "why": ["All three do this well. In NusaBI a reader costs nothing, and 1,000 people were no problem in my test. More than that I have not tried."], "from": []},
    {"need": "A click in one chart that changes the others", "nusabi": "Built in. The page says how many charts followed", "bi": "Built in", "tab": "Built in", "best": "same",
     "why": ["In all three the author chooses which charts follow a click. A chart that always shows October 2026 must not follow a click on another month, because nothing would be left in it.", "All three can also keep the whole bar and mark the part that was clicked. In Power BI and NusaBI this is one choice. In Tableau somebody builds it in several steps."], "from": ["bi_react", "tab_react", "tab_mark"]},
    {"need": "Comments beside a chart", "nusabi": "Built in. Only people who see the same rows can read them", "bi": "Built in, with a Pro licence", "tab": "Built in", "best": "same",
     "why": ["All three do this well, and all three remember what was selected when somebody wrote.", "A comment can name a number. So NusaBI shows it only to people who may see that number, unless the writer shares it with everybody."], "from": ["bi_comment", "tab_comment"]},
    {"need": "A direct connection to a database", "nusabi": "Nine kinds, copied at chosen times or every minute", "bi": "More than 200 kinds, copied or asked at every click", "tab": "Dozens of kinds, copied or asked at every click", "best": "paid",
     "why": ["The nine kinds cover what most companies use. For a rare system, or for numbers that change every second, a paid tool is the better choice today."], "from": ["bi_sources", "tab_sources"]},
    {"need": "Very large data", "nusabi": "100 million rows on a small computer", "bi": "1 GB for one report with Pro, more with a paid capacity", "tab": "25 GB advised for one file in the cloud", "best": "paid",
     "why": ["Up to 100 million rows NusaBI is quick, and I measured it. An update can also read only the last days of a table.", "For more than that, the paid tools can share the work between many computers. NusaBI cannot do that yet."], "from": ["bi_limits", "tab_limits"]},
    {"need": "Help when something breaks", "nusabi": "Only me", "bi": "A large company", "tab": "A large company", "best": "paid",
     "why": ["I answer quickly, but I am one person."], "from": []},
]  # fmt: skip
