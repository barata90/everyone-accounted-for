// The rule that hides small groups, and the text of a report.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { bundle } from './bundle.mjs';

const { protect, grid, sql, definition, recipe, tidy, fresh, FIELDS, MEASURES } = await bundle('model.js');
const cells = (o) => new Map(Object.entries(o).map(([k, n]) => [k, { n, v: n }]));

test('a group of nine is hidden, and the next smallest with it', () => {
  const c = cells({ 'a|': 9, 'b|': 40, 'c|': 300 });
  protect(c, { rows: ['a', 'b', 'c'], cols: [''] });
  assert.deepEqual([...c.values()].map((x) => Boolean(x.hidden)), [true, true, false]);
});
test('a group of ten is shown', () => { const c = cells({ 'a|': 10, 'b|': 40 }); assert.equal(protect(c, { rows: ['a', 'b'], cols: [''] }), 0); });
test('two hidden groups need no third', () => { const c = cells({ 'a|': 3, 'b|': 4, 'c|': 300 }); protect(c, { rows: ['a', 'b', 'c'], cols: [''] }); assert.equal([...c.values()].filter((x) => x.hidden).length, 2); });
test('in a table no row and no column has exactly one hidden cell', () => {
  const c = cells({ 'a|x': 5, 'a|y': 50, 'a|z': 60, 'b|x': 70, 'b|y': 20, 'b|z': 90, 'c|x': 30, 'c|y': 35, 'c|z': 100 });
  protect(c, { rows: ['a', 'b', 'c'], cols: ['x', 'y', 'z'] });
  for (const line of [['a|x', 'a|y', 'a|z'], ['b|x', 'b|y', 'b|z'], ['c|x', 'c|y', 'c|z'], ['a|x', 'b|x', 'c|x'], ['a|y', 'b|y', 'c|y'], ['a|z', 'b|z', 'c|z']]) assert.notEqual(line.filter((k) => c.get(k).hidden).length, 1, line.join());
});
test('a share with a small part is hidden too', () => { const c = new Map([['a|', { n: 400, part: 3, v: 0.0075 }], ['b|', { n: 500, part: 90, v: 0.18 }], ['c|', { n: 600, part: 80, v: 0.13 }]]); protect(c, { rows: ['a', 'b', 'c'], cols: [''] }); assert.equal(c.get('a|').hidden, true); });
test('bands keep their order, names are sorted by size', () => {
  const g = grid({ ...fresh(), rows: 'age' }, [{ a: '30-34', ga: 0, gb: 0, v: 50, n: 50 }, { a: 'Under 20', ga: 0, gb: 0, v: 20, n: 20 }, { a: null, ga: 1, gb: 0, v: 70, n: 70 }]);
  assert.deepEqual(g.rows, ['Under 20', '30-34']);
  assert.equal(g.all.v, 70);
});
test('every field and measure gives a query, a definition and a recipe', () => {
  for (const measure of Object.keys(MEASURES)) for (const rows of Object.keys(FIELDS)) {
    const r = tidy({ ...fresh(), measure, rows, filters: [{ field: 'department', values: ['Navy'] }] });
    assert.match(sql(r), /grouping sets/);
    assert.match(definition(r), /Navy/);
    assert.ok(recipe(r).workday.length > 6);
  }
});
test('a month cannot be used for headcount', () => assert.equal(tidy({ ...fresh(), rows: 'month' }).rows, 'department'));
test('names with an apostrophe are safe in a query', () => assert.match(sql({ ...fresh(), filters: [{ field: 'job', values: ["O'x"] }] }), /'O''x'/));
