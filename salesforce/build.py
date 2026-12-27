"""Writes the Salesforce part: the reporting desk as cases, with the same five questions as the request form.

    python salesforce/build.py
    sf project deploy start --source-dir salesforce/force-app --test-level RunLocalTests

Everything is standard Salesforce source format. The code that promises a date is in classes/, with its tests.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
OUT = HERE / "force-app" / "main" / "default"
API = "67.0"
FIELDS = [
    ("Report_Subject__c", "Picklist", "Subject of the report", "It decides who gets the request.", ["Headcount", "Joiners and leavers", "Pay", "Learning", "Talent", "Hiring", "Data correction", "Something else"]),
    ("For_Whom__c", "Text", "Who needs the number?", "Name or role of the person who uses the answer.", 120),
    ("Decision__c", "Text", "Which decision will it support?", "What will they do differently when they know it?", 255),
    ("As_Of__c", "Text", "For which date or month?", "Such as: end of October 2026.", 60),
    ("People_Group__c", "Text", "For which group of people?", "Such as: all permanent staff in Malaysia.", 255),
    ("Needed_By__c", "Date", "By when do you need it?", "The day of the meeting, not the day before.", None),
    ("Single_People__c", "Checkbox", "Data about single people?", "Then the data owner has to agree first. Groups of 10 or more people are possible without that step.", None),
    ("Due_Date__c", "Date", "Promised date", "Set by the system: the wish of the requester when it is possible, five working days at the latest.", None),
    ("Hand_Overs__c", "Number", "Times handed over", "Counted by the system. After the second time, a short reason is needed.", None),
    ("Hand_Over_Reason__c", "Text", "Why was it handed over again?", "One sentence. It shows where the list of who knows what is wrong.", 255),
]  # fmt: skip
FACTS = ["For_Whom__c", "Decision__c", "As_Of__c", "People_Group__c", "Needed_By__c"]
SEEN = ["Due_Date__c", "Hand_Overs__c"]


def xml(kind: str, *lines: str) -> str:
    body = "\n".join(f"    {line}" for line in lines)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<{kind} xmlns="http://soap.sforce.com/2006/04/metadata">\n{body}\n</{kind}>\n'


def put(path: str, text: str) -> None:
    file = OUT / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)


def tag(name: str, value) -> str:
    return f"<{name}>{escape(str(value))}</{name}>"


def field(name, kind, label, help_, extra) -> str:
    lines = [tag("fullName", name)]
    if kind == "Checkbox":
        lines.append(tag("defaultValue", "false"))
    if name == "Hand_Overs__c":
        lines.append(tag("defaultValue", 0))
    lines += [tag("inlineHelpText", help_), tag("label", label)]
    if kind == "Text":
        lines.append(tag("length", extra))
    if kind == "Number":
        lines.append(tag("precision", 3))
    if kind != "Checkbox":
        lines.append(tag("required", "false"))
    if kind == "Number":
        lines.append(tag("scale", 0))
    lines += [tag("trackTrending", "false"), tag("type", kind)]
    if kind == "Picklist":
        values = "".join(
            f"\n            <value>\n                {tag('fullName', v)}\n                <default>false</default>\n                {tag('label', v)}\n            </value>"
            for v in extra
        )
        lines.append(
            f"<valueSet>\n        <restricted>true</restricted>\n        <valueSetDefinition>\n            <sorted>false</sorted>{values}\n        </valueSetDefinition>\n    </valueSet>"
        )
    return xml("CustomField", *lines)


def report(name: str, about: str, columns: list[str], filters: list[tuple[str, str, str]], sort: str | None = None, group: str | None = None) -> str:
    lines = [f"<columns><field>{c}</field></columns>" for c in columns]
    lines += [tag("description", about), "<filter>" + "".join(f"<criteriaItems><column>{c}</column><columnToColumn>false</columnToColumn><isUnlocked>true</isUnlocked><operator>{o}</operator><value>{v}</value></criteriaItems>" for c, o, v in filters) + "</filter>",
              tag("format", "Summary" if group else "Tabular")]  # fmt: skip
    if group:
        lines.append(f"<groupingsDown><dateGranularity>Day</dateGranularity><field>{group}</field><sortOrder>Asc</sortOrder></groupingsDown>")
    lines += [
        tag("name", name),
        "<params><name>co</name><value>1</value></params>",
        tag("reportType", "CaseList"),
        tag("scope", "organization"),
        tag("showDetails", "true"),
        tag("showGrandTotal", "true"),
        tag("showSubTotals", "true"),
    ]
    if sort:
        lines += [tag("sortColumn", sort), tag("sortOrder", "Asc")]
    lines.append("<timeFrameFilter><dateColumn>CREATED_DATEONLY</dateColumn><interval>INTERVAL_CUSTOM</interval></timeFrameFilter>")
    return xml("Report", *lines)


def write() -> None:
    shutil.rmtree(HERE / "force-app", ignore_errors=True)
    (HERE / "sfdx-project.json").write_text(
        json.dumps({"packageDirectories": [{"path": "force-app", "default": True}], "name": "reporting-desk", "namespace": "", "sourceApiVersion": API}, indent=2) + "\n"
    )
    for f in FIELDS:
        put(f"objects/Case/fields/{f[0]}.field-meta.xml", field(*f))
    empty = ",\n        ".join(f"ISBLANK({f})" for f in FACTS)
    put("objects/Case/validationRules/Five_Facts_Before_Work.validationRule-meta.xml", xml("ValidationRule", tag("fullName", "Five_Facts_Before_Work"), tag("active", "true"),
        tag("description", "Nobody starts to work on a request with a missing fact. In a study of 24,918 real cases, 71 percent of the cases that had to wait for the requester were late."),
        f'<errorConditionFormula>AND(\n    NOT(ISPICKVAL(Report_Subject__c, "")),\n    ISPICKVAL(Status, "Working"),\n    OR(\n        {empty}\n    )\n)</errorConditionFormula>',
        tag("errorMessage", "A fact is missing. Ask the requester once for everything that is still open, then start.")))  # fmt: skip
    put("objects/Case/validationRules/Second_Hand_Over_Needs_A_Reason.validationRule-meta.xml", xml("ValidationRule", tag("fullName", "Second_Hand_Over_Needs_A_Reason"), tag("active", "true"),
        tag("description", "The first hand-over is free. From the second one on, one sentence is needed, so that the list of who knows what can be corrected."),
        "<errorConditionFormula>AND(\n    NOT(ISNEW()),\n    ISCHANGED(OwnerId),\n    PRIORVALUE(Hand_Overs__c) &gt;= 1,\n    ISBLANK(Hand_Over_Reason__c)\n)</errorConditionFormula>",
        tag("errorDisplayField", "Hand_Over_Reason__c"), tag("errorMessage", "This request changes hands for the second time. Please write one sentence why.")))  # fmt: skip
    put("objects/Case/listViews/Take_These_First.listView-meta.xml", xml("ListView", tag("fullName", "Take_These_First"), *(tag("columns", c) for c in ("CASES.CASE_NUMBER", "CASES.SUBJECT", "Report_Subject__c", "Due_Date__c", "CORE.USERS.ALIAS", "CASES.STATUS", "Hand_Overs__c")),
        tag("filterScope", "Everything"), "<filters><field>CASES.STATUS</field><operation>notEqual</operation><value>Closed</value></filters>", "<filters><field>Report_Subject__c</field><operation>notEqual</operation></filters>", tag("label", "Take these first")))  # fmt: skip
    put(
        "queues/Reporting_Desk.queue-meta.xml",
        xml("Queue", tag("doesSendEmailToMembers", "false"), tag("name", "Reporting Desk"), "<queueSobject><sobjectType>Case</sobjectType></queueSobject>"),
    )
    put("reports/Reporting_Desk.reportFolder-meta.xml", xml("ReportFolder", tag("accessType", "Public"), tag("name", "Reporting Desk"), tag("publicFolderAccess", "ReadOnly")))
    put(
        "reports/Reporting_Desk/Open_Oldest_Date_First.report-meta.xml",
        report(
            "Open requests, oldest date first",
            "The morning list. The oldest promised date comes first, not the newest request.",
            ["CASE_NUMBER", "SUBJECT", "Case.Due_Date__c", "OWNER", "STATUS", "Case.Hand_Overs__c"],
            [("STATUS", "notEqual", "Closed"), ("Case.Report_Subject__c", "notEqual", "")],
            sort="Case.Due_Date__c",
        ),
    )
    put(
        "reports/Reporting_Desk/One_Person_Only.report-meta.xml",
        report(
            "Answered requests by subject and person",
            "Shows subjects that only one person answers. They need a guide and a second person.",
            ["CASE_NUMBER", "SUBJECT", "OWNER", "CLOSED_DATEONLY"],
            [("STATUS", "equals", "Closed"), ("Case.Report_Subject__c", "notEqual", "")],
            group="Case.Report_Subject__c",
        ),
    )
    rights = [
        f"<fieldPermissions><editable>{str(n not in SEEN).lower()}</editable><field>Case.{n}</field><readable>true</readable></fieldPermissions>"
        for n in sorted(f[0] for f in FIELDS)
    ]
    put("permissionsets/Reporting_Desk.permissionset-meta.xml", xml("PermissionSet", *(f"<classAccesses><apexClass>{c}</apexClass><enabled>true</enabled></classAccesses>" for c in ("ReportRequests", "WorkingDays")), tag("description", "For the colleagues of the reporting desk. The two counted fields can be read, not changed."), *rights,
        tag("hasActivationRequired", "false"), tag("label", "Reporting Desk"),
        "<objectPermissions><allowCreate>true</allowCreate><allowDelete>false</allowDelete><allowEdit>true</allowEdit><allowRead>true</allowRead><modifyAllRecords>false</modifyAllRecords><object>Case</object><viewAllRecords>false</viewAllRecords></objectPermissions>"))  # fmt: skip
    for name in ("WorkingDays", "ReportRequests", "ReportRequestsTest"):
        put(f"classes/{name}.cls", (HERE / "apex" / f"{name}.cls").read_text())
        put(f"classes/{name}.cls-meta.xml", xml("ApexClass", tag("apiVersion", API), tag("status", "Active")))
    put("triggers/ReportRequestTrigger.trigger", (HERE / "apex" / "ReportRequestTrigger.trigger").read_text())
    put("triggers/ReportRequestTrigger.trigger-meta.xml", xml("ApexTrigger", tag("apiVersion", API), tag("status", "Active")))


if __name__ == "__main__":
    write()
    print(sum(1 for f in (HERE / "force-app").rglob("*") if f.is_file()), "files")
