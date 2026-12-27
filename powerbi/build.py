"""The same dashboard as a Power BI project: a semantic model in TMDL and a report in PBIR, plain text that Git can compare.

Tables, relationships, measures and pages come from nusabi/report.py, so the Power BI file and the NusaBI file stay equal.
The model reads the Parquet files that the site publishes. Open `Everyone Accounted For.pbip` in Power BI Desktop and press Refresh.

Some charts of NusaBI do not exist in Power BI. The balance becomes a bar chart of the reasons, the moves become a table, the
pyramid becomes two bars for each age, the board of checks becomes a coloured matrix, and the automatic reading becomes a measure
that writes the sentence in DAX. A heading or a title with numbers in it becomes such a measure too, so it follows every filter. The
rule that hides groups with fewer than ten people is part of the measures, as in NusaBI. A chart that ignores the clicks on another
chart does so here as well.

Power BI has no chart for the tests, the drivers, the similar groups and the sliders of NusaBI. The pages that are made of them
(why people quit, side by side, what if) and two charts about the question desk stay in NusaBI. Their formulas are in the model.

    python -m powerbi.build
"""

import hashlib
import json
import re
import shutil
import uuid
from pathlib import Path

import pyarrow.parquet as pq

from nusabi.report import Report, arrow
from people.paths import SITE

HERE = Path(__file__).parent
NAME = "Everyone Accounted For"
DATA = "https://everyone-accounted-for.vercel.app/bi/"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
TYPES = {"integer": "int64", "decimal": "double", "text": "string", "boolean": "boolean", "date": "dateTime"}
PALETTE = ["#09A198", "#553CAC", "#CE7C11", "#DD1B51", "#8D86A3", "#2F7FC1", "#7D8F1D", "#A2542F"]  # the same order as in NusaBI
INK, GREY = "#2B1840", "#6E6179"
ONLY_NUSABI = {"drivers", "cohort", "breakdown", "multiples", "groups", "parameter", "sensitivity", "compare"}
STATES = {
    "Why": {"Quit": 1, "Retired": 5, "Moved to another agency": 0, "Contract ended or dismissed": 2, "Job cuts": 3, "Other": 4},
    "Kind": {"Joined": 0, "Left": 1, "Moved": 2, "Not explained": 3, "Small numbers": 4},
    "Industry": {"All private industries": 4, "Federal government": 1, "Private education and health": 0, "Professional and business services": 2},
    "Grade": {"Grade 5": 4, "Grade 7": 0, "Grade 9": 5, "Grade 11": 1, "Grade 13": 2},
}  # fmt: skip


def paint(slot: int) -> str:
    """The colour of a slot. A slot behind the palette is the dark colour of the text."""
    return PALETTE[slot] if slot < len(PALETTE) else INK


def guid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"everyone-accounted-for/{name}"))


def short(name: str) -> str:
    return hashlib.sha1(name.encode()).hexdigest()[:20]


def slug(name: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in name.lower())


# ---------------------------------------------------------------- the model, in TMDL


def quoted(name: str) -> str:
    return name if name.isalnum() else "'" + name.replace("'", "''") + "'"


def format_string(f: dict) -> str:
    decimals = f.get("decimals", 0)
    number = "#,0" + ("." + "0" * decimals if decimals else "")
    if f["kind"] == "percent":
        return "0" + ("." + "0" * decimals if decimals else "") + "%"
    if f["kind"] == "currency":
        sign = {"USD": '"$"', "EUR": '"€"'}[f["currency"]]
        return f'{sign}#,0.0,,"M"' if f.get("compact") else sign + number
    return number


def shared_pages(r: Report) -> list[dict]:
    """The pages that both tools can show. Rows that only held a chart of NusaBI are closed up."""
    out = []
    for page in r.pages:
        kept = [v for v in page["visuals"] if v["type"] not in ONLY_NUSABI]
        if len(kept) * 2 < len(page["visuals"]) * 1.5 or any(v["type"] in ("parameter", "sensitivity") for v in page["visuals"]):
            continue
        used = {y for v in kept for y in range(v["layout"]["y"], v["layout"]["y"] + v["layout"]["h"])}
        up = lambda y: sum(1 for k in range(y) if k not in used)  # noqa: B023, E731
        moved = [v | {"layout": v["layout"] | {"y": v["layout"]["y"] - up(v["layout"]["y"])}} for v in kept]
        out.append(page | {"visuals": [part for v in moved for part in parts(v)]})
    return out


