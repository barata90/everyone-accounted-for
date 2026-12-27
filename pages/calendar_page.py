"""Which day of the month works for every office? Holidays and weekends of 21 cities in 2027."""

import datetime as dt
import json

from people.paths import DATA

from .shell import code, hint, page

YEAR = 2027
CITIES = [
    ("Kuala Lumpur", "Malaysia", "MY", "KUL", "Asia/Kuala_Lumpur"), ("Jakarta", "Indonesia", "ID", None, "Asia/Jakarta"), ("Singapore", "Singapore", "SG", None, "Asia/Singapore"),
    ("Manila", "the Philippines", "PH", None, "Asia/Manila"), ("Shanghai", "China", "CN", None, "Asia/Shanghai"), ("Tokyo", "Japan", "JP", None, "Asia/Tokyo"),
    ("Perth", "Australia", "AU", "WA", "Australia/Perth"), ("Mumbai", "India", "IN", "MH", "Asia/Kolkata"), ("Dubai", "the United Arab Emirates", "AE", None, "Asia/Dubai"),
    ("Doha", "Qatar", "QA", None, "Asia/Qatar"), ("Riyadh", "Saudi Arabia", "SA", None, "Asia/Riyadh"), ("Cairo", "Egypt", "EG", None, "Africa/Cairo"),
    ("Lagos", "Nigeria", "NG", None, "Africa/Lagos"), ("Johannesburg", "South Africa", "ZA", None, "Africa/Johannesburg"), ("London", "the United Kingdom", "GB", "ENG", "Europe/London"),
    ("Oslo", "Norway", "NO", None, "Europe/Oslo"), ("Amsterdam", "the Netherlands", "NL", None, "Europe/Amsterdam"), ("Frankfurt", "Germany", "DE", "HE", "Europe/Berlin"),
    ("Houston", "the United States", "US", None, "America/Chicago"), ("Toronto", "Canada", "CA", "ON", "America/Toronto"), ("São Paulo", "Brazil", "BR", "SP", "America/Sao_Paulo"),
]  # fmt: skip


