// Compare two employee lists with Power Query, in Excel or in Power BI.
// Excel: Data, Get Data, From Other Sources, Blank Query, Advanced Editor, and paste this text.
// It needs two tables in the workbook, LastMonth and ThisMonth, with the columns Employee number and Unit.
let
    Clean = (name as text) as table =>
        let
            Source = Excel.CurrentWorkbook(){[Name = name]}[Content],
            Kept = Table.SelectColumns(Source, {"Employee number", "Unit"}),
            Typed = Table.TransformColumns(Kept, {{"Employee number", each Text.Trim(Text.From(_)), type text}, {"Unit", each Text.Trim(Text.From(_)), type text}}),
            Filled = Table.SelectRows(Typed, each [Employee number] <> null and [Employee number] <> "")
        in
            Filled,

    // one line for each person, and how often the person is in the list
    Once = (list as table, unit as text, times as text) as table =>
        Table.Group(list, {"Employee number"}, {{unit, each List.First([Unit]), type text}, {times, each Table.RowCount(_), Int64.Type}}),

    Before = Once(Clean("LastMonth"), "Unit before", "Times before"),
    After = Once(Clean("ThisMonth"), "Unit now", "Times now"),
    Joined = Table.NestedJoin(Before, {"Employee number"}, After, {"Employee number"}, "Now", JoinKind.FullOuter),
    Expanded = Table.ExpandTableColumn(Joined, "Now", {"Employee number", "Unit now", "Times now"}, {"Number now", "Unit now", "Times now"}),
    Numbered = Table.AddColumn(Expanded, "Person", each if [Employee number] = null then [Number now] else [Employee number], type text),
    Explained = Table.AddColumn(Numbered, "What happened", each
        if [Times now] = null then "No longer in the list"
        else if [Times before] = null then "New in the list"
        else if [Times now] > 1 then "Twice in this month's list"
        else if [Unit before] <> [Unit now] then "Moved to another unit"
        else "Stayed", type text),
    Different = Table.SelectRows(Explained, each [What happened] <> "Stayed"),
    Ordered = Table.SelectColumns(Different, {"Person", "Unit before", "Unit now", "What happened"}),
    Sorted = Table.Sort(Ordered, {{"What happened", Order.Ascending}, {"Person", Order.Ascending}})
in
    Sorted
