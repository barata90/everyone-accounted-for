# Requests and release

Three flows, a request form and six lists. They cover two moments in which people reports go wrong: a request with missing facts, and a number that goes out too early.

| Flow | When it starts | What it does |
| --- | --- | --- |
| Release of the monthly numbers | 8:00 on working days | On a reporting day it reads the six checks from Power BI. It asks a person before anything is sent. No answer after a day: it asks the deputy. Silence never counts as a yes. When the checks say stop, it asks the units and tells the readers that the number comes later |
| A new request | When somebody sends the form | Asks once for everything that is missing. Asks the data owner when single people are concerned. Finds the person who knows the subject, or the deputy. Names one date that skips weekends and holidays |
| The morning list | 8:30 on working days | Shows the open requests to the desk, the oldest date first, and names the ones without an owner |

Try the form and the release without an account: [the page about the systems](https://everyone-accounted-for.vercel.app/systems#form).

## Install

1. `create-lists.ps1` makes the six lists of [`lists.yml`](lists.yml) on a SharePoint site. It needs PnP PowerShell.
2. Import [`power-platform-solution.zip`](../site/public/files/power-platform-solution.zip). Choose the five connections and fill in the nine settings, such as the address of the site and the name of the reporting lead.
3. Create an empty canvas app and paste the two screens from [`app/AskForANumber.pa.yaml`](app/AskForANumber.pa.yaml) in the code view.
4. Fill the list *Who knows what* with one owner and one deputy for each subject, and the list *Holidays* with the holidays of your country.

## Change and test

`python power-platform/build.py` writes the solution, the form and the lists. `python -m pytest tests/test_flows.py` follows the flows step by step with invented services: nobody answers, the service is down, the file of last month is missing, the owner is on holiday. To pack the folder again: `pac solution pack --folder power-platform/solution --zipfile solution.zip`.

Not tested: the import into a real environment.