def write():
    import holidays

    out = []
    for city, country, key, part, zone in CITIES:
        days = holidays.country_holidays(key, subdiv=part, years=YEAR, language="en_US")
        free = {}
        for day, name in sorted(days.items()):
            if day.year == YEAR:
                guess = "(estimated)" in name
                name = " and ".join(dict.fromkeys(x.replace("(estimated)", "").replace("(observed)", "").strip() for x in name.split(";")))
                free[f"{day:%m%d}"] = [name.replace("' and Mi'raj", "' Mi'raj"), int(guess)]
        out.append({"city": city, "country": country, "zone": zone, "weekend": sorted((d + 1) % 7 for d in days.weekend), "free": free})
    (DATA / "calendar.json").write_text(json.dumps({"year": YEAR, "cities": out, "package": holidays.__version__}, ensure_ascii=False))
    eid = next(dt.date(YEAR, int(d[:2]), int(d[2:])) for c in out if c["city"] == "Dubai" for d, v in c["free"].items() if "Fitr" in v[0])
    fasting = eid - dt.timedelta(days=30)
    body = f"""<div class="wrap intro"><h1>One date that works for every office</h1><p class="lead">Teams in other countries have other holidays and other weekends. Choose the offices and get a reporting day for each month of {YEAR} on which everybody is at work.</p></div>
<div class="wrap"><div class="row" id="cities" role="group" aria-label="Offices"></div>
<div class="row" style="margin:22px 0 28px"><label for="nth" style="font-weight:600">The numbers are due on working day</label><select id="nth">{"".join(f'<option value="{i}"{" selected" if i == 3 else ""}>{i}</option>' for i in (1, 2, 3, 4, 5, 6, 8, 10))}</select><span class="keys"><span><i class="k due"></i>Reporting day</span><span><i class="k part"></i>Some offices are closed</span><span><i class="k none"></i>All offices are closed</span></span></div>
{hint("Click a day.", "The card says who is at work and what happens on this day.", ("#year button.due", "#year button.part", "#year button.none"))}
<div class="with-answer"><div class="year" id="year"></div><div><div class="answer in" id="said" data-act="Click a day" aria-live="polite" style="position:sticky;top:18px"><h2>&nbsp;</h2></div></div></div></div>

<section class="soft" style="margin-top:60px"><div class="wrap"><h2>The reporting days of {YEAR}</h2><p id="sum" style="margin:10px 0 20px;max-width:78ch"></p><div class="scroll"><table class="folds" id="dates"></table></div><div class="row" style="margin-top:18px"><button class="btn small" type="button" id="ics">Save the dates for my calendar</button><button class="btn small" type="button" id="csv">Save as a list</button></div></div></section>

<section><div class="wrap"><h2>When can all of them talk?</h2><p style="margin:10px 0 24px;max-width:78ch">Office hours from 8:00 to 17:00 local time, on the day that you chose above.</p>{hint("Click an office.", "The card shows the day from there.")}<div class="with-answer"><div id="clock"></div><div class="answer move" id="clock-said" data-act="Click an office" aria-live="polite"><h2>&nbsp;</h2></div></div></div></section>

<section class="soft"><div class="wrap two"><div><h2>What a calendar does not show</h2></div><div>
<p>In {YEAR}, Ramadan is expected from about {fasting.day} {fasting:%B} to {(eid - dt.timedelta(days=1)).day} {eid - dt.timedelta(days=1):%B}. In many offices the working day is shorter in this month, and I would not ask for an answer in the late afternoon.</p>
<p style="margin-top:12px">In Norway many people are away for most of July. A deadline in July needs a name for every absent colleague.</p>
<p style="margin-top:12px">Between a holiday and a weekend many people take one more day off. I ask the local colleague before I fix a date, because no list knows this.</p>
<p class="note" style="margin-top:18px">Holidays: open source package <a href="https://pypi.org/project/holidays/">holidays</a>, version {holidays.__version__}, nationwide or for the region of the city. Dates that depend on the moon are estimates. {code("pages/calendar_page.py", "The code")}</p></div></div></section>"""
    style = """#cities .btn{min-height:42px;padding:7px 14px;font-size:16px}.keys{display:flex;flex-wrap:wrap;gap:6px 20px;font-size:16px;margin-left:auto}.keys span{display:inline-flex;align-items:center;gap:8px}.k{width:18px;height:18px;border-radius:5px;display:inline-block}.k.due{background:#067a73}.k.part{background:var(--move-soft);box-shadow:inset 0 0 0 1.5px var(--move)}.k.none{background:#ebe5f0}
.year{display:grid;grid-template-columns:repeat(3,1fr);gap:28px 30px}.mon h3{font-size:18px;margin-bottom:8px}.mon ol{list-style:none;display:grid;grid-template-columns:repeat(7,1fr);gap:3px}.mon .w{font-size:13px;color:var(--ink-3);text-align:center}
.mon button{width:100%;aspect-ratio:1;min-height:24px;border:0;border-radius:7px;background:#fff;font-size:15px;cursor:pointer;padding:0}.mon button:hover{box-shadow:inset 0 0 0 2px var(--ink-3)}.mon .none{background:#ebe5f0;color:var(--ink-2)}.mon .part{background:var(--move-soft)}.mon .due{background:#067a73;color:#fff;font-weight:700}.mon [aria-pressed=true]{box-shadow:inset 0 0 0 2.5px var(--ink)}
#dates td:first-child,#dates b{white-space:nowrap}.hours{display:grid;gap:8px}.hours button{display:grid;grid-template-columns:140px 1fr;gap:14px;align-items:center;width:100%;border:0;background:none;padding:4px 0;text-align:left;cursor:pointer;font-weight:560}.hours .day{position:relative;height:30px;border-radius:7px;background:#f1ecf5;overflow:hidden}.hours .day i{position:absolute;top:0;bottom:0;background:var(--out)}.hours .day i.shut{background:var(--stay)}.hours [aria-pressed=true] .day{box-shadow:0 0 0 2.5px var(--ink)}.hours .both{position:absolute;top:0;bottom:0;background:var(--in)}.scale{display:grid;grid-template-columns:140px 1fr;gap:14px;font-size:14px;color:var(--ink-3)}.scale div{display:flex;justify-content:space-between}
@media(max-width:1100px){.year{grid-template-columns:repeat(2,1fr)}}@media(max-width:640px){.year{grid-template-columns:none;grid-auto-flow:column;grid-auto-columns:86%;overflow-x:auto;scroll-snap-type:x mandatory;gap:22px;padding-bottom:10px}.mon{scroll-snap-align:start}.keys{margin-left:0}.hours button,.scale{grid-template-columns:92px 1fr;gap:10px}}"""
    page(
        "calendar",
        f"Reporting days for every country, {YEAR}",
        "Choose offices in 21 cities and get one reporting day a month on which everybody is at work, with the reason for each date.",
        body,
        "/calendar",
        ["calendar"],
        style=style,
    )
