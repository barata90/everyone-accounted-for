// The Office Script runs against an invented workbook, and Microsoft's parser reads the Power Query text.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { test } from 'node:test';

const source = stripTypeScriptTypes(fs.readFileSync(new URL('../../excel/compare-lists.ts', import.meta.url), 'utf8'));
const main = new Function(`${source}; return main;`)();

class Sheet {
  constructor(values = []) { this.values = values; this.bold = null; }
  getUsedRange() { return { getValues: () => this.values }; }
  getRange() { return { clear: () => { this.values = []; } }; }
  getRangeByIndexes(r, c, rows, cols) {
    const sheet = this;
    return {
      setValues(v) { assert.equal(v.length, rows); v.forEach((x) => assert.equal(x.length, cols)); sheet.values = v; },
      getRow: (i) => ({ getFormat: () => ({ getFont: () => ({ setBold: () => { sheet.bold = i; } }) }) }),
      getFormat: () => ({ autofitColumns() {} }),
    };
  }
}
const book = (sheets) => ({ sheets, getWorksheet: (n) => sheets[n], addWorksheet: (n) => (sheets[n] = new Sheet()) });
const list = (...rows) => new Sheet([['Last month', ''], ['Employee number', 'Unit'], ...rows]);

test('every kind of difference is found and counted', () => {
  const b = book({ 'Last month': list(['E1', 'Finance'], ['E2', 'Legal'], ['E3', 'Legal'], ['', '']), 'This month': list(['E1', 'Finance'], ['E2 ', 'Finance'], ['E4', 'Legal'], ['E4', 'Legal']) });
  assert.deepEqual(main(b), { stayed: 1, moved: 1, gone: 1, fresh: 1, twice: 1 });
  assert.deepEqual(b.sheets.Differences.values.slice(1).map((r) => [r[0], r[3]]), [['E2', 'Moved to another unit'], ['E4', 'New in the list'], ['E4', "Twice in this month's list"], ['E3', 'No longer in the list']]);
  assert.equal(b.sheets.Differences.bold, 0);
});

test('equal lists give an empty table with headings', () => {
  const b = book({ 'Last month': list(['E1', 'Finance']), 'This month': list(['E1', 'Finance']) });
  assert.equal(main(b).stayed, 1);
  assert.equal(b.sheets.Differences.values.length, 1);
});

test('a second run replaces the first result', () => {
  const b = book({ 'Last month': list(['E1', 'Finance']), 'This month': list(['E2', 'Finance']) });
  main(b);
  const first = JSON.stringify(b.sheets.Differences.values);
  main(b);
  assert.equal(JSON.stringify(b.sheets.Differences.values), first);
});

test('a missing sheet or heading is named in the message', () => {
  assert.throws(() => main(book({ 'Last month': list() })), /The sheet "This month" is missing/);
  assert.throws(() => main(book({ 'Last month': new Sheet([['Name']]), 'This month': list() })), /needs a column with the heading Employee number/);
});