LIVE = re.compile(r"\{([^{}]+)\}")


def parts(v: dict) -> list[dict]:
    """A block of text with numbers in it becomes two visuals, one for the heading and one for the text below it."""
    text, box = v["options"].get("text", {}), v["layout"]
    if v["type"] != "text" or not (LIVE.search(text.get("heading", "")) or LIVE.search(text.get("body", ""))) or not text.get("body"):
        return [v]
    head = v | {"layout": box | {"h": box["h"] - 2}, "options": v["options"] | {"text": text | {"body": ""}}}
    body = v | {"id": v["id"] + "_body", "layout": box | {"y": box["y"] + box["h"] - 2, "h": 2}, "options": v["options"] | {"text": text | {"heading": ""}}}
    return [head, body]


def live_text(r: Report, text: str) -> str:
    """A sentence with {Measure name} in it, as DAX."""
    by_name, parts = {m["name"]: m for m in r.measures}, []
    for i, part in enumerate(LIVE.split(text)):
        if i % 2:
            shape = by_name[part]["format"]
            pattern = format_string(shape).replace('"', '""')
            written = f"[{part}]" if shape["kind"] == "text" else f'FORMAT([{part}], "{pattern}")'
            parts.append(f'IF(ISBLANK([{part}]), "{shape["blank"]}", {written})' if "blank" in shape else written)
        elif part:
            parts.append('"' + part.replace('"', '""').replace("\n", '" & UNICHAR(10) & "') + '"')
    return " & ".join(parts)


def without_numbers(title: str) -> str:
    """A title without its live parts, for the names and descriptions that cannot change."""
    return re.sub(r"(,| in|:)? ?" + LIVE.pattern, "", title)


def titles(r: Report) -> dict:
    """The titles that follow the month or the reason of a click, each as a measure that writes the title."""
    out = {}
    for page in shared_pages(r):
        for v in page["visuals"]:
            if v["type"] != "text" and LIVE.search(v.get("title", "")):
                first = next(m for m in r.measures if m["name"] == LIVE.search(v["title"])[1])
                out[v["id"]] = {"name": f"Title: {without_numbers(v['title'])} ({page['name']})", "tableId": first["tableId"], "expression": live_text(r, v["title"])}
    return out


def headings(r: Report) -> dict:
    """The headings and texts that hold numbers, each as a measure that writes the sentence."""
    out = {}
    for page in shared_pages(r):
        for v in page["visuals"]:
            text = v["options"].get("text", {})
            words, kind = (text["heading"], "Heading") if text.get("heading") else (text.get("body", ""), "Text")
            if v["type"] == "text" and LIVE.search(words):
                first = next(m for m in r.measures if m["name"] == LIVE.search(words)[1])
                out[v["id"]] = {"name": f"{kind}, in words ({page['name']})", "tableId": first["tableId"], "expression": live_text(r, words)}
    return out


def readings(r: Report) -> dict:
    """The automatic reading of NusaBI, written as DAX: the largest item, its share, the total and how many items there are."""
    names, by_id, out = {t["id"]: t["name"] for t in r.tables()}, {m["id"]: m for m in r.measures}, {}
    for page in shared_pages(r):
        for v in page["visuals"]:
            if v["type"] != "reading":
                continue
            axis, m, o = v["fields"]["axis"][0], by_id[v["fields"]["values"][0]["measureId"]], v["options"]
            words = o["words"]
            column, thing = f"{quoted(names[axis['tableId']])}[{axis['column']}]", words.get("what") or m["name"][0].lower() + m["name"][1:]
            show = lambda x: f"FORMAT({x}, {json.dumps(format_string(m['format'])).replace(chr(92) + chr(34), chr(34) * 2)})"  # noqa: B023, E731
            start = f'VAR items = FILTER(ADDCOLUMNS(VALUES({column}), "@v", [{m["name"]}]), [@v] <> BLANK())\nVAR best = TOPN(1, items, [@v], DESC)\nVAR name = CONCATENATEX(best, {column}, " and ")\n'
            if m["format"]["kind"] == "percent":
                rest = f'VAR worst = TOPN(1, items, [@v], ASC)\nRETURN "It runs from " & {show("MINX(items, [@v])")} & " (" & CONCATENATEX(worst, {column}, " and ") & ") to " & {show("MAXX(items, [@v])")} & " (" & name & ")."'
            elif o.get("overlap") or m["id"] == "b_pick":  # inside a unit, people who came and people who went cancel out, so the units do not add up to the total
                rest = f'RETURN "The highest is " & name & " with " & {show("MAXX(best, [@v])")} & "."'
            else:
                rest = f'VAR total = [{m["name"]}]\nRETURN IF(ISBLANK(total), "Nothing is left with this selection.", name & " holds " & FORMAT(DIVIDE(MAXX(best, [@v]), total), "0%") & " of the {thing}. In total " & {show("total")} & ", over " & COUNTROWS(items) & " {words["many"]}.")'
            out[v["id"]] = {"name": f"{without_numbers(v['title'])} ({page['name']})", "tableId": m["tableId"], "expression": start + rest}
    return out


