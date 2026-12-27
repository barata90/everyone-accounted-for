// Faster and simpler: what one change brings, with sliders, and the time that a month really takes.
import D from '../public/data/desk.json';
import P from '../public/data/better.json';
import { bars, C, onResize } from './lib/draw.js';
import { $, $$, answer, keep, n, one, pct } from './lib/say.js';

// ---- the question desk
const F = D.facts;
const waits = F.waited[1][1];
const many = F.moves.filter((m) => m[0] >= 2);
const manyN = many.reduce((a, m) => a + m[1], 0);
const manyLate = many.reduce((a, m) => a + m[1] * m[3], 0) / manyN;
const once = F.moves[1][3];
const v = { form: 30, route: 20, ...keep.get('better', {}) };
function desk() {
  const a = waits * (v.form / 100) * (F.alike[1] - F.alike[2]);
  const b = manyN * (v.route / 100) * (manyLate - once);
  const late = F.late - a - b;
  $('#form-v').textContent = `${v.form}%`;
  $('#route-v').textContent = `${v.route}%`;
  const items = [{ label: 'Late today', v: F.late / F.cases, color: C.miss }, { label: 'Late after both changes', v: late / F.cases, color: C.in }];
  bars($('#desk-chart'), items, { fmt: (x) => pct(x, 1), most: 0.5, labelMax: 230, picked: null, pick: () => {} });
  answer($('#desk-said'), {
    kind: 'in', title: `${n(a + b)} fewer late cases`,
    lines: [`The form saves ${n(a)} of them: ${n(waits)} cases waited for a missing fact, and ${pct(F.alike[1])} of those were late, against ${pct(F.alike[2])} of similar cases that did not wait.`, `Sending a case to the right person saves ${n(b)}: ${n(manyN)} cases were handed over twice or more, and ${pct(manyLate)} of them were late, against ${pct(once)} with one hand-over.`],
    todo: a >= b ? 'Start with the form. It is one page, and nobody has to learn a new system.' : 'Start with the routing list. It is one table that says who knows what.', how: 'An estimate. It assumes that an avoided wait makes a case as good as a similar case without a wait. I would test it with one team for four weeks.',
  });
  keep.set('better', v);
}
for (const k of ['form', 'route']) { $(`#${k}`).value = v[k]; $(`#${k}`).addEventListener('input', (e) => { v[k] = Number(e.target.value); desk(); }); }

// ---- the month
const mins = keep.get('minutes', P.steps.map((s) => s.minutes));
function month() {
  const total = mins.reduce((a, b) => a + b, 0);
  const left = P.steps.reduce((a, s, i) => a + (s.stays ? mins[i] : 0), 0);
  $('#month-said').innerHTML = `<b>${one(total / 60)} hours by hand, ${one(left / 60)} hours with the check.</b> That gives back ${one(((total - left) * 12) / 60)} hours a year for work that needs a person: talking to the units and explaining the numbers. The machine part took ${P.seconds} seconds for the last month.`;
}
$('#steps').innerHTML = P.steps.map((s, i) => `<tr><td>${s.name}</td><td data-h="How it works now">${s.now}</td><td data-h="Minutes by hand"><input type="number" min="0" max="999" value="${mins[i]}" data-m="${i}" aria-label="Minutes for ${s.name.toLowerCase()}"></td><td data-h="Who decides">${s.who}</td></tr>`).join('');
$('#steps').addEventListener('input', (e) => { const i = e.target.dataset.m; if (i === undefined) return; mins[i] = Math.max(0, Number(e.target.value) || 0); keep.set('minutes', mins); month(); });

// ---- the list of changes
let at = 0;
function change() {
  const c = P.changes[at];
  $$('[data-c]').forEach((b, i) => b.setAttribute('aria-selected', String(i === at)));
  answer($('#change-said'), { kind: ['in', 'out', 'move'][at % 3], title: c.name, lines: [c.why, `Effect: ${c.effect}`, `How I would measure it: ${c.measure}`], todo: `First step: ${c.first}` });
}
$('#changes').innerHTML = P.changes.map((c, i) => `<tr tabindex="0" data-c="${i}"><td>${i + 1}</td><td data-h="Change"><b style="font-weight:620">${c.name}</b></td><td data-h="Work to do">${c.effort}</td><td data-h="Who benefits">${c.who}</td></tr>`).join('');
const choose = (t) => { const r = t.closest('[data-c]'); if (r) { at = Number(r.dataset.c); change(); } };
$('#changes').addEventListener('click', (e) => choose(e.target));
$('#changes').addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(e.target); } });
desk();
month();
change();
onResize(desk);
