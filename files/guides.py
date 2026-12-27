"""The user guide, the runbook and the word list as Word documents."""

import json

from people.paths import DATA

from .paper import WIDTH, Paper

SITE_URL = "everyone-accounted-for.vercel.app"
load = lambda name: json.loads((DATA / f"{name}.json").read_text())  # noqa: E731


def user_guide():
    p = Paper("How to read the people reports", "User guide for everybody who works with the headcount, without any training.", [
        ("Reads it", "Managers, HR partners, and everybody who needs a number about people"), ("Time", "Ten minutes to read, five minutes to find your first number"),
        ("Address", SITE_URL), ("Version", "1.0, 27 December 2026"), ("Questions", "The reporting desk. Chapter 6 shows how to ask"),
    ])  # fmt: skip
    p.h1("1. What you find here")
    p.p("There are two places. The **dashboard** answers the questions that come up every month. The **report builder** answers your own question.")
    p.table(["Page of the dashboard", "The question it answers"], [
        ("Summary", "How many people are we, and how did that change?"), ("Does it add up?", "Why is this month different from last month?"), ("Data quality", "Can I trust the number?"),
        ("Joined and left", "How many people come and go, and why do they leave?"), ("Who works here", "How old are we, how long do we stay, and how many people does a manager lead?"), ("Pay", "What is typical pay in each grade, and what is it worth after price increases?"),
        ("Talent and succession", "Who can retire soon, and which jobs depend on older staff?"),
        ("Why people quit", "Which groups quit most often, and how many new people stay?"), ("Side by side", "Which departments have the same pattern?"), ("What if?", "How many people will we be if more stay or more join?"),
        ("Compared with others", "Is our turnover high or low compared with other industries?"), ("Question desk", "How quickly are requests answered?"),
    ], [5.4, WIDTH - 5.4], first_bold=True)  # fmt: skip

    p.h1("2. Five things to try", new_page=True)
    p.h2("Find the headcount of last month")
    p.steps(
        [
            "Open the dashboard. The first page is called Summary. If you are here for the first time, press Walk me through it.",
            "Read the first line. It names the number of people and how many joined and left.",
            "Look for a note under the number. If there is one, read it before you use the number.",
        ]
    )
    p.h2("See why the number changed")
    p.steps(
        [
            "Open the page Does it add up?",
            "Choose the month, and your department if you want.",
            "Read the bars from top to bottom. The first bar is the start of the month. Every following bar adds or takes away people.",
            "Click a bar. A box opens and says what the reason means and what to do.",
        ]
    )
    p.pic("nusabi-click.webp", "The page Does it add up? after a click on Left. The box at the bottom explains the bar in words.", 15.2)
    p.h2("Look at your own department only")
    p.steps(
        [
            "Click your department in any chart, or choose it in the list at the top of the page.",
            "The other charts now show only this department. A line at the bottom of the page says how many of them changed.",
            "Choose Clear selection to see everybody again.",
        ]
    )
    p.h2("Build your own table")
    p.steps(
        [
            "Open the page Build a report.",
            "Type your question, such as: average pay of nurses by state. Or choose the fields yourself.",
            "Read the sentence under the title. It says who is counted.",
            "Click a row to read what it means, or choose Download for Excel.",
        ]
    )
    p.pic("page-build.webp", "The report builder. A typed question fills in the fields, and you can change each of them.", 13.6)
    p.h2("Take a number with you")
    p.p(
        "Every chart has a small table symbol in its upper right corner. It opens the numbers behind the picture. When you copy a number into a slide, copy the month and the note as well. A headcount without a date starts a discussion."
    )

    p.h1("3. The words you need")
    p.table(["Word", "What it means here"], [
        ("Headcount", "Everybody who is in the file on the last day of the month. A person who works half a day counts as one person."), ("Joined", "People who started in this month and have a joining record."), ("Left", "People whose last day was in this month and who have a leaving record."),
        ("Turnover", "People who left in twelve months, divided by the average headcount of these months. 12% means that 12 of 100 people left in a year."), ("Moved", "The same person in another unit. Nobody joined and nobody left."), ("Not explained", "People who appeared or disappeared, and no record says why."),
        ("Best estimate", "The headcount after known mistakes of the file are corrected. It is shown next to the number of the file, never instead of it."), ("Provisional", "A number that can still change, because late records are missing. The newest month is always provisional."),
    ], [3.6, WIDTH - 3.6], first_bold=True)  # fmt: skip
    p.p("The word list has all terms, and what they are often confused with.", soft=True)

    p.h1("4. Why two numbers can differ")
    p.p("Two reports about the same month can show different numbers, and both can be right. Look for these six reasons before you write to the desk.", keep=True)
    p.table(["Reason", "How you recognise it"], [
        ("People moved", "One unit shrinks and another one grows by the same number."), ("A file came late", "Many people of one unit disappear and are back a month later."), ("Leaving records are missing", "People are gone, but almost nobody has left."),
        ("They left on the last day", "The leavers are in one month and the lower headcount is in the next."), ("The number was corrected", "The two reports were made on different days."), ("Two definitions", "One report counts everybody, the other one only permanent staff."),
    ], [5.4, WIDTH - 5.4], first_bold=True)  # fmt: skip

    p.h1("5. What you will not see")
    p.bullets(
        [
            "**No names and no employee numbers.** The reports are about groups.",
            "**No group with fewer than ten people.** The report shows a note instead of the number, because colleagues could recognise a person.",
            "**No pay without permission.** Pay is shown for groups only, and only to people who need it for their work.",
        ]
    )
    p.p(
        "Please do not try to work out a hidden number, and do not put two reports together to find one person. If you can see something that you should not see, tell the desk on the same day."
    )

    p.h1("6. Ask for a number")
    p.p(
        "If the dashboard does not answer your question, use the request form. It asks for five facts. With all five we can start at once, and you get one name and one date on the same day."
    )
    p.table(["The five facts", "A good answer", "An answer that causes a delay"], [
        ("Who needs the number?", "The head of engineering", "Management"), ("Which decision will it support?", "How many people to hire in 2027", "For information"), ("For which date or month?", "End of October 2026", "The latest"),
        ("For which group of people?", "All permanent engineers in Malaysia and Indonesia", "Engineers"), ("By when do you need it?", "Thursday, 14 January, for the budget meeting", "As soon as possible"),
    ], [5, 6.2, WIDTH - 11.2], first_bold=True)  # fmt: skip
    p.note(
        [
            "**An example**",
            "Please send me the number of permanent engineers in Malaysia and Indonesia at the end of October 2026, for each unit. The head of engineering decides on Thursday, 14 January, how many people to hire in 2027.",
        ]
    )
    p.p("Do you need data about single people? Say so. The data owner has to agree first, and this takes up to two days more.")

    p.h1("7. Something looks wrong?")
    p.p("Tell us. A question from a reader is the best check of a report. Send us four things:", keep=True)
    p.steps(
        ["The page and the month.", "The number that you see.", "The number that you expected, and where it comes from.", "A picture of the page, without names of colleagues."]
    )
    p.p("You get an answer on the same working day, even if the correction takes longer. When the number was wrong, we tell everybody who received it, and we say what changed.")
    p.save("user-guide.docx")


