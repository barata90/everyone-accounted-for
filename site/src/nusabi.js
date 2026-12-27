// NusaBI: a question, the chart that answers it, and the same formula in two tools.
import N from '../public/data/nusabi.json';
import { $, $$, answer, esc } from './lib/say.js';

const picture = $('#q-pic');
function question(i) {
  const q = N.questions[i];
  $$('[data-q]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.q) === i)));
  if (!picture.src.endsWith(q.pic)) { picture.removeAttribute('width'); picture.removeAttribute('height'); picture.src = `/img/${q.pic}`; picture.alt = q.alt; }
  answer($('#q-said'), { kind: q.kind, title: q.name, lines: [q.read, q.care], todo: q.use });
}
$('#questions').addEventListener('click', (e) => { const b = e.target.closest('[data-q]'); if (b) question(Number(b.dataset.q)); });

function formula(i) {
  const f = N.formulas[i];
  $('#m-why').textContent = `${f.why} ${f.rule ? 'One part differs: NusaBI hides small groups by a setting of the number. Power BI has no such setting, so the rule is written into the formula.' : 'The same text works in both tools.'}`.trim();
  $('#m-nusabi').textContent = f.nusabi;
  $('#m-bi').innerHTML = f.rule ? esc(f.bi).replace(/^(IF\(\[[^\]]+\] &gt;= \d+, )([\s\S]*)(\))$/, '<mark>$1</mark>$2<mark>$3</mark>') : esc(f.bi);
}
$('#m-pick').addEventListener('change', (e) => formula(Number(e.target.value)));
question(0);
formula(Number($('#m-pick').value));