def described(text: str, indent: str) -> str:
    return f"{indent}/// {text.strip()}\n" if text.strip() else ""


def table_tmdl(r: Report, meta: dict) -> str:
    name = meta["name"]
    hidden, sort = set(meta.get("hiddenColumns", ())), meta.get("sortBy", {})
    means = lambda key: r.govern["entries"].get(key, {}).get("description", "")  # noqa: E731
    out = [f"{described(means('table:' + meta['id']), '')}table {quoted(name)}\n\tlineageTag: {guid('table/' + name)}\n"]
    if meta.get("dateTable"):
        out[0] += "\tdataCategory: Time\n"
    for id_, m in (readings(r) | headings(r) | {f"title/{k}": x for k, x in titles(r).items()}).items():
        if m["tableId"] == meta["id"]:
            body = m["expression"].replace("\n", "\n\t\t\t")
            about = (
                "The title of a chart. It follows the month or the reason that is clicked."
                if id_.startswith("title/")
                else "Writes the main point in words, from the numbers that are on the page."
            )
            out.append(f"\t/// {about}\n\tmeasure {quoted(m['name'])} =\n\t\t\t{body}\n\t\tlineageTag: {guid('reading/' + id_)}\n")
    for m in r.measures:
        if m["tableId"] == meta["id"]:
            pattern = format_string(m["format"]).replace('"', '""')
            shape = "" if m["format"]["kind"] == "text" else f'\t\tformatString: "{pattern}"\n'
            rule = m.get("smallest")
            formula = f"IF([{next(x['name'] for x in r.measures if x['id'] == rule['of'])}] >= {rule['min']}, {m['expression']})" if rule else m["expression"]
            out.append(f"{described(m.get('description', ''), chr(9))}\tmeasure {quoted(m['name'])} = {formula}\n{shape}\t\tlineageTag: {guid('measure/' + m['id'])}\n")
    for c in meta["columns"]:
        lines = [f"\tcolumn {quoted(c['name'])}", f"\t\tdataType: {TYPES[c['dataType']]}"]
        if c["name"] in hidden:
            lines.append("\t\tisHidden")
        if meta.get("dateTable", {}).get("column") == c["name"]:
            lines.append("\t\tisKey")
        if c["dataType"] == "date":
            lines.append("\t\tformatString: d mmm yyyy")
        if c["dataType"] == "integer":
            lines.append("\t\tformatString: 0")
        lines += [f"\t\tlineageTag: {guid(f'column/{name}/{c["name"]}')}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c['name']}"]
        if c["name"] in sort:
            lines.append(f"\t\tsortByColumn: {quoted(sort[c['name']])}")
        out.append(described(means(f"column:{meta['id']}:{c['name']}"), "\t") + "\n".join(lines) + "\n")
    out.append(
        f"\tpartition {quoted(name)} = m\n\t\tmode: import\n\t\tsource =\n"
        f'\t\t\t\tlet\n\t\t\t\t    Source = Parquet.Document(Web.Contents(DataFolder, [RelativePath = "{slug(name)}.parquet"]))\n\t\t\t\tin\n\t\t\t\t    Source\n'
    )
    return "\n".join(out)