def runbook():
    c = load("checks")
    p = Paper("Runbook of the monthly headcount", "For the reporting team. A new colleague can close the month with this document alone.", [
        ("Owner", "Reporting lead"), ("Used by", "The person on duty, and the deputy"), ("Last tested", "Fill in the date on which a colleague did the month with this document alone"), ("Version", "1.0, 27 December 2026"),
        ("Rule", "If a step does not work as written, correct this document on the same day"),
    ])  # fmt: skip
    p.h1("1. The month at a glance")
    p.table(["Working day", "What", "Done when"], [
        ("Last day of the month", "Remind the units: records of people who joined or left have to be entered today.", "The message is out"), ("1", "Look whether all files are there. The monthly check starts by itself and writes a draft.", "The draft is in the task list"),
        ("2", "Read the draft. Write to the units that it names.", "Every question has a name and a date"), ("3", "Decide: publish, publish with a note, or not yet. Send the number.", "Readers have the number, or a message that says when it comes"),
        ("5", "Send the monthly pack to the leaders.", "The pack is out, with the same number as the dashboard"), ("10", "Enter the answers of the units. Correct the month if needed.", "The open part is smaller than on day 3"), ("15", "Talk for 20 minutes: what cost time, and what do we change?", "One change has an owner"),
    ], [3.4, 8, WIDTH - 11.4], first_bold=True)  # fmt: skip
    p.p("Reporting days for teams in several countries are on the page Dates for every country. Use them instead of counting working days by hand.", soft=True)

    p.h1("2. Day 1: is everything there?")
    p.steps(
        [
            "Open the list of files. There must be one file for employees, one for people who joined and one for people who left.",
            "Compare the size of each file with last month. A file that is 10% smaller needs a question before anything else.",
            "Wait for the task with the name of the month in its title. The check needs about one minute.",
            "No task after one hour? Start the check by hand: python -m people.gate",
        ]
    )
    p.h1("3. Day 2: read the six checks")
    fine = {"adds_up": ("up to 0.5%", "above 0.5%", "above 1%"), "emptied": ("no unit", "one unit or more", "above 1% of all people"), "records": ("all large departments sent theirs", "one department sent under 30% of the usual number", "never"),
            "twice": ("no unit", "one unit or more", "above 0.5% of all people"), "codes": ("under 500 people", "above 500 people", "never"), "fields": ("under 1% of all people", "above 1% of all people", "never")}  # fmt: skip
    p.table(["Check", "Fine", "Needs a note", "Stops the number"], [(c["rules"][k]["ask"], *v) for k, v in fine.items()], [6.2, 3.3, 3.9, WIDTH - 13.4], first_bold=True)
    p.h2("What to ask first")
    p.table(["Check", "First step"], [(c["rules"][k]["ask"], c["rules"][k]["do"]) for k in fine], [6.2, WIDTH - 6.2], first_bold=True)
    p.note(
        [
            "**A question to a unit**",
            "In the file of October, 563 people of your unit are missing, and we have no leaving record for them. Did your file arrive complete? Did a group move to another unit? A short answer is enough. Please do not send names.",
        ]
    )

    p.h1("4. Day 3: decide and send")
    p.table(["Decision", "When", "What the readers get"], [
        ("Publish", "All six checks are fine.", "The number, the date, and who is counted"), ("Publish with a note", "A check needs a note, and none stops the number.", "The number, and one sentence that says what is missing"),
        ("Do not publish yet", "One check stops the number.", "A message on the same day that says when the number comes. Never silence"),
    ], [4, 5.6, WIDTH - 9.6], first_bold=True)  # fmt: skip
    p.p("The checks make a proposal. The reporting lead decides. If the lead does not answer within one day, the deputy decides. Nobody else can release a number.")
    p.h2("Three texts to copy")
    p.note(
        [
            "**Publish with a note:** At the end of October 2026 we were 2,020,602 people. Joining and leaving records do not explain 3,013 of the change. We are asking the units and will correct the number if needed."
        ]
    )
    p.note(
        [
            "**Do not publish yet:** The number for June does not add up yet. About 13,000 people are counted twice in four units. Please keep using the number of May. We write again tomorrow at 10:00."
        ]
    )
    p.note(
        [
            "**Correction:** On Tuesday we sent you a headcount of 1,953,300 for June. One file had not arrived. The correct number is 2,035,533. Please replace the old number in your slides."
        ]
    )

    p.h1("5. Day 5: the monthly pack")
    p.steps(
        [
            "Open headcount-pack.xlsx and choose the new month in the yellow cell.",
            "Read the sentence at the top aloud. If it sounds strange, the number is strange.",
            "Look at the sheet Departments. Every line must say Adds up.",
            "Compare the total with the dashboard. They must be equal to the person.",
            "Write two sentences of your own: what changed, and what the reader should decide.",
            "Ask a colleague to open the pack before it goes out.",
        ]
    )

    p.h1("6. Every morning: the question desk")
    p.steps(
        [
            "Open the list of requests. The oldest date comes first, not the newest request.",
            "Look at the first ten together, for ten minutes. Who is stuck says so, and somebody helps at once.",
            "Every request without an owner gets one name.",
            "A request that waits for the requester gets one friendly reminder, with the missing question in the first line.",
            "The same question for the third time becomes one page in the user guide.",
        ]
    )

    p.h1("7. When something breaks")
    p.table(["What you see", "Likely cause", "What to do"], [
        ("The headcount falls by more than 1% in a month", "One file did not arrive", "Compare the list of units with last month. Ask the sender. Do not publish"), ("A unit is suddenly empty", "A new unit code", "Look for a new unit of the same size. Add the code to the list"),
        ("A unit has doubled", "A file was loaded twice", "Count the lines that repeat another line. Remove them, and tell the sender"), ("A field is empty for thousands of people", "The code list changed", "Compare the code lists of both months, and map the old code to the new one"),
        ("Dashboard and pack show different numbers", "One of the two was not refreshed", "Look at the date of the data on both. Refresh the older one"), ("The check does not start", "No new file, or a new address", "Open the address of the source in a browser. Start the check by hand"),
        ("Somebody can see data that is not for them", "A sharing setting", "Close the access first, then find out why. Tell the privacy office on the same day"),
    ], [5.2, 4.4, WIDTH - 9.6], first_bold=True)  # fmt: skip

    p.h1("8. Before you go on holiday")
    p.p("One week before, spend an hour with your deputy. The deputy does the work, you watch.")
    p.table(
        ["Task", "Deputy", "Guide is current", "Done together"],
        [(t, "", "", "") for t in ("Monthly check and decision", "Questions to the units", "Monthly pack for leaders", "Morning list of requests", "Changes to the dashboard")],
        [6, 3.8, 3.4, WIDTH - 13.2],
        first_bold=True,
    )
    p.bullets(
        [
            "Write the name of the deputy into the list Who knows what, with your last day away.",
            "Every open request gets a sentence: what is done, what is missing, who waits for it.",
            "Say goodbye to the units that you talk to every month, and introduce the deputy.",
        ]
    )

    p.h1("9. Rules for data about people")
    p.bullets(
        [
            "Use only the fields that the question needs.",
            "No names in messages, in file names or in pictures of the screen.",
            "Send employee numbers through the protected folder only, and delete them afterwards.",
            "Groups with fewer than ten people stay hidden, also when a director asks.",
            "Every new report has an owner and a date on which we ask whether it is still needed.",
        ]
    )
    p.save("runbook.docx")


