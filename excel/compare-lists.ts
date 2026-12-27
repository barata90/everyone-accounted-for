/**
 * Compare two employee lists: an Office Script for Excel on the web, Windows and Mac.
 *
 * In Excel, open Automate, New Script, and paste this text. It reads the sheets "Last month" and "This month"
 * (employee number and unit in the first two columns, headings in row 5) and writes the sheet "Differences".
 * A flow can run it by itself as soon as both lists are in the folder: the last function returns the counts.
 */
function main(workbook: ExcelScript.Workbook): { stayed: number; moved: number; gone: number; fresh: number; twice: number } {
  const before = read(workbook, "Last month");
  const after = read(workbook, "This month");
  const seen = new Set<string>();
  const rows: string[][] = [];
  const count = { stayed: 0, moved: 0, gone: 0, fresh: 0, twice: 0 };

  for (const [id, unit] of after) {
    if (seen.has(id)) {
      count.twice++;
      rows.push([id, "", unit, "Twice in this month's list", "Count this person once"]);
      continue;
    }
    seen.add(id);
    const old = before.find((x) => x[0] === id);
    if (!old) {
      count.fresh++;
      rows.push([id, "", unit, "New in the list", "Is there a joining record?"]);
    } else if (old[1] !== unit) {
      count.moved++;
      rows.push([id, old[1], unit, "Moved to another unit", "Tell both units"]);
    } else {
      count.stayed++;
    }
  }
  for (const [id, unit] of before) {
    if (!seen.has(id)) {
      count.gone++;
      rows.push([id, unit, "", "No longer in the list", "Is there a leaving record?"]);
    }
  }

  let sheet = workbook.getWorksheet("Differences");
  if (sheet) {
    sheet.getRange().clear();
  } else {
    sheet = workbook.addWorksheet("Differences");
  }
  const table = [["Employee number", "Unit before", "Unit now", "What happened", "The question"], ...rows];
  const range = sheet.getRangeByIndexes(0, 0, table.length, 5);
  range.setValues(table);
  range.getRow(0).getFormat().getFont().setBold(true);
  range.getFormat().autofitColumns();
  return count;
}

/** Employee number and unit of every line below the headings. Empty lines are left out, and spaces around a value do not count. */
function read(workbook: ExcelScript.Workbook, name: string): [string, string][] {
  const sheet = workbook.getWorksheet(name);
  if (!sheet) {
    throw new Error(`The sheet "${name}" is missing.`);
  }
  const values = sheet.getUsedRange().getValues();
  const start = values.findIndex((r) => String(r[0]).trim().toLowerCase() === "employee number") + 1;
  if (start === 0) {
    throw new Error(`The sheet "${name}" needs a column with the heading Employee number.`);
  }
  return values
    .slice(start)
    .map((r): [string, string] => [String(r[0]).trim(), String(r[1]).trim()])
    .filter((r) => r[0] !== "");
}
