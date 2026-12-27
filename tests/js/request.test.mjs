// The form on the page and the flow must do the same. The expected results come from a run of the real flow file (pages/systems.py).
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import { due, follow, workingDays } from '../../site/src/lib/request.js';

const { cases, paths } = JSON.parse(fs.readFileSync(new URL('../../site/public/data/systems.json', import.meta.url), 'utf8'));
const today = '2026-11-24';

for (const c of cases) {
  test(`the form decides like the flow: ${c.name}`, () => {
    const knows = { owner: c.owner.Owner, deputy: c.owner.Deputy, away: c.owner.AwayUntil };
    const r = follow(c.facts, { today, knows, free: c.holidays, agrees: c.agrees });
    assert.deepEqual([r.status, r.due ?? null, r.owner ?? null], [c.status, c.due, c.to]);
  });
}

test('the date is never a weekend or a holiday', () => {
  assert.deepEqual(workingDays('2026-12-24', ['2026-12-25', '2027-01-01']).slice(0, 5), ['2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-04']);
  assert.equal(due('2027-03-01', '2026-12-24', ['2026-12-25', '2027-01-01']), '2027-01-04');
});

test('no number goes out without a yes', () => {
  for (const [key, p] of Object.entries(paths)) {
    const [decision, lead, deputy] = key.split('|');
    const yes = decision !== 'Hold' && (lead === 'Approve' || (lead === 'silent' && deputy === 'Approve'));
    assert.equal(p.sent, yes, key);
  }
});
