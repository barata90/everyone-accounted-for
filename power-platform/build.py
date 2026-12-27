"""Writes the Power Platform solution: three flows, their settings, the lists they use, and the request form.

    python power-platform/build.py

The flows are written as code, so that the same names and rules are used everywhere, and so that every path can be
tested without a licence (tests/test_flows.py). The result is a normal solution folder:

    pac solution pack --folder power-platform/solution --zipfile requests-and-release.zip
"""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from xml.sax.saxutils import escape

import yaml

HERE = Path(__file__).resolve().parent
OUT = HERE / "solution"
PREFIX, SOLUTION = "eaf", "RequestsAndRelease"
CONNECTORS = {
    "sharepoint": ("shared_sharepointonline", "SharePoint"), "outlook": ("shared_office365", "Office 365 Outlook"), "teams": ("shared_teams", "Microsoft Teams"),
    "approvals": ("shared_approvals", "Approvals"), "powerbi": ("shared_powerbi", "Power BI"),
}  # fmt: skip
SETTINGS = {
    "SiteUrl": ("Address of the SharePoint site with the lists", "https://example.sharepoint.com/sites/reporting"),
    "WorkspaceId": ("Power BI workspace", ""),
    "SemanticModelId": ("Power BI model with the checks", ""),
    "ReportingLead": ("Decides whether the monthly numbers go out", "reporting.lead@example.com"),
    "Deputy": ("Decides when the lead does not answer within a day", "reporting.deputy@example.com"),
    "DataOwner": ("Decides about requests for single people", "data.owner@example.com"),
    "Readers": ("Everybody who gets the monthly numbers", "people.report.readers@example.com"),
    "TeamId": ("The team in Microsoft Teams", "00000000-0000-0000-0000-000000000000"),
    "ChannelId": ("The channel of the reporting desk", "19:reporting-desk@thread.tacv2"),
}  # fmt: skip
QUESTIONS = [
    ("ForWhom", "Who needs the number?"), ("Decision", "Which decision will it support?"), ("AsOf", "For which date or month?"),
    ("Group", "For which group of people?"), ("NeededBy", "By when do you need it?"),
]  # fmt: skip


def setting(name: str) -> str:
    return f"parameters('{PREFIX}_{name}')"


def after(*names: str, on=("Succeeded",)) -> dict:
    return {n: list(on) for n in names}


def call(connector: str, operation: str, parameters: dict, run_after: dict | None = None, waits: str = "") -> dict:
    api = CONNECTORS[connector][0]
    out = {
        "type": "OpenApiConnectionWebhook" if waits else "OpenApiConnection",
        "inputs": {
            "host": {"connectionName": api, "operationId": operation, "apiId": f"/providers/Microsoft.PowerApps/apis/{api}"},
            "parameters": parameters,
            "authentication": "@parameters('$authentication')",
        },
        "runAfter": run_after or {},
    }
    return out | ({"limit": {"timeout": waits}} if waits else {})


def rows(table: str, filter_: str = "", order: str = "", top: int = 100, run_after=None) -> dict:
    more = {k: v for k, v in (("$filter", filter_), ("$orderby", order), ("$top", top)) if v}
    return call("sharepoint", "GetItems", {"dataset": f"@{setting('SiteUrl')}", "table": table} | more, run_after)


CHOICES = {"Status": "Status/Value", "Subject": "Subject/Value"}  # SharePoint keeps the text of a choice in a field called Value


def change(table: str, id_: str, title: str, fields: dict, run_after=None) -> dict:
    """An update has to repeat the title, because SharePoint asks for every required column again."""
    return call(
        "sharepoint",
        "PatchItem",
        {"dataset": f"@{setting('SiteUrl')}", "table": table, "id": id_, "item/Title": title} | {f"item/{CHOICES.get(k, k)}": v for k, v in fields.items()},
        run_after,
    )


def add(table: str, fields: dict, run_after=None) -> dict:
    return call("sharepoint", "PostItem", {"dataset": f"@{setting('SiteUrl')}", "table": table} | {f"item/{CHOICES.get(k, k)}": v for k, v in fields.items()}, run_after)


def mail(to: str, subject: str, body: str, run_after=None) -> dict:
    return call("outlook", "SendEmailV2", {"emailMessage/To": to, "emailMessage/Subject": subject, "emailMessage/Body": body, "emailMessage/Importance": "Normal"}, run_after)


def post(body: str, run_after=None) -> dict:
    where = {"poster": "Flow bot", "location": "Channel", "body/recipient/groupId": f"@{setting('TeamId')}", "body/recipient/channelId": f"@{setting('ChannelId')}"}
    return call("teams", "PostMessageToConversation", where | {"body/messageBody": body}, run_after)


def ask(who: str, title: str, details: str, waits: str, run_after=None) -> dict:
    return call("approvals", "StartAndWaitForAnApproval", {
        "approvalType": "Basic", "WebhookApprovalCreationInput/title": title, "WebhookApprovalCreationInput/assignedTo": who,
        "WebhookApprovalCreationInput/details": details, "WebhookApprovalCreationInput/enableNotifications": True}, run_after, waits)  # fmt: skip


