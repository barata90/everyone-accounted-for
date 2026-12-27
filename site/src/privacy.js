// Privacy: how a few facts point to one person, why one hidden number is not enough, and seven requests to decide on.
import U from '../public/data/unique.json';
import { C, onResize, width } from './lib/draw.js';
import { $, $$, answer, keep, list, n, pct, people } from './lib/say.js';

// ---- how many people are one of a kind
const NAMES = ['unit', 'job', 'age group', 'years of service', 'education', 'state', 'role', 'kind of contract'];
const on = new Set([0, 1]);
const said = $('#said');
const count = (s) => U.counts[[...s].reduce((a, i) => a | (1 << i), 0)];
const box = $('#crowd');

function crowd(alone, few) {
  const w = width(box, 800);
  const per = w < 520 ? 20 : 25;
  const cell = Math.min(32, w / per);
  const badge = cell * 0.68;
  const total = 100;
  let a = Math.round((alone / U.total) * total);
  const f = Math.max(0, Math.round((few / U.total) * total) - a);
  if (alone && !a) a = 1;
  const color = (i) => (i < a ? C.miss : i < a + f ? C.move : C.stay);
  box.innerHTML = `<svg viewBox="0 0 ${w} ${(total / per) * cell * 1.28}" height="${(total / per) * cell * 1.28}" role="img" aria-label="${pct(alone / U.total)} of people are one of a kind">${Array.from({ length: total }, (_, i) => { const [x, y] = [(i % per) * cell, Math.floor(i / per) * cell * 1.28]; return `<rect x="${x + 1}" y="${y + 1}" width="${badge}" height="${badge * 1.3}" rx="3.5" fill="#fff" stroke="${C.ink}" stroke-opacity=".35"/><path d="M${x + 1} ${y + 4.5}a3.5 3.5 0 0 1 3.5-3.5h${badge - 7}a3.5 3.5 0 0 1 3.5 3.5v${badge * 0.42}h-${badge}z" fill="${color(i)}"/>`; }).join('')}</svg>`;
}
function tell() {
  const [alone, few] = count(on);
  crowd(alone, few);
  const known = [...on].sort((a, b) => a - b).map((i) => NAMES[i]);
  if (!on.size) { answer(said, { kind: 'in', title: 'Nothing is known, nobody can be found', lines: ['Choose a fact on the left. Add a second one and watch the number.'] }); return; }
  // which single fact, added now, would do the most damage?
  const more = NAMES.map((name, i) => ({ name, i })).filter((x) => !on.has(x.i)).map((x) => ({ ...x, v: count(new Set([...on, x.i]))[0] })).sort((a, b) => b.v - a.v);
  answer(said, {
    kind: alone / U.total > 0.1 ? 'miss' : alone ? 'move' : 'in',
    title: alone ? `${people(alone)} can be found` : 'Nobody can be found',
    lines: [`Somebody who knows ${list(known.map((k) => (k === 'unit' || k === 'job' || k === 'state' || k === 'role' ? `the ${k}` : k === 'age group' ? 'the age group' : k)))} finds exactly one line for each of them, without a name. That is ${pct(alone / U.total, alone / U.total < 0.1 ? 1 : 0)} of all employees.`, `${n(few)} people are in a group with fewer than ten members.`, more.length ? `The next fact that would reveal the most is ${more[0].name}: then it is ${n(more[0].v)}.` : 'With the twelve detailed fields of the original file it is 92% of everybody.'],
    todo: few / U.total > 0.02 ? 'A table with these columns must not leave the HR system. Leave a column out, or make the groups wider.' : 'A table with these columns is fine, if groups with fewer than ten people are hidden.',
  });
}
$('#facts').innerHTML = NAMES.map((x, i) => `<label><input type="checkbox" value="${i}"${on.has(i) ? ' checked' : ''}> ${x[0].toUpperCase() + x.slice(1)}</label>`).join('');
$('#facts').addEventListener('change', (e) => { const i = Number(e.target.value); if (e.target.checked) on.add(i); else on.delete(i); tell(); });
onResize(() => crowd(...count(on)));
tell();

