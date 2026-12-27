// The question desk: what to take first this morning, why, and what happened in the end.
import D from '../public/data/desk.json';
import { bars, C, onResize } from './lib/draw.js';
import { $, $$, answer, copy, esc, hours, n, one, pct, people } from './lib/say.js';

const said = $('#said');
const days = D.days.map((d) => d.day);
const long = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const s = { day: 0, list: 'top', pick: 0, open: false };
// what the columns of a case mean
const K = { id: 0, opened: 1, age: 2, state: 3, moves: 4, team: 5, category: 6, position: 7, record: 8, score: 9, late: 10, took: 11, nobody: 12 };
const avg = D.test.average;

const why = (c) => [
  `It has been open for ${hours(c[K.age])}${c[K.age] > 72 ? ', and the time runs out after about six days' : ''}.`,
  c[K.state] === 'Waiting for the requester' ? 'It waits for an answer from the person who asked.' : c[K.state] === 'Not started' ? 'Nobody has started to work on it.' : c[K.state] === 'Reopened' ? 'It was closed too early and came back.' : `It is ${c[K.state].toLowerCase()}.`,
  c[K.moves] ? `It was handed over ${c[K.moves] === 1 ? 'once' : `${c[K.moves]} times`}.` : 'It was never handed over.',
  `Cases of ${c[K.team] ?? 'no team'} in this state: ${pct(c[K.record])} were late in the end.`,
];
const next = (c) => {
  if (c[K.state] === 'Waiting for the requester') return 'Call the person instead of writing again. One short call often gives the missing fact.';
  if (c[K.nobody]) return 'Give it one owner now, by name, and tell the requester who it is.';
  if (c[K.moves] >= 2) return 'Do not hand it over again. Bring the last two teams together for ten minutes and decide who solves it.';
  if (c[K.state] === 'Not started') return 'Start with a first reply today: what we understood, what we need, and when we will be back.';
  if (c[K.age] > 72) return 'Ask the owner what blocks it, and remove that today.';
  return 'Keep the owner, and agree on a time for the next update.';
};
const reply = (c) => {
  const w = c[K.state] === 'Waiting for the requester';
  return `Hello,\n\nthank you for your question ${c[K.id]}. ${w ? 'I can finish it as soon as I know one more thing:\n[one clear question, with an example of the answer]\n\nIf writing is slow, call me. Two minutes are enough.' : `I have it now and I will stay with it until it is solved.\n\nWhat I understood: [your question in one sentence]\nWhat happens next: [the next step]\nWhen you hear from me: [day and time]\n\nIf I misunderstood something, please tell me now. That saves us both a second round.`}\n\nKind regards,`;
};

function rows() { return D.days[s.day][s.list]; }
function list() {
  const r = rows();
  $('#day-text').textContent = `${long.format(new Date(`${days[s.day]}T00:00:00Z`))}, nine in the morning. ${n(D.days[s.day].open)} cases are open and could still be solved in time.`;
  $('#list').innerHTML = `<thead><tr><th scope="col">Place</th><th scope="col">Case</th><th scope="col">Open for</th><th scope="col">State</th><th scope="col">Team</th>${s.open ? '<th scope="col">In the end</th>' : ''}</tr></thead><tbody>${r.map((c, i) => `<tr tabindex="0" data-i="${i}" aria-selected="${i === s.pick}"><td>${i + 1}</td><td data-h="Case">${c[K.id]}</td><td data-h="Open for">${hours(c[K.age])}</td><td data-h="State">${c[K.nobody] ? 'No owner' : esc(c[K.state])}</td><td data-h="Team">${esc(c[K.team] ?? 'None')}</td>${s.open ? `<td data-h="In the end"><span class="pill ${c[K.late] ? 'hold' : 'ok'}">${c[K.late] ? 'Late' : 'In time'}</span></td>` : ''}</tr>`).join('')}</tbody>`;
  const late = r.filter((c) => c[K.late]).length;
  $('#outcome').textContent = s.open ? `${late} of these ${r.length} cases were late in the end. In the whole queue it was ${pct(s.list === 'top' ? avg : D.test.young.average)}. The list pointed at the right ones.` : 'The list uses only what was known at nine in the morning.';
  $('#reveal').textContent = s.open ? 'Hide how it ended' : 'Show how it ended';
}
function tell() {
  const c = rows()[s.pick];
  if (!c) return;
  answer(said, { kind: s.list === 'top' ? 'miss' : 'move', title: `${c[K.id]}: ${s.list === 'top' ? `late in ${pct(c[K.score])} of such cases` : 'new, and likely to be late'}`, lines: ['Why it is on this list:', why(c), s.open ? `In the end it took ${hours(c[K.took])} and was ${c[K.late] ? 'late' : 'in time'}.` : ''], todo: next(c), how: 'Such cases: same age, same state, same number of hand-overs, same team, in the weeks before.' });
  $('#reply').textContent = reply(c);
}
const show = () => { list(); tell(); };
$('#list').addEventListener('click', (e) => { const r = e.target.closest('[data-i]'); if (r) { s.pick = Number(r.dataset.i); show(); } });
$('#list').addEventListener('keydown', (e) => { const r = e.target.closest('[data-i]'); if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); s.pick = Number(r.dataset.i); show(); $(`#list [data-i="${s.pick}"]`).focus(); } });
$('#reveal').addEventListener('click', () => { s.open = !s.open; show(); });
$$('[data-list]').forEach((b) => b.addEventListener('click', () => { s.list = b.dataset.list; s.pick = 0; $$('[data-list]').forEach((o) => o.setAttribute('aria-pressed', String(o === b))); show(); }));
$('#day').innerHTML = days.map((d, i) => `<option value="${i}"${i === s.day ? ' selected' : ''}>${long.format(new Date(`${d}T00:00:00Z`))}</option>`).join('');
$('#day').addEventListener('change', (e) => { s.day = Number(e.target.value); s.pick = 0; show(); });
$('#copy-reply').addEventListener('click', (e) => copy($('#reply').textContent, e.currentTarget));