def dax(query: str, run_after=None) -> dict:
    return call("powerbi", "ExecuteDatasetQuery", {"groupid": f"@{setting('WorkspaceId')}", "datasetid": f"@{setting('SemanticModelId')}", "query/query": query}, run_after)


def when(expression: dict, yes: dict, no: dict | None = None, run_after=None) -> dict:
    return {"type": "If", "expression": expression, "actions": yes, "else": {"actions": no or {}}, "runAfter": run_after or {}}


def compose(value, run_after=None) -> dict:
    return {"type": "Compose", "inputs": value, "runAfter": run_after or {}}


def filter_(source: str, where: str, run_after=None) -> dict:
    return {"type": "Query", "inputs": {"from": source, "where": where}, "runAfter": run_after or {}}


def guarded(work: dict, name: str) -> dict:
    """The work, and one message to the team if any step of it fails. A flow must never stop without a word."""
    return {
        "Do_the_work": {"type": "Scope", "actions": work, "runAfter": {}},
        "Find_what_failed": filter_("@result('Do_the_work')", "@or(equals(item()?['status'],'Failed'),equals(item()?['status'],'TimedOut'))", after("Do_the_work", on=("Failed", "TimedOut"))),
        "Tell_the_team": post(f"<p><b>{name} has stopped.</b> Step: @{{first(body('Find_what_failed'))?['name']}}. Please look at the run and finish this one by hand.</p>", after("Find_what_failed")),
        "End_as_failed": {"type": "Terminate", "inputs": {"runStatus": "Failed", "runError": {"code": "Stopped", "message": "@{first(body('Find_what_failed'))?['name']}"}}, "runAfter": after("Tell_the_team")},
    }  # fmt: skip