def write_model(r: Report, folder: Path) -> None:
    d = folder / "definition"
    (d / "tables").mkdir(parents=True)
    names = {t["id"]: t["name"] for t in r.tables()}
    (d / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1604\n")
    (d / "model.tmdl").write_text(
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\tsourceQueryCulture: en-US\n\n"
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n" + "".join(f"ref table {quoted(n)}\n" for n in names.values())
    )
    (d / "expressions.tmdl").write_text(
        "/// Where the Parquet files are. For a private copy, point this at your own folder.\n"
        f'expression DataFolder = "{DATA}" meta [IsParameterQuery = true, IsParameterQueryRequired = true, Type = "Text"]\n\tlineageTag: {guid("expression/DataFolder")}\n'
    )
    (d / "relationships.tmdl").write_text(
        "\n".join(
            f"relationship {guid('relationship/' + x['id'])}\n\tfromColumn: {quoted(names[x['fromTableId']])}.{quoted(x['fromColumn'])}\n\ttoColumn: {quoted(names[x['toTableId']])}.{quoted(x['toColumn'])}\n"
            for x in r.relationships()
        )
    )
    for t in r.tables():
        (d / "tables" / f"{t['name']}.tmdl").write_text(table_tmdl(r, t))
    write_json(folder / "definition.pbism", {"$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    platform(folder, "SemanticModel")


# ---------------------------------------------------------------- the report, in PBIR


def write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n")


def platform(folder: Path, kind: str) -> None:
    write_json(
        folder / ".platform",
        {
            "$schema": SCHEMA + "gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": kind, "displayName": NAME, "description": "Every person in a monthly headcount, with a reason for every change."},
            "config": {"version": "2.0", "logicalId": guid("platform/" + kind)},
        },
    )


def lit(value) -> dict:
    if isinstance(value, bool):
        text = str(value).lower()
    elif isinstance(value, int | float):
        text = f"{value}D"
    else:
        text = "'" + value.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": text}}}


def color(value: str) -> dict:
    return {"solid": {"color": lit(value)}}


def props(selector: dict | None = None, **properties) -> dict:
    out = {"properties": {k: v if isinstance(v, dict | list) else lit(v) for k, v in properties.items()}}
    return out | ({"selector": selector} if selector else {})


class Pages:
    def __init__(self, r: Report):
        self.names = {t["id"]: t["name"] for t in r.tables()}
        self.measures = {m["id"]: (self.names[m["tableId"]], m["name"]) for m in r.measures}
        self.types = {(t["id"], c["name"]): c["dataType"] for t in r.tables() for c in t["columns"]}
        self.pages = shared_pages(r)
        self.said = {k: (self.names[m["tableId"]], m["name"]) for k, m in (readings(r) | headings(r)).items()}
        self.titles = {k: (self.names[m["tableId"]], m["name"]) for k, m in titles(r).items()}

    def field(self, f: dict) -> tuple[dict, str]:
        if f["kind"] == "aggregate":
            here = {"Column": {"Expression": {"SourceRef": {"Entity": self.names[f["tableId"]]}}, "Property": f["column"]}}
            return {"Aggregation": {"Expression": here, "Function": 1}}, f"Average({self.names[f['tableId']]}.{f['column']})"
        entity, name = self.measures[f["measureId"]] if f["kind"] == "measure" else (self.names[f["tableId"]], f["column"])
        kind = "Measure" if f["kind"] == "measure" else "Column"
        return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}, f"{entity}.{name}"

    def role(self, fields: list[dict]) -> dict:
        shown = []
        for i, f in enumerate(fields):
            field, ref = self.field(f)
            shown.append({"field": field, "queryRef": ref, "nativeQueryRef": ref.split(".", 1)[1]} | ({"active": True} if i == 0 and f["kind"] == "column" else {}))
        return {"projections": shown}

    def filter(self, card: dict) -> dict:
        table, column = card["field"]["tableId"], card["field"]["column"]
        entity, rule = self.names[table], card["filter"]
        here = {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": column}}

        def literal(v) -> dict:
            if self.types[table, column] == "integer":
                return {"Literal": {"Value": f"{v}L"}}
            return lit(v)["expr"]

        if rule["kind"] == "basic":
            kind, where = "Categorical", {"In": {"Expressions": [here], "Values": [[literal(v)] for v in rule["values"]]}}
        elif self.types[table, column] != "date":
            kind, where = "Advanced", {"Comparison": {"ComparisonKind": 2, "Left": here, "Right": literal(rule["min"])}}
        else:
            low = {"Comparison": {"ComparisonKind": 2, "Left": here, "Right": {"Literal": {"Value": f"datetime'{rule['min']}T00:00:00'"}}}}
            kind, where = "Advanced", low
        return {
            "name": short(f"filter/{card['id']}"),
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
            "type": kind,
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}], "Where": [{"Condition": where}]},
            "howCreated": "User",
            "isHiddenInViewMode": True,
            "isLockedInViewMode": True,
        }

    def chart(self, v: dict) -> dict:
        """One visual of the NusaBI report as the closest visual that Power BI has."""
        f, o, kind = v["fields"], v["options"], v["type"]
        plain = {"showAxisTitle": lit(False), "labelColor": color("#4A4A4A")}
        axes = {"categoryAxis": [props(**plain)], "valueAxis": [props(**plain, gridlineColor=color("#E3E3E3"))]}
        labels = {"labels": [props(show=bool(o.get("dataLabels")))]}
        if kind == "text" and v["id"] not in self.said:
            runs = [("heading", "18pt", "bold"), ("body", "11pt", "normal")]
            paragraphs = [
                {"textRuns": [{"value": o["text"][k], "textStyle": {"fontSize": size, "fontWeight": weight, "color": INK}}]} for k, size, weight in runs if o["text"].get(k)
            ]
            return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]}}
        if kind in ("card", "kpi"):
            objects = {
                "value": [props({"id": "default"}, fontSize=26, fontColor=color(INK), horizontalAlignment="left")],
                "label": [props({"id": "default"}, show=False)],
                "outline": [props({"id": "default"}, show=False)],
            }
            return {"visualType": "cardVisual", "query": {"queryState": {"Data": self.role(f["values"])}}, "objects": objects}
        if kind in ("reading", "text"):
            entity, name = self.said[v["id"]]
            shown = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}, "queryRef": f"{entity}.{name}", "nativeQueryRef": name}
            objects = {
                "value": [
                    props(
                        {"id": "default"},
                        fontSize=18 if o.get("text", {}).get("heading") else 13 if kind == "reading" else 11,
                        bold=bool(o.get("text", {}).get("heading")),
                        fontColor=color(INK),
                        horizontalAlignment="left",
                        textWrap=True,
                    )
                ],
                "label": [props({"id": "default"}, show=False)],
                "outline": [props({"id": "default"}, show=False)],
            }
            return {"visualType": "cardVisual", "query": {"queryState": {"Data": {"projections": [shown]}}}, "objects": objects}
        if kind == "slicer":
            objects = {"data": [props(mode="Dropdown")], "selection": [props(singleSelect=bool(o.get("singleSelect")))], "header": [props(show=False)]}
            if v.get("selection"):
                entity, column = self.names[f["field"][0]["tableId"]], f["field"][0]["column"]
                here = {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": column}}
                chosen = {"In": {"Expressions": [here], "Values": [[lit(x)["expr"]] for x in v["selection"]["values"]]}}
                objects["general"] = [
                    {"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}], "Where": [{"Condition": chosen}]}}}}
                ]
            return {"visualType": "slicer", "query": {"queryState": {"Values": self.role(f["field"])}}, "objects": objects}
        if kind == "table":
            query = {"queryState": {"Values": self.role(f["columns"] + f.get("values", []))}}
            if o.get("sort") == "valueDesc":
                query["sortDefinition"] = {"sort": [{"field": self.field(f["values"][0])[0], "direction": "Descending"}], "isDefaultSort": False}
            return {
                "visualType": "tableEx",
                "query": query,
                "objects": {"total": [props(totals=bool(o.get("totals")))], "values": [props(wordWrap=True)]},
            }
        if kind == "flow":
            field, _ = self.field(f["values"][0])
            query = {
                "queryState": {"Values": self.role(f["start"] + f["end"] + f["values"])},
                "sortDefinition": {"sort": [{"field": field, "direction": "Descending"}], "isDefaultSort": False},
            }
            return {"visualType": "tableEx", "query": query, "objects": {"total": [props(totals=False)], "values": [props(wordWrap=True)]}}
        if kind in ("heatmap", "board"):
            field, ref = self.field(f["values"][0])
            ends = {
                "min": {"color": {"Literal": {"Value": "'#F7F3FA'"}}},
                "max": {"color": {"Literal": {"Value": f"'{PALETTE[0]}'"}}},
                "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}},
            }
            fill = {"solid": {"color": {"expr": {"FillRule": {"Input": field, "FillRule": {"linearGradient2": ends}}}}}}
            shade = props({"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref}, backColor=fill)
            state = {"Rows": self.role(f["rows"]), "Columns": self.role(f["columns"]), "Values": self.role(f["values"])}
            return {
                "visualType": "pivotTable",
                "query": {"queryState": state},
                "objects": {"values": [shade], "subTotals": [props(rowSubtotals=False, columnSubtotals=False)]},
            }
        as_bars = {"walk": ("barChart", "axis"), "pyramid": ("clusteredBarChart", "axis")}
        stacked = o.get("stacking") == "stacked"
        if kind == "pyramid":
            f = f | {"values": f["values"] + f["y"]}
        name, category = as_bars.get(kind) or (
            {"bar": "barChart" if stacked else "clusteredBarChart", "column": "columnChart" if stacked else "clusteredColumnChart", "line": "lineChart"}[kind],
            "axis",
        )
        state = {"Y": self.role(f["values"])}
        if f.get(category):
            state = {"Category": self.role(f[category])} | state
        if f.get("legend"):
            state["Series"] = self.role(f["legend"])
        by_value = o.get("sort", "").startswith("value")
        field, _ = self.field(f["values"][0] if by_value or not f.get(category) else f[category][0])
        query = {"queryState": state, "sortDefinition": {"sort": [{"field": field, "direction": "Descending" if by_value else "Ascending"}], "isDefaultSort": False}}
        objects = axes | labels | {"legend": [props(show=bool(f.get("legend")) or len(f["values"]) > 1, position="Top")]}
        if f.get("legend"):  # a status keeps its colour on every page
            legend_field, _ = self.field(f["legend"][0])
            objects["dataPoint"] = [
                props({"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": legend_field, "Right": lit(k)["expr"]}}}]}, fill=color(paint(n)))
                for k, n in STATES.get(f["legend"][0]["column"], {}).items()
            ]
        elif len(f["values"]) > 1:
            objects["dataPoint"] = [props({"metadata": self.field(x)[1]}, fill=color(paint(n))) for x, n in zip(f["values"], o.get("slots") or range(8), strict=False)]
        else:
            objects["dataPoint"] = [props(fill=color(paint((o.get("slots") or [0])[0])))]
        return {"visualType": name, "query": query, "objects": objects}

    def visual(self, page: str, v: dict, order: int) -> dict:
        box, o = v["layout"], v["options"]
        body = self.chart(v)
        container = {"background": [props(show=False)], "border": [props(show=False)]}
        if v["type"] != "text":
            title, shown = without_numbers(v.get("title", "")), lit(v.get("title", ""))
            if v["id"] in self.titles:
                entity, name = self.titles[v["id"]]
                shown = {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}}
            container["title"] = [props(show=True, text=shown, fontSize=12, fontColor=color(INK), bold=True)]
            if o.get("subtitle"):
                container["subTitle"] = [props(show=True, text=o["subtitle"], fontSize=10, fontColor=color(GREY))]
            container["general"] = [props(altText=". ".join(x for x in (title or v["id"], o.get("subtitle", "")) if x))]
        out = {
            "$schema": SCHEMA + "item/report/definition/visualContainer/2.5.0/schema.json",
            "name": short(f"{page}/{v['id']}"),
            "position": {
                "x": box["x"] * 59 + 12,
                "y": box["y"] * 34 + 8,
                "z": order * 1000,
                "width": box["w"] * 59 - 12,
                "height": box["h"] * 34 - 12,
                "tabOrder": order * 1000,
            },
            "visual": body | {"visualContainerObjects": container, "drillFilterOtherVisuals": True},
        }
        cards = list(v.get("filters") or [])
        if v["type"] == "walk":  # the two million people at the start would hide the changes
            changes = ["Joined", "Left", "Moved", "Not explained", "Small numbers"]
            cards.append({"id": f"{v['id']}_changes", "field": {"tableId": "reasons", "column": "Kind"}, "filter": {"kind": "basic", "values": changes}})
        if cards:
            out["filterConfig"] = {"filters": [self.filter(c) for c in cards]}
        return out


