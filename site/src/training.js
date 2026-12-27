// Training: six lessons with real numbers, eight practice cases, the first 30 days, and a cover plan.
import T from '../public/data/training.json';
import { bars, C, onResize } from './lib/draw.js';
import { $, $$, answer, esc, keep, list, n } from './lib/say.js';

const COLOR = { move: C.move, miss: C.miss, out: C.out, in: C.in, stay: '#8d86a3' };
let at = 0;
let bar = 1;
function lesson() {
  const l = T.lessons[at];
  $$('[data-l]').forEach((b, i) => b.setAttribute('aria-pressed', String(i === at)));
  $('#lesson-real').textContent = l.real;
  const paint = () => {
    bars($('#lesson-chart'), l.bars.map(([label, v], i) => ({ label, v: v ?? 0, kept: v, color: i === bar ? COLOR[l.color] : C.stay })), { picked: bar, fmt: (v, d) => (d.kept === null ? 'under 10' : n(v)), labelMax: 300, pick: (i) => { bar = i; paint(); } });
    const [name, v] = l.bars[bar];
    const first = l.bars[0];
    $('#lesson-bar').textContent = bar === 0 ? `${name}: ${n(v)}. Compare it with the next bar.` : v === null ? `${name}: fewer than 10, instead of ${n(first[1])}.` : `${name}: ${n(v)}. ${v > first[1] ? `${n(v - first[1])} more than "${first[0]}".` : v < first[1] ? `${n(first[1] - v)} fewer than "${first[0]}".` : ''}`;
  };
  paint();
  lesson.again = paint;
  answer($('#said'), { kind: { stay: 'out' }[l.color] ?? l.color, title: l.name, lines: ['How to recognise it:', l.see], todo: l.do, how: `In Workday, look at: ${l.setting}.` });
  $('#said').insertAdjacentHTML('beforeend', `<p style="margin-top:12px"><a href="${l.link}">See it in the data</a></p>`);
}
$('#lessons').addEventListener('click', (e) => { const b = e.target.closest('[data-l]'); if (b) { at = Number(b.dataset.l); bar = 1; lesson(); } });
lesson();
onResize(() => lesson.again());

// ---- practice
const q = { i: 0, given: null, right: 0 };
function quiz() {
  const box = $('#quiz');
  if (q.i >= T.quiz.length) {
    box.innerHTML = `<div style="grid-column:1/-1"><h3>${q.right} of ${T.quiz.length} right</h3><p style="margin-top:10px">${q.right >= 7 ? 'You can close a month. The next step is to write the question to the unit.' : q.right >= 4 ? 'Good. Read the lessons again that belong to your mistakes, and try once more.' : 'These cases are hard at the start. Go through the six lessons first, then try again.'}</p><button type="button" class="btn main" style="margin-top:18px" id="again">Start again</button></div>`;
    $('#again').addEventListener('click', () => { Object.assign(q, { i: 0, given: null, right: 0 }); quiz(); });
    return;
  }
  const c = T.quiz[q.i];
  box.innerHTML = `<div><p class="note">Case ${q.i + 1} of ${T.quiz.length}</p><h3>${esc(c.t)}</h3><table style="margin-top:14px"><tbody>${c.rows.map(([a, b]) => `<tr><th scope="row" style="font-weight:480">${esc(a)}</th><td class="r"><b>${esc(b)}</b></td></tr>`).join('')}</tbody></table></div>
<div class="opts" role="group" aria-label="What happened?">${c.o.map((k) => `<button type="button" data-o="${k}"${q.given ? ' disabled' : ''} class="${q.given && k === c.a ? 'right' : q.given === k ? 'wrong' : ''}">${T.answers[k]}</button>`).join('')}</div>
<div class="end" aria-live="polite">${q.given ? `<p><b>${q.given === c.a ? 'Right.' : `Not this time. The answer is: ${T.answers[c.a].toLowerCase()}.`}</b> ${esc(c.w)}</p><p class="row" style="margin-top:14px"><button type="button" class="btn main" id="next">${q.i + 1 < T.quiz.length ? 'Next case' : 'See the result'}</button><a href="${c.l}">Look at it in the data</a></p>` : '<p class="note">Choose one answer.</p>'}</div>`;
  $$('[data-o]', box).forEach((b) => b.addEventListener('click', () => { q.given = b.dataset.o; if (q.given === c.a) q.right += 1; quiz(); $('#next').focus({ preventScroll: true }); }));
  $('#next')?.addEventListener('click', () => { q.i += 1; q.given = null; quiz(); });
}
quiz();

// ---- the first 30 days
const ticks = new Set(keep.get('days', []));
$('#days').innerHTML = T.days.map((d, i) => `<div><h3>${d.name}</h3><p class="goal">${d.goal}</p><ul>${d.steps.map((s, k) => `<li><label><input type="checkbox" value="${i}.${k}"${ticks.has(`${i}.${k}`) ? ' checked' : ''}><span>${s}</span></label></li>`).join('')}</ul><p class="done"><b>Done when:</b> ${d.done}</p></div>`).join('');
$('#days').addEventListener('change', (e) => { if (e.target.checked) ticks.add(e.target.value); else ticks.delete(e.target.value); keep.set('days', [...ticks]); });

// ---- the cover plan
const team = [...new Set(T.tasks.flatMap((t) => [t[1], t[2]]))].filter(Boolean).sort();
const away = new Set(['Aisha']);
function cover() {
  $('#away').innerHTML = team.map((p) => `<button type="button" class="btn small" data-p="${p}" aria-pressed="${away.has(p)}">${p} is away</button>`).join('');
  const state = T.tasks.map(([task, a, b, guide]) => { const here = [a, b].filter((p) => p && !away.has(p)); return { task, a, b, guide, here }; });
  $('#tasks').innerHTML = `<thead><tr><th scope="col">Work</th><th scope="col">First person</th><th scope="col">Second person</th><th scope="col">Guide</th><th scope="col">Now done by</th></tr></thead><tbody>${state.map((x) => `<tr class="${x.here.length ? '' : 'gap'}"><td>${x.task}</td><td data-h="First person">${x.a}</td><td data-h="Second person">${x.b || 'nobody yet'}</td><td data-h="Guide">${x.guide}</td><td data-h="Now done by"><b>${x.here[0] ?? 'nobody'}</b></td></tr>`).join('')}</tbody>`;
  const gaps = state.filter((x) => !x.here.length);
  const single = state.filter((x) => !x.b);
  answer($('#cover-said'), gaps.length ? { kind: 'miss', title: `${n(gaps.length)} ${gaps.length === 1 ? 'task stops' : 'tasks stop'}`, lines: [`Nobody can do: ${list(gaps.map((x) => x.task[0].toLowerCase() + x.task.slice(1)))}.`, single.length ? `${n(single.length)} tasks have no second person at all, whoever is away.` : ''], todo: 'Choose a second person for each of them this month. Write the guide first, then let the second person do the task twice with help.' } : { kind: 'in', title: away.size ? 'Everything goes on' : 'Everybody is here', lines: [away.size ? `With ${list([...away])} away, every task still has a person who knows it.` : 'Choose somebody who is on holiday.', `Two tasks still have no second person: ${list(single.map((x) => x.task[0].toLowerCase() + x.task.slice(1)))}.`], todo: 'Close these two gaps before the next holiday season.' });
}
$('#away').addEventListener('click', (e) => { const b = e.target.closest('[data-p]'); if (!b) return; const p = b.dataset.p; if (away.has(p)) away.delete(p); else away.add(p); cover(); $(`[data-p="${p}"]`).focus(); });
cover();
