"""The three flows, followed step by step with invented services. Most tests are about the day on which something goes wrong."""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "power-platform" / "simulator"))
from flowsim import ConnectorError, NoAnswer, run  # noqa: E402

SOLUTION = ROOT / "power-platform" / "solution"
MONTH = {"[Month]": "2026-10", "[MonthName]": "October 2026", "[Decision]": "Publish with a note", "[People]": "2,020,602", "[Best]": "2,020,870", "[Difference]": "3,013"}
UNITS = [{"Units[Unit]": "Army National Guard", "[Open]": 563}, {"Units[Unit]": "Forest Service", "[Open]": 456}]
NOW = "2026-11-24T00:05:00+00:00"  # a Tuesday morning


class Office:
    """SharePoint, Outlook, Teams, Approvals and Power BI, all invented. It remembers what it was asked to do."""

    def __init__(self, lists=None, month=None, answers=("Approve",), broken=()):
        self.lists, self.month, self.answers, self.broken = lists or {}, MONTH | (month or {}), list(answers), broken
        self.mails, self.posts, self.changes, self.new, self.asked = [], [], [], [], []

    def services(self):
        def approve(p):
            self.asked.append(p)
            answer = self.answers.pop(0)
            if answer is None:
                raise NoAnswer
            return {"outcome": answer, "responses": [{"responder": {"displayName": "Aisha"}, "comments": "Ask the Army first"}]}

        def careful(name, action):
            def call(p):
                if name in self.broken:
                    raise ConnectorError(f"{name}: 503")
                return action(p)

            return call

        services = {
            "GetItems": lambda p: {"value": self.lists.get(p["table"], [])[: p.get("$top", 100)]},
            "PatchItem": self.changes.append, "PostItem": self.new.append, "SendEmailV2": self.mails.append, "PostMessageToConversation": self.posts.append,
            "StartAndWaitForAnApproval": approve, "ExecuteDatasetQuery": lambda p: {"firstTableRows": UNITS if "TOPN" in p["query/query"] else [self.month]},
        }  # fmt: skip
        return {n: careful(n, a) for n, a in services.items()}

    def to(self, address):
        return [m for m in self.mails if m["emailMessage/To"].startswith(address)]


def release(now=NOW, **office):
    o = Office(lists={"Reporting days": [{"ID": 7, "Title": "2026-11-24", "Status": "Planned"}]} | office.pop("lists", {}), **office)
    return o, run("ReleaseTheMonthlyNumbers", o.services(), now=now)


# ---- the monthly numbers


def test_nothing_happens_on_other_days():
    o = Office()
    assert run("ReleaseTheMonthlyNumbers", o.services(), now=NOW).status == "Succeeded"
    assert not o.asked and not o.mails and not o.posts


def test_a_person_says_yes_and_the_note_goes_with_the_number():
    o, r = release()
    assert r.status == "Succeeded" and len(o.asked) == 1
    text = o.to("people.report.readers")[0]["emailMessage/Body"]
    assert "2,020,602" in text and "3,013" in text and "best estimate" in text
    assert o.changes[-1]["item/Status/Value"] == "Sent" and o.changes[-1]["item/DecidedBy"] == "Aisha"


def test_a_clean_month_goes_out_without_a_note():
    o, _ = release(month={"[Decision]": "Publish"})
    assert "Please note" not in o.to("people.report.readers")[0]["emailMessage/Body"]


def test_no_means_no():
    o, r = release(answers=("Reject",))
    assert not o.to("people.report.readers") and r.status == "Succeeded"
    assert o.changes[-1]["item/Status/Value"] == "Not sent" and o.changes[-1]["item/Comment"] == "Ask the Army first"
    assert "did <b>not</b> go out" in o.posts[0]["body/messageBody"]


def test_the_deputy_is_asked_when_the_lead_is_silent():
    o, r = release(answers=(None, "Approve"))
    assert [a["WebhookApprovalCreationInput/assignedTo"] for a in o.asked] == ["reporting.lead@example.com", "reporting.deputy@example.com"]
    assert len(o.to("people.report.readers")) == 1 and r.status == "Succeeded" and not o.posts


def test_two_silent_people_do_not_release_anything():
    o, r = release(answers=(None, None))
    assert not o.to("people.report.readers") and o.changes[-1]["item/Comment"] == "Nobody answered" and r.status == "Succeeded"


