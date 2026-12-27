// NusaBI: what job ads ask for, the comparison with two paid tools, the server for a team, the new charts, and the same formula in two tools.
import N from '../public/data/nusabi.json';
import { bars, C, onResize } from './lib/draw.js';
import { $, $$, answer, esc } from './lib/say.js';

const links = (box, list) => box.insertAdjacentHTML('beforeend', `<p class="go">${list.map(([label, href], k) => `<a class="btn small${k || href.startsWith('http') ? '' : ' main'}" href="${href}">${esc(label)}</a>`).join('')}</p>`);
/** Shows another picture. The first one is in the page already, with its size. */
function swap(img, file, alt) {
  if (img.src.endsWith(file)) return;
  img.removeAttribute('width');
  img.removeAttribute('height');
  img.src = `/img/${file}`;
  img.alt = alt;
}

// ---- what job ads ask for
let at = 0;
const COLOR = { in: C.in, out: C.out, move: C.move, miss: C.miss };
function draw() {
  bars($('#asked-chart'), N.asked.map((a) => ({ label: a.ask, v: a.n, color: COLOR[a.kind] })), { picked: at, pick: (i) => { at = i; draw(); ask(); }, fmt: (v) => `${v}`, most: N.ads, labelMax: 220 });
}
function ask() {
  const a = N.asked[at];
  swap($('#asked-pic'), a.pic, a.alt);
  $('#asked-open').href = a.go[1];
  answer($('#asked-said'), { kind: a.kind, title: a.name, lines: [`${a.n} of ${N.ads} ads ask for this: ${a.ask}.`, ...a.lines], todo: a.todo });
  links($('#asked-said'), [a.go]);
}
draw();
ask();
onResize(draw);

// ---- next to the paid tools
function versus(i) {
  const v = N.compared[i];
  $$('#versus tbody tr').forEach((r, k) => r.setAttribute('aria-selected', String(k === i)));
  const choice = { nusabi: 'NusaBI', paid: 'the paid tools', same: 'no difference' }[v.best];
  answer($('#versus-said'), { kind: v.best === 'nusabi' ? 'in' : v.best === 'same' ? 'out' : 'move', title: `${v.title}: ${choice}`, lines: v.why });
  if (!v.from.length) return;
  $('#versus-said').insertAdjacentHTML('beforeend', '<p class="how">Sources</p>');
  links($('#versus-said'), v.from);
}
const choose = (e) => { const r = e.target.closest('[data-v]'); if (r) versus(Number(r.dataset.v)); };
$('#versus').addEventListener('click', choose);
$('#versus').addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(e); } });
versus(0);

// ---- the server for a team, step by step
function step(i) {
  const s = N.team[i];
  $$('[data-t]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.t) === i)));
  swap($('#team-pic'), s.pic, s.alt);
  answer($('#team-said'), { kind: s.kind, title: s.name, lines: s.lines, todo: s.todo });
}
$('#team-steps').addEventListener('click', (e) => { const b = e.target.closest('[data-t]'); if (b) step(Number(b.dataset.t)); });

// ---- charts for people data
function question(i) {
  const q = N.questions[i];
  $$('[data-q]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.q) === i)));
  swap($('#q-pic'), q.pic, q.alt);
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
step(0);
question(0);
formula(Number($('#m-pick').value));
