// Every skill with its proof, a search, and the lines of a job ad next to the pages that show them.
import S from '../public/data/skills.json';
import { match } from './lib/match.js';
import { $, $$, answer, esc, many } from './lib/say.js';

const KIND = ['in', 'out', 'move', 'miss', 'in'];
const link = ([label, href], main) => `<a class="btn small${main ? ' main' : ''}" href="${href}">${esc(label)}</a>`;
function show(i, move) {
  const s = S.skills[i];
  $$('#skills [data-i]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.i) === i)));
  answer($('#said'), { kind: KIND[s.g], title: s.name, lines: [s.proof], todo: s.try });
  $('#said').insertAdjacentHTML('beforeend', `<p class="go">${s.links.map((l, k) => link(l, k === 0)).join('')}</p>`);
  if (move) $(`#skills [data-i="${i}"]`).scrollIntoView({ block: 'center', behavior: 'smooth' });
}
$('#skills').addEventListener('click', (e) => { const b = e.target.closest('[data-i]'); if (b) show(Number(b.dataset.i)); });

// ---- search
const rules = S.skills.map((s) => new RegExp(`(?<![a-z])(?:${s.words})`, 'i'));
$('#find').addEventListener('input', (e) => {
  const q = e.target.value.trim().toLowerCase();
  let k = 0;
  $$('#skills [data-i]').forEach((b) => {
    const i = Number(b.dataset.i);
    const s = S.skills[i];
    const yes = !q || `${s.name} ${s.proof} ${s.try} ${s.links.map((l) => l[0]).join(' ')}`.toLowerCase().includes(q) || (q.length > 2 && rules[i].test(q));
    b.closest('li').hidden = !yes;
    k += yes;
  });
  $$('#skills .group').forEach((g) => { g.hidden = !$('li:not([hidden])', g); });
  $('#found').textContent = q ? (k ? many(k, 'skill') : 'Nothing found. Try another word, for example privacy.') : '';
});

// ---- a whole job ad
function ad() {
  const text = $('#ad-text').value;
  if (!text.trim()) { $('#ad-said').innerHTML = '<p class="said">Paste the text of an ad first, or try the example.</p>'; return; }
  const { found, open } = match(text, S.skills);
  $('#ad-said').innerHTML = `<h3>${found.length ? `${many(found.length, 'line')} with a proof on this site` : 'No line with a proof'}</h3><p class="note" style="margin-top:6px">The page looks for words. It cannot judge how well I do something. The links let you do that.</p>${found.length ? `<ol>${found.map((f) => `<li><span>${esc(f.line)}</span><span class="proofs">${f.skills.map((i) => `<button type="button" data-go="${i}">${esc(S.skills[i].name)}</button>`).join('')}</span></li>`).join('')}</ol>` : ''}${open.length ? `<details${found.length ? '' : ' open'}><summary>${many(open.length, 'line')} without a match</summary><p class="note" style="margin-top:8px">Some of them describe the company. The others are not shown here.</p><ol>${open.map((l) => `<li>${esc(l)}</li>`).join('')}</ol></details>` : ''}`;
}
$('#ad-go').addEventListener('click', ad);
$('#ad-example').addEventListener('click', () => { $('#ad-text').value = S.example; ad(); });
$('#ad-said').addEventListener('click', (e) => { const b = e.target.closest('[data-go]'); if (b) show(Number(b.dataset.go), true); });
show(1);
