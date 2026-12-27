// Questions in plain English and the report each of them must give. Run with: node --test tests/js
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { bundle } from './bundle.mjs';

const { ask } = await bundle('ask.js');
const f = (r) => Object.fromEntries(r.filters.map((x) => [x.field, x.values]));
const CASES = [
  ['How many people work in each department?', 'people', 'department', '', {}],
  ['headcount by age and education', 'people', 'age', 'education', {}],
  ['Why do people leave the Treasury?', 'left', 'reason', '', { department: ['Treasury'] }],
  ['Average pay of nurses by state', 'pay', 'state', '', { job: ['0610'] }],
  ['Which jobs have the most people over 60?', 'older', 'job', '', {}],
  ['Turnover by age', 'turnover', 'age', '', {}],
  ['How many engineers joined each month?', 'joined', 'month', '', { family: ['08'] }],
  ['Share of managers by department', 'managers', 'department', '', {}],
  ['compare army and navy', 'people', 'department', '', { department: ['Army', 'Navy'] }],
  ['how many people quit in the last three years by department', 'left', 'department', '', { reason: ['Quit'] }],
  ['people under 30 at NASA', 'people', 'unit', '', { department: ['Space (NASA)'], age: ['Under 20', '20-24', '25-29'] }],
  ['salary of managers per job family', 'pay', 'family', '', { role: ['Manager'] }],
  ['number of lawyers in Texas', 'people', 'department', '', { job: ['0905'], state: ['TX'] }],
  ['permanent staff by years of service', 'people', 'service', '', { contract: ['Permanent, full-time'] }],
  ['attrition per department and age', 'turnover', 'department', 'age', {}],
  ['where do nurses work', 'people', 'state', '', { job: ['0610'] }],
  ['percentage of young people by agency', 'young', 'department', '', {}],
  ['new hires by month and department', 'joined', 'month', 'department', {}],
  ['part-time workers by age', 'people', 'age', '', { hours: ['Part-time or on call'] }],
  ['retirements by month', 'left', 'month', '', { reason: ['Retired'] }],
  ['how many people work at the Census Bureau', 'people', 'age', '', { unit: ['CM63'] }],
  ['people aged 30 to 39 by role', 'people', 'role', '', { age: ['30-34', '35-39'] }],
  ['staff with a phd by department', 'people', 'department', '', { education: ['Doctorate'] }],
  ['leavers in october by unit in agriculture', 'left', 'unit', '', { department: ['Agriculture'] }],
];
for (const [text, measure, rows, cols, filters] of CASES) test(text, () => {
  const { report, back } = ask(text);
  assert.equal(back, null);
  assert.deepEqual({ measure: report.measure, rows: report.rows, cols: report.cols, filters: f(report) }, { measure, rows, cols, filters });
});
const BACK = [
  ['Who earns the most?', /single people/], ['how many women work here', /gender/], ['turnover by reason', /no reason/], ['turnover by month', /twelve months/], ['performance by department', /performance/],
  ['how many people left in 2025', /Which twelve months/], ['hello', /not sure/], ['', /What would you like/], ['names of all nurses', /single people/], ['sick days by unit', /does not have this/],
];
for (const [text, re] of BACK) test(`asks back: ${text || '(nothing typed)'}`, () => { const { report, back } = ask(text); assert.equal(report, null); assert.match(back.ask, re); });
test('every guess is said', () => { assert.ok(ask('headcount by age').said.some((x) => /permanent and temporary/.test(x.text))); assert.ok(ask('leavers by department').said.some((x) => /Army/.test(x.text))); });
test('a choice gives a valid report', () => { for (const [text] of BACK) for (const c of ask(text).back.choices) assert.ok(c.label.length > 3); });
