# The question desk in Salesforce

A package for the standard object Case. It has one aim: a requester gets one name and one date, and nobody has to ask back three times.

| Part | What it does |
| --- | --- |
| 10 fields | Who needs the number, for which decision, for which month, for which group, by when, and what happens with the case |
| Rule *Five facts before work* | A case cannot start while a fact is missing |
| Rule *Second hand-over needs a reason* | A case may travel once. The second time, somebody has to say why |
| [`WorkingDays.cls`](apex/WorkingDays.cls) | Counts working days with the holidays that are kept in Salesforce |
| [`ReportRequests.cls`](apex/ReportRequests.cls) and its trigger | Set the promised date and count the hand-overs |
| List *Take these first* | The oldest promised date comes first |
| 2 reports | Open cases by date, and subjects that only one person solves |
| Queue and permission set | Rights for the desk, not for single names |

## Install

```bash
sf project deploy start --source-dir force-app --target-org your-org --test-level RunSpecifiedTests --tests ReportRequestsTest
sf org assign permset --name Reporting_Desk --target-org your-org
```

`python salesforce/build.py` writes the package again from the texts in this folder. `tests/salesforce/check.mjs` lets Salesforce's own library read it with every change.

Not tested: the deployment to a real organisation, and the six tests of the code, which can only run there.