def test_numbers_that_do_not_add_up_stay_here_and_the_units_are_asked():
    o, r = release(month={"[Decision]": "Hold"}, lists={"Units": [{"Title": "Army National Guard", "Contact": "guard@example.com"}]})
    assert not o.asked and r.status == "Succeeded"
    assert "comes later" in o.to("people.report.readers")[0]["emailMessage/Subject"] and "2,020,602" not in o.to("people.report.readers")[0]["emailMessage/Body"]
    assert len(o.to("guard")) == 2 and len(o.new) == 2 and "do not send names" in o.to("guard")[0]["emailMessage/Body"]
    assert o.changes[-1]["item/Title"] == "2026-11-25"  # it tries again tomorrow


def test_an_old_file_is_never_sent_as_the_new_month():
    o, _ = release(month={"[Month]": "2026-09", "[MonthName]": "September 2026"})
    assert not o.mails and not o.asked and "has not arrived" in o.posts[0]["body/messageBody"]


@pytest.mark.parametrize("service", ["GetItems", "ExecuteDatasetQuery", "SendEmailV2", "PatchItem"])
def test_a_broken_service_is_reported_to_the_team(service):
    o, r = release(broken=(service,))
    assert r.status == "Failed" and "has stopped" in o.posts[-1]["body/messageBody"]


# ---- a new request

FACTS = {"ID": 41, "Title": "Headcount of engineers", "Subject": {"Value": "Headcount"}, "Email": "maria@example.com", "ForWhom": "Head of engineering", "Decision": "How many people to hire in 2027",
         "AsOf": "October 2026", "Group": "Engineers in all units", "NeededBy": "2026-12-15", "SinglePeople": False}  # fmt: skip
KNOWS = [{"Title": "Headcount", "Owner": "ben@example.com", "Deputy": "chitra@example.com", "AwayUntil": None}]


def request(lists=None, answers=("Approve",), broken=(), **changed):
    o = Office(lists={"Who knows what": KNOWS, "Holidays": []} | (lists or {}), answers=answers, broken=broken)
    return o, run("NewRequest", o.services(), now=NOW, trigger={"body": FACTS | changed})


def test_a_complete_request_gets_one_owner_and_one_date():
    o, r = request()
    assert r.status == "Succeeded" and o.changes == [o.changes[0]]
    assert o.changes[0]["item/Owner"] == "ben@example.com" and o.changes[0]["item/Due"] == "2026-12-01"  # five working days after Tuesday 24 November
    assert "How many people to hire in 2027" in o.to("maria")[0]["emailMessage/Body"]


def test_everything_that_is_missing_is_asked_in_one_message():
    o, r = request(Decision="", AsOf=None, NeededBy=None)
    body = o.to("maria")[0]["emailMessage/Body"]
    assert len(o.mails) == 1 and [q in body for q in ("Which decision", "For which date", "By when", "Who needs")] == [True, True, True, False]
    assert o.changes[0]["item/Status/Value"] == "Waiting for the requester" and r.status == "Succeeded"


def test_an_earlier_wish_is_kept_when_it_is_possible():
    assert request(NeededBy="2026-11-26")[0].changes[0]["item/Due"] == "2026-11-26"
    assert request(NeededBy="2026-11-24")[0].changes[0]["item/Due"] == "2026-11-25"  # today is not possible, the next working day is


def test_holidays_are_not_working_days():
    o, _ = request(lists={"Holidays": [{"Title": "2026-11-26"}, {"Title": "2026-11-27"}]})
    assert o.changes[0]["item/Due"] == "2026-12-03"


def test_the_deputy_gets_the_request_when_the_owner_is_away():
    o, _ = request(lists={"Who knows what": [KNOWS[0] | {"AwayUntil": "2026-11-27"}]})
    assert o.changes[0]["item/Owner"] == "chitra@example.com"
    assert request(lists={"Who knows what": [KNOWS[0] | {"AwayUntil": "2026-11-20"}]})[0].changes[0]["item/Owner"] == "ben@example.com"


def test_a_subject_that_nobody_knows_goes_to_the_lead():
    assert request(lists={"Who knows what": []})[0].changes[0]["item/Owner"] == "reporting.lead@example.com"


def test_data_about_single_people_needs_the_data_owner():
    o, _ = request(SinglePeople=True)
    assert len(o.asked) == 1 and o.changes[0]["item/Status/Value"] == "In work"


@pytest.mark.parametrize("answer", ["Reject", None])
def test_without_a_yes_only_groups_are_offered(answer):
    o, r = request(SinglePeople=True, answers=(answer,))
    assert "groups of 10 or more" in o.to("maria")[0]["emailMessage/Body"] and o.changes[0]["item/Status/Value"] == "Offered groups instead" and r.status == "Succeeded"


