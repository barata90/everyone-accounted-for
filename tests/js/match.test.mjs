// The search in a job ad: every skill can be found by the words that ads use, and a line without a proof is not hidden.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import { lines, match } from '../../site/src/lib/match.js';

const { skills, example } = JSON.parse(fs.readFileSync(new URL('../../site/public/data/skills.json', import.meta.url), 'utf8'));
const names = (text) => match(`Title\n${text}`, skills).found.flatMap((f) => f.skills.map((i) => skills[i].name));

for (const [text, name] of [
  ['Act as the main point of contact for complex queries', 'First contact for difficult questions'], ['Perform UAT for new or changed reports', 'Writes test cases and tests with users'], ['Support data privacy guidelines', 'Protects personal data'],
  ['Hands-on knowledge of Power Automate', 'Power Platform'], ['Intermediate Power BI skills', 'Power BI'], ['Workday core reporting', 'Workday reports'], ['Experience with labour relations', 'Employee and labour relations'], ['Bachelor in any field', 'Degree'],
  ['Minimum 5 years of experience in reporting', 'Five years or more with data and reports'], ['Oversee the case queue', 'Runs a shared queue and keeps the dates'], ['Cultural awareness in a global company', 'Works across countries and cultures'], ['Agile ways of working', 'Plans projects and works in short rounds'], ['Power BI', 'Power BI'], ['Customer focus', 'Thinks from the side of the customer'], ['Data management', 'Keeps data correct and follows the rules'],
]) test(`"${text}" leads to: ${name}`, () => assert.ok(names(text).includes(name), names(text).join(', ')));

test('the example finds a proof for every line except the forklift', () => {
  const r = match(example, skills);
  assert.deepEqual(r.open, ['Experience with a forklift is an advantage']);
  assert.equal(r.found.length, 11);
});
test('the name of a system comes first', () => assert.equal(names('Workday core reporting and analytics')[0], 'Workday reports'));
test('a word inside another word does not count', () => {
  assert.ok(!names('Service delivery excellence').includes('Excel and Office 365'));
  assert.ok(!names('Follow the privacy guidelines').includes('Guides colleagues and gives feedback'));
});
test('a line without any known word stays visible', () => assert.deepEqual(match('Our shop\nWe sell ice cream at the beach', skills), { found: [], open: ['We sell ice cream at the beach'] }));
test('long paragraphs are cut into sentences', () => assert.equal(lines('You check the data every month. You talk to leaders about it.').length, 2));
test('every skill has a proof, something to try and at least one link', () => skills.forEach((s) => assert.ok(s.proof.length > 40 && s.try.length > 15 && s.links.length, s.name)));
