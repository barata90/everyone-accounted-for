// The first 90 days: every step with its hours, its proof and its risk. And the first question to every partner.
import P from '../public/data/plan.json';
import { $, $$, answer, esc, keep, many, n } from './lib/say.js';

const kinds = ['in', 'out', 'move', 'miss'];
function step(i) {
  const s = P.steps[i];
  $$('[data-s]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.s) === i)));
  answer($('#s-said'), {
    kind: kinds[s.track], title: s.name,
    lines: [s.to > s.from ? `Week ${s.from} to week ${s.to}` : `Week ${s.from}`, s.what, `Time: ${many(s.mine, 'hour')} of mine, ${many(s.others, 'hour')} of others. ${s.who}.`, `What can go wrong: ${s.risk[0].toLowerCase()}${s.risk.slice(1)}`],
    todo: `It worked when: ${s.worked[0].toLowerCase()}${s.worked.slice(1)}`,
  });
}
document.querySelector('.plan').addEventListener('click', (e) => { const b = e.target.closest('[data-s]'); if (b) step(Number(b.dataset.s)); });

// ---- hours a week and what they mean
const mine = P.steps.reduce((a, s) => a + s.mine, 0);
const LEAST = 11; // two real months beside the old report, and the weeks before and after them
function hours(h) {
  $('#h-v').textContent = h;
  const weeks = Math.max(LEAST, Math.ceil(mine / h));
  $('#h-said').innerHTML = `<b>About ${weeks} weeks.</b> ${mine / h < LEAST ? `More hours do not make it faster: the check has to run beside the old report for two real months.` : weeks <= 14 ? `That fits into 90 days and leaves ${n(40 - h)} hours a week for the daily work.` : `That is longer than 90 days. I would then start with the numbers and the questions, and move the training to the next three months.`}`;
  keep.set('plan-hours', h);
}
$('#hours').value = keep.get('plan-hours', 10);
$('#hours').addEventListener('input', (e) => hours(Number(e.target.value)));

// ---- partners
function partner(i) {
  const p = P.partners[i];
  $$('[data-p]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.p) === i)));
  $('#p-facts').innerHTML = [['What matters to them', p.cares], ['What I offer', p.offer], ['What I need', p.ask]].map(([a, b]) => `<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join('');
  answer($('#p-words'), { kind: 'out', title: `“${p.start}”`, lines: ['My first question. Then I listen, write down the answer in their words, and read it back before I say anything about my plan.'], todo: 'If the answer changes the plan, the plan changes. And I tell them so.' });
}
$('#partner-list').addEventListener('click', (e) => { const b = e.target.closest('[data-p]'); if (b) partner(Number(b.dataset.p)); });
step(3);
hours(Number($('#hours').value));
partner(1);