def test_similar_answers_are_sent_along():
    o, _ = request(lists={"Report requests": [{"Title": "Headcount of nurses, 2026"}]})
    assert "Headcount of nurses, 2026" in o.to("maria")[0]["emailMessage/Body"]


def test_a_request_is_never_lost_without_a_word():
    o, r = request(broken=("PatchItem",))
    assert r.status == "Failed" and "Give_it_to_one_person" in o.posts[0]["body/messageBody"]


# ---- the morning list


def test_the_morning_list_counts_late_requests():
    items = [{"Title": "Pay by grade", "Due": "2026-11-20", "Owner": "ben@example.com"}, {"Title": "Leavers", "Due": "2026-11-24", "Owner": None}]
    o = Office(lists={"Report requests": items})
    assert run("MorningList", o.services(), now=NOW).status == "Succeeded"
    assert "2 open requests, 1 of them late" in o.posts[0]["body/messageBody"] and "<td>nobody yet</td>" in o.posts[0]["body/messageBody"]
    assert "Leavers" in o.to("reporting.lead")[0]["emailMessage/Body"]


def test_no_list_when_nothing_is_open():
    o = Office()
    run("MorningList", o.services(), now=NOW)
    assert not o.posts and not o.mails


# ---- the solution folder


def test_the_solution_is_complete():
    roots = ET.parse(SOLUTION / "Other" / "Solution.xml").getroot().iter("RootComponent")
    listed = {(r.get("id") or r.get("schemaName")).strip("{}").lower() for r in roots}
    flows = {re.search(r"-([0-9A-F-]{36})\.json$", f.name)[1].lower() for f in (SOLUTION / "Workflows").glob("*.json")}
    settings = {f.name.lower() for f in (SOLUTION / "environmentvariabledefinitions").iterdir()}
    assert listed == flows | settings
    for f in (SOLUTION / "Workflows").glob("*.json"):
        text = f.read_text()
        d = json.loads(text)["properties"]
        assert set(re.findall(r"parameters\('(eaf_\w+)'\)", text)) == {k for k in d["definition"]["parameters"] if k.startswith("eaf_")}
        assert set(re.findall(r'"connectionName": "(\w+)"', text)) == set(d["connectionReferences"])
        assert ET.parse(f"{f}.data.xml").getroot().find("JsonFileName").text == f"/Workflows/{f.name}"


def names_inside(action: dict) -> set[str]:
    out = set()
    for block in (
        action.get("actions", {}),
        action.get("else", {}).get("actions", {}),
        action.get("default", {}).get("actions", {}),
        *(c["actions"] for c in action.get("cases", {}).values()),
    ):
        for name, inner in block.items():
            out |= {name} | names_inside(inner)
    return out


def wrong_references(actions: dict, known: set[str], loops: set[str]) -> list[str]:
    """An action may only read the result of a step that ran before it. Power Automate refuses the flow otherwise."""
    wrong = []
    for name, action in actions.items():
        before, todo = set(), list(action.get("runAfter", {}))
        while todo:
            step = todo.pop()
            if step not in before:
                before |= {step} | names_inside(actions[step])
                todo += actions[step].get("runAfter", {})
        own = {k: v for k, v in action.items() if k not in ("actions", "else", "cases", "default")}
        for kind, step in re.findall(r"(outputs|body|items|result)\('(\w+)'\)", json.dumps(own)):
            if step not in (loops if kind == "items" else known | before):
                wrong.append(f"{name} reads {step}")
        inside = loops | ({name} if action["type"] == "Foreach" else set())
        for block in (
            action.get("actions", {}),
            action.get("else", {}).get("actions", {}),
            action.get("default", {}).get("actions", {}),
            *(c["actions"] for c in action.get("cases", {}).values()),
        ):
            wrong += wrong_references(block, known | before, inside)
    return wrong


@pytest.mark.parametrize("file", sorted((SOLUTION / "Workflows").glob("*.json")), ids=lambda f: f.name.split("-")[0])
def test_every_step_reads_only_what_came_before(file):
    assert wrong_references(json.loads(file.read_text())["properties"]["definition"]["actions"], set(), set()) == []


def test_step_names_are_unique():
    for f in (SOLUTION / "Workflows").glob("*.json"):
        text = json.loads(f.read_text())["properties"]["definition"]["actions"]
        seen = []

        def walk(block, seen=seen):
            for name, action in block.items():
                seen.append(name)
                for inner in (
                    action.get("actions", {}),
                    action.get("else", {}).get("actions", {}),
                    action.get("default", {}).get("actions", {}),
                    *(c["actions"] for c in action.get("cases", {}).values()),
                ):
                    walk(inner)

        walk(text)
        assert len(seen) == len(set(seen))