TODAY = "formatDateTime(utcNow(),'yyyy-MM-dd')"
LAST_MONTH = "formatDateTime(addToTime(startOfMonth(utcNow()),-1,'Month'),'yyyy-MM')"
weekdays = lambda hour, minute: {"Recurrence": {"type": "Recurrence", "recurrence": {"frequency": "Week", "interval": 1, "timeZone": "Singapore Standard Time",  # noqa: E731
    "schedule": {"weekDays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "hours": [hour], "minutes": [minute]}}}}  # fmt: skip

# ---- 1. the monthly numbers go out only after the checks, and only after a person has said yes
NUMBERS = """EVALUATE
VAR Newest = MAX ( Months[Month] )
VAR Now = FILTER ( Months, Months[Month] = Newest )
RETURN ROW (
    "Month", FORMAT ( Newest, "yyyy-mm" ),
    "MonthName", FORMAT ( Newest, "mmmm yyyy" ),
    "Decision", MAXX ( Now, Months[Decision] ),
    "People", FORMAT ( SUMX ( Now, Months[Reported people] ), "#,0" ),
    "Best", FORMAT ( SUMX ( Now, Months[Best people] ), "#,0" ),
    "Difference", FORMAT ( ABS ( SUMX ( Now, Months[Difference people] ) ), "#,0" )
)"""
UNITS = """EVALUATE
TOPN ( 5,
    ADDCOLUMNS ( VALUES ( Units[Unit] ), "Open", CALCULATE ( [Not explained], LASTDATE ( Months[Month] ) ) ),
    [Open], DESC
)"""
N = lambda f: f"outputs('Newest_month')?['[{f}]']"  # noqa: E731
DAY_ID, DAY = ("@first(outputs('Reporting_day')?['body/value'])?['ID']", "@first(outputs('Reporting_day')?['body/value'])?['Title']")


def released(end: str, asked: str) -> dict:
    """The numbers go out. The last message names the person who decided."""
    return {
        f"Send_to_the_readers{end}": mail(f"@{setting('Readers')}", f"Headcount of @{{{N('MonthName')}}}",
            f"<p>At the end of @{{{N('MonthName')}}} we were <b>@{{{N('People')}}}</b> people.</p>@{{if(equals({N('Decision')},'Publish'),'',concat('<p>Please note: joining and leaving records do not explain ',{N('Difference')},' of the change. Our best estimate is ',{N('Best')},' people. We are asking the units and will correct the number if needed.</p>'))}}<p>Questions? Reply to this message.</p>"),
        f"Write_down_who_decided{end}": change("Reporting days", DAY_ID, DAY, {"Status": "Sent", "Decision": f"@{N('Decision')}", "DecidedBy": f"@first(outputs('{asked}')?['body/responses'])?['responder/displayName']"}, after(f"Send_to_the_readers{end}")),
    }  # fmt: skip


def not_released(end: str, asked: str) -> dict:
    return {
        f"Write_down_the_reason{end}": change("Reporting days", DAY_ID, DAY, {"Status": "Not sent", "Comment": f"@coalesce(first(outputs('{asked}')?['body/responses'])?['comments'],'Nobody answered')"}),
        f"Tell_the_desk{end}": post(f"<p>The numbers of @{{{N('MonthName')}}} did <b>not</b> go out. The reason is in the list Reporting days.</p>", after(f"Write_down_the_reason{end}")),
    }  # fmt: skip


RELEASE = guarded({
    "Reporting_day": rows("Reporting days", f"Title eq '@{{{TODAY}}}' and Status eq 'Planned'", top=1),
    "Is_it_a_reporting_day": when({"greater": ["@length(outputs('Reporting_day')?['body/value'])", 0]}, {
        "Read_the_checks": dax(NUMBERS),
        "Newest_month": compose("@first(outputs('Read_the_checks')?['body/firstTableRows'])", after("Read_the_checks")),
        "Is_last_month_there": when({"equals": [f"@{N('Month')}", f"@{LAST_MONTH}"]}, {
            "What_do_the_checks_say": {"type": "Switch", "expression": f"@{N('Decision')}", "runAfter": {}, "cases": {
                "Hold": {"case": "Hold", "actions": {
                    "Units_to_ask": dax(UNITS),
                    "For_each_unit": {"type": "Foreach", "foreach": "@outputs('Units_to_ask')?['body/firstTableRows']", "runAfter": after("Units_to_ask"), "actions": {
                        "Contact_of_the_unit": rows("Units", "Title eq '@{items('For_each_unit')?['Units[Unit]']}'", top=1),
                        "Ask_the_unit": mail("@coalesce(first(outputs('Contact_of_the_unit')?['body/value'])?['Contact'],parameters('eaf_ReportingLead'))", f"A question about your people in @{{{N('MonthName')}}}",
                            f"<p>In the file of @{{{N('MonthName')}}}, @{{items('For_each_unit')?['[Open]']}} people of @{{items('For_each_unit')?['Units[Unit]']}} are missing, and we have no leaving record for them.</p><p>Did your file arrive complete? Did a group move to another unit? A short answer is enough. Please do not send names.</p>", after("Contact_of_the_unit")),
                        "Keep_the_question": add("Questions to units", {"Title": "@{items('For_each_unit')?['Units[Unit]']}", "Month": f"@{N('Month')}", "People": "@items('For_each_unit')?['[Open]']", "Status": "Asked"}, after("Ask_the_unit")),
                    }},
                    "Tell_the_readers_it_is_late": mail(f"@{setting('Readers')}", f"The headcount of @{{{N('MonthName')}}} comes later",
                        f"<p>The numbers of @{{{N('MonthName')}}} do not add up yet: @{{{N('Difference')}}} people are not explained. We have asked the units, and we will write again tomorrow.</p><p>Please keep using the number of the month before.</p>", after("For_each_unit")),
                    "Try_again_tomorrow": change("Reporting days", DAY_ID, "@{formatDateTime(addDays(utcNow(),1),'yyyy-MM-dd')}", {"Comment": "The checks said: do not publish yet"}, after("Tell_the_readers_it_is_late")),
                }},
            }, "default": {"actions": {
                "Ask_the_lead": ask(f"@{setting('ReportingLead')}", f"Can the headcount of @{{{N('MonthName')}}} go out?",
                    f"The checks say: @{{{N('Decision')}}}. People: @{{{N('People')}}}. Not explained: @{{{N('Difference')}}}. Best estimate: @{{{N('Best')}}}.", "P1D"),
                "Did_the_lead_say_yes": when({"equals": ["@outputs('Ask_the_lead')?['body/outcome']", "Approve"]}, released("", "Ask_the_lead"), not_released("", "Ask_the_lead"), after("Ask_the_lead")),
                "Ask_the_deputy": ask(f"@{setting('Deputy')}", f"No answer yet: can the headcount of @{{{N('MonthName')}}} go out?",
                    f"The lead did not answer within a day. The checks say: @{{{N('Decision')}}}. People: @{{{N('People')}}}. Not explained: @{{{N('Difference')}}}.", "P1D", after("Ask_the_lead", on=("TimedOut",))),
                "Did_the_deputy_say_yes": when({"equals": ["@outputs('Ask_the_deputy')?['body/outcome']", "Approve"]},
                    released("_2", "Ask_the_deputy"), not_released("_2", "Ask_the_deputy"), after("Ask_the_deputy", on=("Succeeded", "TimedOut"))),
                # one common end, so that a question that the deputy answered does not count as a broken flow
                "Decided": compose("Decided", after("Did_the_lead_say_yes", "Did_the_deputy_say_yes", on=("Succeeded", "Skipped"))),
            }}},
        }, {
            "Say_that_the_file_is_missing": post(f"<p>Today is a reporting day, but the file of last month has not arrived. The newest month is @{{{N('MonthName')}}}. Nothing was sent.</p>"),
        }, after("Newest_month")),
    }, run_after=after("Reporting_day")),
}, "Release of the monthly numbers")  # fmt: skip

# ---- 2. a request arrives: ask once for everything that is missing, find the right person, name one date
B = lambda f: f"triggerBody()?['{CHOICES.get(f, f)}']"  # noqa: E731
REQUEST = guarded({
    "The_five_facts": compose([{"question": q, "answer": f"@{B(f)}"} for f, q in QUESTIONS]),
    "What_is_missing": filter_("@outputs('The_five_facts')", "@empty(item()?['answer'])", after("The_five_facts")),
    "Is_something_missing": when({"greater": ["@length(body('What_is_missing'))", 0]}, {
        "Only_the_questions": {"type": "Select", "inputs": {"from": "@body('What_is_missing')", "select": "@concat('<li>',item()?['question'],'</li>')"}, "runAfter": {}},
        "Ask_once_for_everything": mail(f"@{B('Email')}", f"One more question about your request: @{{{B('Title')}}}",
            "<p>Thank you for your request. We can start as soon as we know this:</p><ul>@{join(body('Only_the_questions'),'')}</ul><p>Reply to this message, and we take it from there.</p>", after("Only_the_questions")),
        "Mark_as_waiting": change("Report requests", f"@{B('ID')}", f"@{B('Title')}", {"Status": "Waiting for the requester"}, after("Ask_once_for_everything")),
        "Stop_here": {"type": "Terminate", "inputs": {"runStatus": "Succeeded"}, "runAfter": after("Mark_as_waiting")},
    }, run_after=after("What_is_missing")),
    "Is_it_about_single_people": when({"equals": [f"@{B('SinglePeople')}", True]}, {
        "Ask_the_data_owner": ask(f"@{setting('DataOwner')}", f"Data about single people: @{{{B('Title')}}}",
            f"For: @{{{B('ForWhom')}}}. Decision: @{{{B('Decision')}}}. Group: @{{{B('Group')}}}. Approve only if the decision cannot be made with groups of 10 or more.", "P2D"),
        "Is_it_allowed": when({"equals": ["@outputs('Ask_the_data_owner')?['body/outcome']", "Approve"]}, {}, {
            "Offer_what_is_possible": mail(f"@{B('Email')}", f"Your request: @{{{B('Title')}}}",
                "<p>We cannot give out data about single people for this purpose.</p><p>What we can do: the same question for groups of 10 or more people. Shall we prepare it? Reply with yes, and you get it within five working days.</p>"),
            "Mark_as_offered": change("Report requests", f"@{B('ID')}", f"@{B('Title')}", {"Status": "Offered groups instead"}, after("Offer_what_is_possible")),
            "End_here": {"type": "Terminate", "inputs": {"runStatus": "Succeeded"}, "runAfter": after("Mark_as_offered")},
        }, after("Ask_the_data_owner", on=("Succeeded", "TimedOut"))),
    }, run_after=after("Is_something_missing")),
    "Who_knows_this": rows("Who knows what", f"Title eq '@{{{B('Subject')}}}'", top=1, run_after=after("Is_it_about_single_people")),
    "Holidays": rows("Holidays", run_after=after("Who_knows_this")),
    "Free_days": {"type": "Select", "inputs": {"from": "@outputs('Holidays')?['body/value']", "select": "@item()?['Title']"}, "runAfter": after("Holidays")},
    "Next_days": {"type": "Select", "inputs": {"from": "@range(1,21)", "select": "@formatDateTime(addDays(utcNow(),item()),'yyyy-MM-dd')"}, "runAfter": after("Free_days")},
    "Working_days": filter_("@body('Next_days')", "@and(greater(dayOfWeek(item()),0),less(dayOfWeek(item()),6),not(contains(body('Free_days'),item())))", after("Next_days")),
    "Due": compose(f"@if(less(formatDateTime({B('NeededBy')},'yyyy-MM-dd'),body('Working_days')[0]),body('Working_days')[0],if(less(formatDateTime({B('NeededBy')},'yyyy-MM-dd'),body('Working_days')[4]),formatDateTime({B('NeededBy')},'yyyy-MM-dd'),body('Working_days')[4]))", after("Working_days")),
    "Owner": compose(f"@if(greaterOrEquals(coalesce(first(outputs('Who_knows_this')?['body/value'])?['AwayUntil'],''),{TODAY}),first(outputs('Who_knows_this')?['body/value'])?['Deputy'],coalesce(first(outputs('Who_knows_this')?['body/value'])?['Owner'],{setting('ReportingLead')}))", after("Due")),
    "Answered_before": rows("Report requests", f"Subject eq '@{{{B('Subject')}}}' and Status eq 'Answered'", "Modified desc", 3, after("Owner")),
    "Links": {"type": "Select", "inputs": {"from": "@outputs('Answered_before')?['body/value']", "select": "@concat('<li>',item()?['Title'],'</li>')"}, "runAfter": after("Answered_before")},
    "Give_it_to_one_person": change("Report requests", f"@{B('ID')}", f"@{B('Title')}", {"Status": "In work", "Owner": "@outputs('Owner')", "Due": "@outputs('Due')"}, after("Links")),
    "Confirm": mail(f"@{B('Email')}", f"We are working on it: @{{{B('Title')}}}",
        f"<p>@{{outputs('Owner')}} takes care of your request, and you get an answer by <b>@{{outputs('Due')}}</b>.</p><p>This is what we understood: @{{{B('ForWhom')}}} needs it for this decision: @{{{B('Decision')}}}. Group: @{{{B('Group')}}}. As of: @{{{B('AsOf')}}}.</p>@{{if(empty(body('Links')),'',concat('<p>We answered similar questions before:</p><ul>',join(body('Links'),''),'</ul>'))}}<p>Something is wrong? Just reply.</p>", after("Give_it_to_one_person")),
}, "A new request")  # fmt: skip

# ---- 3. every morning: the open requests, the oldest date first
MORNING = guarded({
    "Open_requests": rows("Report requests", "Status eq 'In work'", "Due asc", 200),
    "Is_there_work": when({"greater": ["@length(outputs('Open_requests')?['body/value'])", 0]}, {
        "Late": filter_("@outputs('Open_requests')?['body/value']", f"@less(item()?['Due'],{TODAY})"),
        "Without_an_owner": filter_("@outputs('Open_requests')?['body/value']", "@empty(item()?['Owner'])", after("Late")),
        "First_ten": {"type": "Select", "inputs": {"from": "@take(outputs('Open_requests')?['body/value'],10)", "select": {"Due": "@item()?['Due']", "Request": "@item()?['Title']", "Owner": "@coalesce(item()?['Owner'],'nobody yet')"}}, "runAfter": after("Without_an_owner")},
        "As_a_table": {"type": "Table", "inputs": {"from": "@body('First_ten')", "format": "HTML"}, "runAfter": after("First_ten")},
        "Post_the_list": post("<p><b>@{length(outputs('Open_requests')?['body/value'])} open requests, @{length(body('Late'))} of them late.</b> The oldest date comes first.</p>@{body('As_a_table')}", after("As_a_table")),
        "Is_one_without_an_owner": when({"greater": ["@length(body('Without_an_owner'))", 0]}, {
            "Ask_the_lead_for_an_owner": mail(f"@{setting('ReportingLead')}", "@{length(body('Without_an_owner'))} requests have no owner", "<p>Please give each of them one name today: @{first(body('Without_an_owner'))?['Title']} is the oldest.</p>"),
        }, run_after=after("Post_the_list")),
    }, run_after=after("Open_requests")),
}, "The morning list")  # fmt: skip

NEW_ITEM = {"When_a_request_is_created": {"type": "OpenApiConnection", "recurrence": {"interval": 5, "frequency": "Minute"}, "splitOn": "@triggerOutputs()?['body/value']",
            "inputs": {"host": {"connectionName": "shared_sharepointonline", "operationId": "GetOnNewItems", "apiId": "/providers/Microsoft.PowerApps/apis/shared_sharepointonline"},
                       "parameters": {"dataset": f"@{setting('SiteUrl')}", "table": "Report requests"}, "authentication": "@parameters('$authentication')"}}}  # fmt: skip
FLOWS = {
    "ReleaseTheMonthlyNumbers": ("Release of the monthly numbers", "Reads the result of the checks. Asks a person before anything is sent, and asks the units when the numbers do not add up", weekdays(8, 0), RELEASE),
    "NewRequest": ("A new request", "Asks once for everything that is missing, protects data about single people, finds the right person and names one date", NEW_ITEM, REQUEST),
    "MorningList": ("The morning list", "Shows the open requests to the desk every working day, the oldest date first", weekdays(8, 30), MORNING),
}  # fmt: skip


def used(actions: dict) -> tuple[set[str], set[str]]:
    text = json.dumps(actions)
    return {c for c, (api, _) in CONNECTORS.items() if f'"{api}"' in text}, {s for s in SETTINGS if f"{PREFIX}_{s}'" in text}


def flow(actions: dict, trigger: dict) -> dict:
    connectors, settings = used(actions | trigger)
    parameters = {"$connections": {"defaultValue": {}, "type": "Object"}, "$authentication": {"defaultValue": {}, "type": "SecureObject"}}
    parameters |= {
        f"{PREFIX}_{s}": {"defaultValue": SETTINGS[s][1], "type": "String", "metadata": {"schemaName": f"{PREFIX}_{s}", "description": SETTINGS[s][0]}}
        for s in SETTINGS
        if s in settings
    }
    references = {
        CONNECTORS[c][0]: {"runtimeSource": "embedded", "connection": {"connectionReferenceLogicalName": f"{PREFIX}_{c}"}, "api": {"name": CONNECTORS[c][0]}}
        for c in CONNECTORS
        if c in connectors
    }
    schema = "https://schema.management.azure.com/providers/Microsoft.Logic/schemas/2016-06-01/workflowdefinition.json#"
    return {"properties": {"connectionReferences": references, "definition": {"$schema": schema, "contentVersion": "1.0.0.0", "parameters": parameters, "triggers": trigger, "actions": actions}, "templateName": ""}, "schemaVersion": "1.0.0.0"}  # fmt: skip


def write_solution() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "Workflows").mkdir(parents=True)
    (OUT / "Other").mkdir()
    roots = []
    for key, (name, about, trigger, actions) in FLOWS.items():
        id_ = str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://github.com/barata90/everyone-accounted-for/{key}"))
        file = f"{key}-{id_.upper()}.json"
        (OUT / "Workflows" / file).write_text(json.dumps(flow(actions, trigger), indent=2) + "\n")
        (OUT / "Workflows" / f"{file}.data.xml").write_text(WORKFLOW.format(id=id_, name=escape(name), about=escape(about), file=file))
        roots.append(f'      <RootComponent type="29" id="{{{id_}}}" behavior="0" />')
    for s, (about, _) in SETTINGS.items():
        folder = OUT / "environmentvariabledefinitions" / f"{PREFIX}_{s}"
        folder.mkdir(parents=True)
        (folder / "environmentvariabledefinition.xml").write_text(
            VARIABLE.format(name=f"{PREFIX}_{s}", about=escape(about), show=escape("".join(f" {c.lower()}" if c.isupper() and i else c for i, c in enumerate(s))))
        )
        roots.append(f'      <RootComponent type="380" schemaName="{PREFIX}_{s}" behavior="0" />')
    links = "\n".join(LINK.format(name=f"{PREFIX}_{c}", show=show, api=api) for c, (api, show) in CONNECTORS.items())
    (OUT / "Other" / "Solution.xml").write_text(SOLUTION_XML.replace("ROOTS", "\n".join(roots)))
    (OUT / "Other" / "Customizations.xml").write_text(CUSTOMIZATIONS.replace("LINKS", links))
    (OUT / "Other" / "Relationships.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<EntityRelationships xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" />\n')
    values = {"EnvironmentVariables": [{"SchemaName": f"{PREFIX}_{s}", "Value": v} for s, (_, v) in SETTINGS.items()],
              "ConnectionReferences": [{"LogicalName": f"{PREFIX}_{c}", "ConnectionId": "", "ConnectorId": f"/providers/Microsoft.PowerApps/apis/{api}"} for c, (api, _) in CONNECTORS.items()]}  # fmt: skip
    (HERE / "settings.test.json").write_text(json.dumps(values, indent=2) + "\n")


WORKFLOW = """<?xml version="1.0" encoding="utf-8"?>
<Workflow WorkflowId="{{{id}}}" Name="{name}" Description="{about}" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <JsonFileName>/Workflows/{file}</JsonFileName>
  <Type>1</Type>
  <Subprocess>0</Subprocess>
  <Category>5</Category>
  <Mode>0</Mode>
  <Scope>4</Scope>
  <OnDemand>0</OnDemand>
  <TriggerOnCreate>0</TriggerOnCreate>
  <TriggerOnDelete>0</TriggerOnDelete>
  <AsyncAutodelete>0</AsyncAutodelete>
  <SyncWorkflowLogOnFailure>0</SyncWorkflowLogOnFailure>
  <StateCode>1</StateCode>
  <StatusCode>2</StatusCode>
  <RunAs>1</RunAs>
  <IsTransacted>1</IsTransacted>
  <IntroducedVersion>1.0.0.0</IntroducedVersion>
  <IsCustomizable>1</IsCustomizable>
  <BusinessProcessType>0</BusinessProcessType>
  <IsCustomProcessingStepAllowedForOtherPublishers>1</IsCustomProcessingStepAllowedForOtherPublishers>
  <PrimaryEntity>none</PrimaryEntity>
  <LocalizedNames>
    <LocalizedName languagecode="1033" description="{name}" />
  </LocalizedNames>
</Workflow>
"""
VARIABLE = """<environmentvariabledefinition schemaname="{name}">
  <description default="{about}">
    <label description="{about}" languagecode="1033" />
  </description>
  <displayname default="{show}">
    <label description="{show}" languagecode="1033" />
  </displayname>
  <introducedversion>1.0.0.0</introducedversion>
  <iscustomizable>1</iscustomizable>
  <isrequired>1</isrequired>
  <type>100000000</type>
</environmentvariabledefinition>
"""
LINK = """    <connectionreference connectionreferencelogicalname="{name}">
      <connectionreferencedisplayname>{show}</connectionreferencedisplayname>
      <connectorid>/providers/Microsoft.PowerApps/apis/{api}</connectorid>
      <iscustomizable>1</iscustomizable>
      <statecode>0</statecode>
      <statuscode>1</statuscode>
    </connectionreference>"""
CUSTOMIZATIONS = """<?xml version="1.0" encoding="utf-8"?>
<ImportExportXml xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <Entities />
  <Roles />
  <Workflows />
  <FieldSecurityProfiles />
  <Templates />
  <EntityMaps />
  <EntityRelationships />
  <OrganizationSettings />
  <optionsets />
  <CustomControls />
  <SolutionPluginAssemblies />
  <EntityDataProviders />
  <connectionreferences>
LINKS
  </connectionreferences>
  <Languages>
    <Language>1033</Language>
  </Languages>
</ImportExportXml>
"""
SOLUTION_XML = f"""<?xml version="1.0" encoding="utf-8"?>
<ImportExportXml version="9.1.0.643" SolutionPackageVersion="9.1" languagecode="1033" generatedBy="CrmLive" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <SolutionManifest>
    <UniqueName>{SOLUTION}</UniqueName>
    <LocalizedNames>
      <LocalizedName description="Requests and release" languagecode="1033" />
    </LocalizedNames>
    <Descriptions />
    <Version>1.0.0.0</Version>
    <Managed>0</Managed>
    <Publisher>
      <UniqueName>EveryoneAccountedFor</UniqueName>
      <LocalizedNames>
        <LocalizedName description="Everyone Accounted For" languagecode="1033" />
      </LocalizedNames>
      <Descriptions />
      <EMailAddress xsi:nil="true"></EMailAddress>
      <SupportingWebsiteUrl xsi:nil="true"></SupportingWebsiteUrl>
      <CustomizationPrefix>{PREFIX}</CustomizationPrefix>
      <CustomizationOptionValuePrefix>52740</CustomizationOptionValuePrefix>
      <Addresses />
    </Publisher>
    <RootComponents>
ROOTS
    </RootComponents>
    <MissingDependencies />
  </SolutionManifest>
</ImportExportXml>
"""


# ---- the request form: five questions on one screen, and the state of my own requests on a second one
INK, MIST, ROSE, WHITE = "RGBA(43, 24, 64, 1)", "RGBA(247, 243, 250, 1)", "RGBA(221, 27, 81, 1)", "RGBA(255, 255, 255, 1)"


def control(name: str, kind: str, x: int, y: int, w: int, h: int, more: dict | None = None, **properties: str) -> dict:
    values = {"X": x, "Y": y, "Width": w, "Height": h} | properties
    return {name: {"Control": kind} | (more or {}) | {"Properties": {k: f"={v}" for k, v in values.items()}}}


def words(name: str, text: str, x: int, y: int, w: int, h: int = 34, size: int = 14, weight: str = "Normal", **more: str) -> dict:
    return control(name, "Label", x, y, w, h, Text=f'"{text}"' if not text.startswith("=") else text[1:], Size=size, Color=INK, FontWeight=f"FontWeight.{weight}", **more)


def form() -> dict:
    box = {
        "BorderColor": INK,
        "BorderThickness": 1,
        "Size": 14,
        "Color": INK,
        "Fill": WHITE,
        "RadiusTopLeft": 6,
        "RadiusTopRight": 6,
        "RadiusBottomLeft": 6,
        "RadiusBottomRight": 6,
    }
    lists = yaml.safe_load((HERE / "lists.yml").read_text())["lists"]
    subjects = next(c["choices"] for c in lists[0]["columns"] if c["name"] == "Subject")
    ask, y = [words("Heading", "Ask for a number", 48, 32, 800, 56, 28, "Bold"), words("Help", "Five answers are enough. You get one name and one date back.", 48, 88, 900)], 142
    ask += [
        words("QuestionLabel", "What do you want to know?", 48, y, 420, weight="Semibold"),
        control(
            "QuestionInput", "Classic/TextInput", 480, y, 700, 44, HintText='"One sentence, such as: headcount of engineers"', AccessibleLabel='"What do you want to know?"', **box
        ),
    ]
    ask += [
        words("SubjectLabel", "Which subject fits best?", 48, y + 58, 420, weight="Semibold"),
        control("SubjectChoice", "Classic/DropDown", 480, y + 58, 700, 44, Items=json.dumps(subjects), AccessibleLabel='"Which subject fits best?"', Size=14),
    ]
    hints = {
        "ForWhom": "Name or role",
        "Decision": "What will you do differently when you know it?",
        "AsOf": "Such as: end of October 2026",
        "Group": "Such as: all permanent staff in Malaysia",
    }
    y += 116
    for field, question in QUESTIONS[:-1]:
        ask += [
            words(f"{field}Label", question, 48, y, 420, weight="Semibold"),
            control(f"{field}Input", "Classic/TextInput", 480, y, 700, 44, HintText=f'"{hints[field]}"', AccessibleLabel=f'"{question}"', **box),
        ]
        y += 58
    ask += [
        words("NeededByLabel", QUESTIONS[-1][1], 48, y, 420, weight="Semibold"),
        control("NeededByInput", "Classic/DatePicker", 480, y, 700, 44, DefaultDate="DateAdd(Today(), 7, TimeUnit.Days)", AccessibleLabel=f'"{QUESTIONS[-1][1]}"', Size=14),
    ]
    ask += [control("SinglePeopleBox", "Classic/CheckBox", 480, y + 54, 700, 40, Text='"I need names or data about single people"', Size=14, Color=INK)]
    ask += [
        words(
            "PrivacyNote",
            "Then the data owner has to agree first. Groups of 10 or more people are possible without that step.",
            480,
            y + 92,
            700,
            40,
            12,
            Visible="SinglePeopleBox.Value",
        )
    ]
    empty = ", ".join(f"IsBlank({n}.Text)" for n in ("QuestionInput", *(f"{f}Input" for f, _ in QUESTIONS[:-1])))
    record = ", ".join(["Title: QuestionInput.Text", "Subject: {Value: SubjectChoice.Selected.Value}", *(f"{f}: {f}Input.Text" for f, _ in QUESTIONS[:-1]),
                        "NeededBy: NeededByInput.SelectedDate", "SinglePeople: SinglePeopleBox.Value", "Email: User().Email", 'Status: {Value: "New"}'])  # fmt: skip
    send = f"If(Or({empty}), Notify(\"Please answer all questions. A missing answer is the most common reason for a late reply.\", NotificationType.Warning), Patch('Report requests', Defaults('Report requests'), {{{record}}}); Notify(\"Thank you. You get a name and a date by e-mail in a few minutes.\", NotificationType.Success); Navigate(MyRequests))"
    button = {"Fill": INK, "Color": WHITE, "HoverFill": ROSE, "Size": 15}
    ask += [
        control("SendButton", "Classic/Button", 480, y + 140, 220, 48, Text='"Send"', OnSelect=send, **button),
        control(
            "MyRequestsButton",
            "Classic/Button",
            720,
            y + 140,
            220,
            48,
            Text='"My requests"',
            OnSelect="Navigate(MyRequests)",
            Fill=WHITE,
            Color=INK,
            BorderColor=INK,
            BorderThickness=1,
            Size=15,
        ),
    ]
    line = [
        words("RowTitle", "=ThisItem.Title", 0, 10, 620, 34, 15, "Semibold"),
        words("RowOwner", '=Coalesce(ThisItem.Owner, "Nobody yet")', 640, 10, 260),
        words("RowDue", '=Coalesce(ThisItem.Due, "No date yet")', 910, 10, 160),
        words("RowStatus", "=ThisItem.Status.Value", 1080, 10, 200),
    ]
    mine = [words("MyHeading", "My requests", 48, 32, 800, 56, 28, "Bold"), words("MyHelp", "One name for every request, and the promised date.", 48, 88, 900),
            control("MyList", "Gallery", 48, 150, 1270, 500, {"Variant": "Vertical", "Children": line}, Items="SortByColumns(Filter('Report requests', Email = User().Email), \"Created\", SortOrder.Descending)", TemplateSize=56),
            control("BackButton", "Classic/Button", 48, 676, 220, 48, Text='"New request"', OnSelect="Navigate(Ask)", **button)]  # fmt: skip
    return {"Screens": {"Ask": {"Properties": {"Fill": f"={MIST}"}, "Children": ask}, "MyRequests": {"Properties": {"Fill": f"={MIST}"}, "Children": mine}}}


def write_form() -> None:
    folder = HERE / "app"
    folder.mkdir(exist_ok=True)
    head = "# The request form as Power Apps source code. In Power Apps Studio: right-click a screen in the tree view and choose Paste.\n# It needs one data source: the SharePoint list Report requests.\n"
    (folder / "AskForANumber.pa.yaml").write_text(head + yaml.safe_dump(form(), sort_keys=False, width=100000, allow_unicode=True))


def write_lists() -> None:
    """A PowerShell script that creates the lists, written from lists.yml."""
    lines = ["# Creates the SharePoint lists of this solution. Written from lists.yml by build.py.", "# Needs the module PnP.PowerShell and the right to create lists on the site.",
             "param([Parameter(Mandatory)][string]$SiteUrl, [Parameter(Mandatory)][string]$ClientId)", "Connect-PnPOnline -Url $SiteUrl -ClientId $ClientId -Interactive", ""]  # fmt: skip
    for entry in yaml.safe_load((HERE / "lists.yml").read_text())["lists"]:
        name = entry["name"]
        lines += [
            f"# {entry['about']}",
            f'if (-not (Get-PnPList -Identity "{name}" -ErrorAction SilentlyContinue)) {{ New-PnPList -Title "{name}" -Template GenericList | Out-Null }}',
        ]
        for c in entry["columns"]:
            if c["name"] == "Title":
                continue
            choices = f" -Choices {', '.join(json.dumps(x) for x in c['choices'])}" if "choices" in c else ""
            lines.append(
                f'Add-PnPField -List "{name}" -DisplayName "{c["name"]}" -InternalName "{c["name"]}" -Type {c["type"]}{choices} -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null'
            )
        lines.append("")
    (HERE / "create-lists.ps1").write_text("\n".join(lines))


if __name__ == "__main__":
    write_solution()
    write_form()
    write_lists()
    print(len(FLOWS), "flows,", len(SETTINGS), "settings, 2 screens,", len(yaml.safe_load((HERE / "lists.yml").read_text())["lists"]), "lists")