WORDS = [
    ("Average headcount", "The headcount at the start and at the end of a period, added and divided by two.", "Headcount at the end of the year"),
    ("Base pay", "Pay for the regular working time, before bonuses, overtime and allowances.", "Total pay"),
    ("Best estimate", "The headcount after known mistakes of the file are corrected.", "The number in the file"),
    ("Contingent worker", "Somebody who works here without a contract with us, such as staff of an agency.", "Temporary employee, who has a contract with us"),
    ("Effective date", "The day on which a change is true, such as the first day in a new unit.", "Entry date, the day on which somebody typed it in"),
    ("Entry date", "The day on which a change was typed into the system. It is often later.", "Effective date"),
    ("First-year leaver", "A person who leaves before the first anniversary of the first working day.", "A person in the trial period"),
    ("Full-time equivalent", "All working time, divided by a full week. Two people who work half a week are one.", "Headcount, which counts both of them"),
    ("Headcount", "Everybody who is employed on one given day. Each person counts as one.", "Full-time equivalent, and positions"),
    ("Internal move", "A person changes the unit or the job and stays with us.", "Leaving one unit and joining another"),
    ("Involuntary leaving", "The employer ended the contract, or the job ended.", "End of a contract for a fixed time, which has its own line"),
    ("Joined", "People who started in the period and have a joining record.", "People who are new in the file"),
    ("Leaver", "A person whose last working day is in the period.", "A person who disappeared from the file"),
    ("Management level", "The place of a job in the order from staff to director.", "Grade, which decides the pay"),
    ("Middle pay", "Half of the people earn more and half earn less. Also called median.", "Average pay, which a few very high salaries can pull up"),
    ("Not explained", "The file changed, and no record says why.", "A mistake. Often the record is only late"),
    ("Open position", "A job that is approved and not filled.", "A position that exists only in a plan"),
    ("Position in the range", "Where the pay of a person is between the lowest and the highest pay of the grade. 50% is the middle.", "A rating of the person"),
    ("Provisional number", "A number that can still change because records are missing.", "A wrong number"),
    ("Retention", "The share of people of a group who are still here after a given time.", "One minus turnover, which is close but not the same"),
    ("Small group", "A group with fewer than ten people. Its number is hidden.", "A small unit. A unit with 40 people can have many small groups inside"),
    ("Snapshot", "The state of all people on one day, usually the last day of a month.", "A list of changes"),
    ("Span of control", "The average number of people who report to one manager.", "The size of a unit"),
    ("Succession", "Who could take over a job when the person leaves.", "A promise to that person"),
    ("Tenure", "Years since the first working day here. Also called length of service.", "Type of tenure, which says whether a contract is permanent"),
    ("Turnover", "People who left in twelve months, divided by the average headcount.", "The number of leavers"),
    ("Unit", "A part of the organisation with its own manager.", "A location or a cost centre"),
    ("Voluntary leaving", "The person decided to leave.", "Retirement, which many reports show separately"),
]  # fmt: skip


def word_list():
    p = Paper("Word list for people reports", "One meaning for every word, so that two reports show the same number.", [
        ("Use it", "Copy the meaning under your report, word for word"), ("Change it", "Only together: one wrong copy brings back the old discussion"), ("Version", "1.0, 27 December 2026"),
    ])  # fmt: skip
    p.h1(f"{len(WORDS)} words, from A to Z")
    p.table(["Word", "What we mean", "Not the same as"], WORDS, [3.9, 7.6, WIDTH - 11.5], first_bold=True)
    p.h1("Before you write a new definition")
    p.steps(
        [
            "Ask two people who use the number what they expect to be counted.",
            "Write one sentence that a new colleague understands.",
            "Name one case that is counted, and one that is not.",
            "Calculate last month with it, and compare the result with the old number.",
            "Put the sentence under the report, and archive the old one with a date.",
        ]
    )
    p.save("word-list.docx")


def write():
    user_guide()
    runbook()
    word_list()


if __name__ == "__main__":
    write()