// ---- charts with a sentence for every bar
const F = D.facts;
const times = ['never handed over', 'handed over once', 'handed over twice', 'handed over 3 times', 'handed over 4 times', 'handed over 5 times or more'];
const charts = {
  rule: { items: [{ label: 'My list', v: D.test.rule, color: C.miss, t: `Of the 20 cases that my list put first, ${pct(D.test.rule, 1)} were late in the end. Tested on ${D.test.mornings} mornings that the rule had never seen.` }, { label: 'Oldest case first', v: D.test.oldest, color: C.out, t: `Taking the oldest cases first finds ${pct(D.test.oldest, 1)}. This simple rule is almost as good, needs no calculation, and everybody understands it. I would start with it.` }, { label: 'Any 20 cases', v: D.test.average, color: C.stay, t: `Without any order, ${pct(D.test.average, 1)} of the open cases end late.` }, { label: 'Newest case first', v: D.test.newest, color: C.stay, t: `Taking the newest cases first is comfortable, because they are easy to solve. Only ${pct(D.test.newest, 1)} of them were in danger, and the old ones get even older.` }], start: 1, fmt: (v) => pct(v) },
  young: { items: [{ label: 'Teams with a slow record', v: D.test.young.rule, color: C.miss, t: `Ten new cases a day from teams that were often late before: ${pct(D.test.young.rule)} of them were late again.` }, { label: 'All new cases', v: D.test.young.average, color: C.stay, t: `Among all cases that are less than a day old, ${pct(D.test.young.average)} end late.` }, { label: 'Teams with a fast record', v: D.test.young.best, color: C.in, t: `Ten new cases a day from the fastest teams: only ${pct(D.test.young.best)} were late.` }], start: 0, fmt: (v) => pct(v) },
  moves: { items: F.moves.map(([m, k, h, l]) => ({ label: times[m][0].toUpperCase() + times[m].slice(1), v: l, color: m ? C.miss : C.stay, t: `${n(k)} cases were ${times[m]}. Half of them were solved within ${hours(h)}, and ${pct(l)} were late.` })), start: 2, fmt: (v) => pct(v) },
  wait: { items: [{ label: 'The desk had to ask back', v: F.alike[1], color: C.miss, t: `${n(F.waited[1][1])} cases waited for an answer from the requester. ${pct(F.waited[1][3])} of them were late, and half of them took longer than ${hours(F.waited[1][2])}.` }, { label: 'Similar cases without asking back', v: F.alike[2], color: C.stay, t: `Same category, same priority, same number of hand-overs, but the desk had everything it needed: ${pct(F.alike[2])} were late. The comparison is not a proof, but the difference is large.` }], start: 0, fmt: (v) => pct(v) },
  people: { items: F.people.slice(0, 10).map(([cat, k, most, solvers]) => ({ label: cat, v: most / k, color: most / k > 0.5 ? C.miss : most / k > 0.3 ? C.move : C.stay, t: `${n(k)} cases of ${cat}. One person solved ${n(most)} of them, ${pct(most / k)}. ${n(solvers - 1)} other people solved the rest. ${most / k > 0.5 ? 'If this person is on holiday, the knowledge is too. Write it down first, then train a second person.' : most / k > 0.3 ? 'A second person should solve every third case, so that the knowledge spreads.' : 'The knowledge is spread well.'}` })), start: 0, fmt: (v) => pct(v) },
};
function chart(k) {
  const c = charts[k];
  c.at ??= c.start;
  bars($(`#c-${k}`), c.items, { picked: c.at, fmt: c.fmt, most: 1, labelMax: 260, pick: (i) => { c.at = i; chart(k); } });
  $(`#t-${k}`).textContent = c.items[c.at].t;
}
Object.keys(charts).forEach(chart);
onResize(() => Object.keys(charts).forEach(chart));
show();
void [people, one];