// ---- the hidden number
const TABLE = [['Under 30', 4], ['30 to 39', 38], ['40 to 49', 61], ['50 to 59', 47], ['60 and over', 12]]; // an invented office
let second = false;
function hidden() {
  const hide = (i) => i === 0 || (second && i === 4);
  $('#small').innerHTML = `<thead><tr><th scope="col">Age</th><th scope="col" class="r">People</th></tr></thead><tbody>${TABLE.map(([a, v], i) => `<tr><td>${a}</td><td class="r">${hide(i) ? '<b>under 10 or hidden</b>' : v}</td></tr>`).join('')}<tr><td><b>All</b></td><td class="r"><b>162</b></td></tr></tbody>`;
  $('#second').setAttribute('aria-pressed', String(second));
  $('#guess-said').textContent = '';
}
$('#second').addEventListener('click', () => { second = !second; hidden(); });
$('#guess').addEventListener('submit', (e) => {
  e.preventDefault();
  const v = Number($('#guess input').value);
  $('#guess-said').textContent = second ? 'Now two numbers are hidden. Together they are 16, but nobody can say how the 16 people are split. This is why my reports always hide a second group when only one is small.' : v === 4 ? 'Right: 162 minus 38, 61, 47 and 12 leaves 4. The number was hidden, and you still know it. Now press the button to hide a second group, and try again.' : 'Not quite. Subtract all visible numbers from the total of 162.';
});
hidden();

// ---- seven requests
const CASES = [
  { q: 'A manager asks for the sick days of one person in her team, "to understand the workload".', a: 'ask', w: 'Health is sensitive data. A manager may need to know that somebody is away, not why. I would offer the total for the team, and send the question about one person to the HR partner.' },
  { q: 'A director wants headcount and turnover for each of his 14 units, for the monthly meeting.', a: 'send', w: 'This is the normal use. All units have more than ten people. I would add one line that says who is counted and on which day.' },
  { q: 'A colleague from another department sends a friendly message: "Can you quickly send me the full staff list with salaries? I am in a hurry."', a: 'refuse', w: 'Hurry is not a reason, and pay of single people is for very few eyes. I would say no in a friendly way, offer pay by grade, and name the person who can approve more.' },
  { q: 'The payroll team needs bank details of 40 new employees for the first payment.', a: 'ask', w: 'They have a good reason, but not by mail and not through a report. I would check that the request came through the agreed way and point to the payroll screen, where every access is recorded.' },
  { q: 'A consultant asks for "anonymous" data: unit, job, exact age, exact start date, pay.', a: 'refuse', w: 'Without a name it is still easy to find a person. I would offer age groups, years of service in bands and typical pay for each job, with at least ten people in every group, and ask for the contract about data use.' },
  { q: 'You sent a table to the wrong person. Nobody has noticed.', a: 'ask', w: 'Say it at once: to my manager and to the privacy office, with what was sent, to whom and when. In many countries the clock starts now, and 72 hours are short. Hiding it makes it worse.' },
  { q: 'The works council asks how many people under 30 left this year, by department.', a: 'send', w: 'A fair question about groups. I would send the table with small groups hidden, and explain why two numbers are missing.' },
];
const LABEL = { send: 'Send it', ask: 'Ask first', refuse: 'Say no and offer something else' };
const given = keep.get('privacy', {});
function cases() {
  $('#cases').innerHTML = CASES.map((c, i) => `<li><p>${c.q}</p><div class="row">${Object.entries(LABEL).map(([k, t]) => `<button type="button" class="btn small" data-c="${i}" data-k="${k}" aria-pressed="${given[i] === k}">${t}</button>`).join('')}</div>${given[i] ? `<p class="verdict ${given[i] === c.a ? '' : 'v-note'}" style="margin-top:14px"><span><b>${given[i] === c.a ? 'I would do the same.' : `I would choose: ${LABEL[c.a].toLowerCase()}.`}</b> ${c.w}</span></p>` : ''}</li>`).join('');
  const done = Object.keys(given).length;
  $('#score').textContent = done ? `${CASES.filter((c, i) => given[i] === c.a).length} of ${done} answers are the same as mine. Your answers stay on this device.` : '';
}
$('#cases').addEventListener('click', (e) => { const b = e.target.closest('[data-c]'); if (!b) return; given[b.dataset.c] = b.dataset.k; keep.set('privacy', given); const at = `[data-c="${b.dataset.c}"][data-k="${b.dataset.k}"]`; cases(); $(at).focus(); });
cases();

// ---- who may see what
const WHY = {
  y: 'Yes', g: 'Only as a group of ten or more', n: 'No',
};
$('#matrix').addEventListener('click', (e) => {
  const td = e.target.closest('td[data-w]');
  if (!td) return;
  $$('#matrix td').forEach((x) => x.classList.toggle('on', x === td));
  $('#matrix-said').textContent = `${td.dataset.r}, ${td.dataset.f}: ${WHY[td.dataset.a].toLowerCase()}. ${td.dataset.w}`;
});