def write_report(r: Report, folder: Path) -> None:
    d, book = folder / "definition", Pages(r)
    at = {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"}
    write_json(
        folder / "definition.pbir",
        {
            "$schema": SCHEMA + "item/report/definitionProperties/1.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../Everyone Accounted For.SemanticModel"}},
        },
    )
    platform(folder, "Report")
    write_json(d / "version.json", {"$schema": SCHEMA + "item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write_json(
        d / "report.json",
        {
            "$schema": SCHEMA + "item/report/definition/report/3.0.0/schema.json",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": at, "type": "SharedResources"},
                "customTheme": {"name": "badge.json", "reportVersionAtImport": at, "type": "RegisteredResources"},
            },
            "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "badge.json", "path": "badge.json", "type": "CustomTheme"}]}],
            "settings": {
                "useStylableVisualContainerHeader": True,
                "exportDataMode": "AllowSummarized",
                "defaultDrillFilterOtherVisuals": True,
                "defaultFilterActionIsDataFilter": True,  # a click filters the other charts, as in NusaBI
                "useEnhancedTooltips": True,
            },
        },
    )
    ink = {"fontFace": "Segoe UI", "color": INK}
    write_json(
        folder / "StaticResources" / "RegisteredResources" / "badge.json",
        {
            "name": "Badge",
            "dataColors": PALETTE,
            "background": "#FFFFFF",
            "foreground": INK,
            "tableAccent": PALETTE[0],
            "good": PALETTE[0],
            "neutral": GREY,
            "bad": PALETTE[3],
            "textClasses": {
                "title": ink | {"fontSize": 12},
                "label": ink | {"fontSize": 10},
                "callout": ink | {"fontFace": "Segoe UI Semibold", "fontSize": 26},
            },
        },
    )
    order = [short(p["id"]) for p in book.pages]
    write_json(
        d / "pages" / "pages.json",
        {"$schema": SCHEMA + "item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": order, "activePageName": order[0]},
    )
    for p in book.pages:
        here = d / "pages" / short(p["id"])
        there = {v["id"] for v in p["visuals"]}
        pair = lambda source, target, what: {"source": short(f"{p['id']}/{source}"), "target": short(f"{p['id']}/{target}"), "type": what}  # noqa: B023, E731
        clicked = [v["id"] for v in p["visuals"] if v["type"] not in ("text", "reading", "card", "kpi", "slicer")]
        special = [pair(other, v["id"], "NoFilter") for v in p["visuals"] for other in v["options"].get("ignores", []) if other in there]
        special += [
            pair(other, v["id"], "HighlightFilter")
            for v in p["visuals"]
            if v["options"].get("follow") == "mark"
            for other in clicked
            if other != v["id"] and other not in v["options"].get("ignores", [])
        ]
        height = max(v["layout"]["y"] + v["layout"]["h"] for v in p["visuals"]) * 34 + 16
        write_json(
            here / "page.json",
            {
                "$schema": SCHEMA + "item/report/definition/page/2.0.0/schema.json",
                "name": short(p["id"]),
                "displayName": p["name"],
                "displayOption": "FitToWidth",
                "height": height,
                "width": 1440,
            }
            | ({"visualInteractions": special} if special else {}),
        )
        for i, v in enumerate(p["visuals"]):
            write_json(here / "visuals" / short(f"{p['id']}/{v['id']}") / "visual.json", book.visual(p["id"], v, i))


def write(r: Report) -> None:
    for name in ("Everyone Accounted For.SemanticModel", "Everyone Accounted For.Report"):
        shutil.rmtree(HERE / name, ignore_errors=True)
    write_model(r, HERE / "Everyone Accounted For.SemanticModel")
    write_report(r, HERE / "Everyone Accounted For.Report")
    write_json(
        HERE / "Everyone Accounted For.pbip",
        {
            "$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "Everyone Accounted For.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )


def publish_tables(r: Report) -> None:
    out = SITE / "bi"
    out.mkdir(parents=True, exist_ok=True)
    for id_, frame in r.frames.items():
        pq.write_table(arrow(frame), out / f"{slug(r.names[id_])}.parquet", compression="snappy")


def main() -> None:
    report = Report()
    write(report)
    publish_tables(report)


if __name__ == "__main__":
    main()
