# The same dashboard as a Power BI project

Open `Everyone Accounted For.pbip` in Power BI Desktop. The data comes from the site, from the folder [`/bi`](../site/public/bi), so there is nothing to prepare. To use other files, change the parameter `DataFolder`.

`python -m powerbi.build` writes the project from the same tables, formulas and pages as [the NusaBI dashboard](../nusabi/report.py). The four new charts of NusaBI do not exist in Power BI. There, the headcount walk becomes a bar chart, the two groups by age become two bars for each age, the board of checks becomes a coloured matrix, and the moves become a table.

With every change, Microsoft's own library reads the model: `dotnet run --project tests/tmdl -- "powerbi/Everyone Accounted For.SemanticModel/definition"`. Not tested: publishing to a workspace.
