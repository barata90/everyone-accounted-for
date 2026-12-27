// Build a report: two million records in the browser, every number explained, every small group hidden.
import { ask, answerWith, EXAMPLES } from './lib/ask.js';
import { C, onResize } from './lib/draw.js';
import { engine, query, table } from './lib/engine.js';
import { DATES, definition, FIELDS, fieldsFor, fresh, grid, isMoves, MEASURES, PERIODS, recipe, records, sql, tables, tidy, title } from './lib/model.js';
import { $, $$, answer, copy, esc, list, n, one, pct } from './lib/say.js';

let r = fresh();
let g = null;
let shown = null;
let ran = 0;
const box = $('#result');
const said = $('#said');
const fmt = (v, kind = MEASURES[r.measure].kind) => (v === null || Number.isNaN(v) ? 'none' : kind === 'pct' ? pct(v, 1) : kind === 'usd' ? `$${n(v)}` : n(v));
const tell = (share, text) => { $('#load').hidden = false; $('#load').textContent = `${text}${share ? `, ${pct(share)}` : ''}`; };
const showOf = (f) => (v) => (v === 'Not reported' ? v : FIELDS[f].show ? FIELDS[f].show(String(v)) : String(v));

// ---- running a report
async function run() {
  const me = ++ran;
  r = tidy(r);
  controls();
  box.setAttribute('aria-busy', 'true');
  const start = performance.now();
  try {
    await Promise.all(tables(r).map((t) => table(t, tell)));
    const lines = await query(sql(r));
    if (me !== ran) return;
    g = grid(r, lines);
    shown = null;
    paint();
    $('#load').hidden = false;
    $('#load').textContent = `${n(records(r))} records read in ${one((performance.now() - start) / 1000)} seconds, on your computer.`;
    overall();
    texts();
  } catch (e) {
    if (me !== ran) return;
    box.innerHTML = '';
    answer(said, { kind: 'miss', title: 'The records did not load', lines: ['The database needs about 40 MB and a current browser. Check the connection and try again.', String(e.message ?? e).slice(0, 160)], todo: 'All other pages work without it.' });
  } finally { if (me === ran) box.removeAttribute('aria-busy'); }
}

const shade = (v, lo, hi) => { const s = hi > lo ? (v - lo) / (hi - lo) : 0; return `rgb(85 60 172 / ${(0.05 + 0.5 * Math.max(0, Math.min(1, s))).toFixed(3)})`; };
function paint() {
  const m = MEASURES[r.measure];
  $('#title').textContent = title(r);
  $('#definition').textContent = definition(r);
  if (!g.rows.length) { box.innerHTML = '<p class="note">Nobody matches these choices. Remove a filter.</p>'; return; }
  const most = 60;
  const rows = g.rows.slice(0, most);
  const cols = g.cols.slice(0, 14);
  const cell = (a, b) => g.cells.get(`${a}|${b}`);
  const values = [...g.cells.values()].filter((c) => !c.hidden && c.v !== null).map((c) => c.v);
  const [lo, hi] = [Math.min(...values, 0), Math.max(...values)];
  const time = FIELDS[r.rows].time;
  const put = (c, a, b) => (!c || !c.n ? '<td class="r zero">0</td>' : c.hidden ? `<td class="r few" data-a="${esc(a)}" data-b="${esc(b)}" tabindex="0">under 10</td>` : `<td class="r" data-a="${esc(a)}" data-b="${esc(b)}" tabindex="0"${r.cols ? ` style="background:${shade(c.v, lo, hi)}"` : ''}>${fmt(c.v)}</td>`);
  const head = r.cols ? `<tr><th scope="col">${FIELDS[r.rows].label}</th>${cols.map((b) => `<th scope="col" class="r">${esc(g.showCol(b))}</th>`).join('')}<th scope="col" class="r">All</th></tr>` : `<tr><th scope="col">${FIELDS[r.rows].label}</th><th scope="col" class="bar-h"><span class="sr">Bar</span></th><th scope="col" class="r">${m.label}</th></tr>`;
  const line = (a) => {
    if (r.cols) return `<tr><th scope="row">${esc(g.showRow(a))}</th>${cols.map((b) => put(cell(a, b), a, b)).join('')}${put(g.rowSum.get(a), a, '')}</tr>`;
    const c = cell(a, '');
    return `<tr><th scope="row">${esc(g.showRow(a))}</th><td class="bar" data-a="${esc(a)}" data-b=""><i style="width:${c && !c.hidden && c.v > 0 ? ((c.v / hi) * 100).toFixed(1) : 0}%;background:${m.moves === 'Joined' ? C.in : m.moves === 'Left' || m.turnover ? C.out : '#2f7fc1'}"></i></td>${put(c, a, '')}</tr>`;
  };
  box.innerHTML = `<div class="scroll" tabindex="0"><table class="grid${r.cols ? ` cross${cols.length > 7 ? ' dense' : ''}` : ''}"><thead>${head}</thead><tbody>${rows.map(line).join('')}</tbody><tfoot><tr><th scope="row">All</th>${r.cols ? cols.map((b) => put(g.colSum.get(b), '', b)).join('') : '<td></td>'}${put(g.all, '', '')}</tr></tfoot></table></div>`;
  const cut = [g.rows.length > most ? `The ${most} largest of ${n(g.rows.length)} ${FIELDS[r.rows].many} are shown. The download has all of them.` : '', g.cols.length > 14 ? `The first 14 of ${g.cols.length} columns are shown.` : '', g.hidden ? `${g.hidden === 1 ? 'One small group is' : `${n(g.hidden)} small groups are`} hidden. When a single group is under 10, the next smallest is hidden too, so nobody can work it out from the total.` : '', time ? '' : ''].filter(Boolean);
  $('#cut').textContent = cut.join(' ');
}

// ---- explaining: the whole report, and every number that is clicked
function overall() {
  const m = MEASURES[r.measure];
  const c = [...g.cells.entries()].filter(([, x]) => !x.hidden && x.v !== null && x.n > 0).sort((a, b) => b[1].v - a[1].v);
  if (!c.length) return;
  const name = (k) => { const [a, b] = k.split('|'); return r.cols ? `${g.showRow(a)}, ${g.showCol(b)}` : g.showRow(a); };
  const [first, last] = [c[0], c.at(-1)];
  const lines = m.adds ? [`${name(first[0])} is the largest with ${fmt(first[1].v)}, ${pct(first[1].v / g.all.v)} of the total of ${fmt(g.all.v)}.`, c.length > 5 ? (() => { let run = 0; let k = 0; for (const x of c) { run += x[1].v; k += 1; if (run >= g.all.v * 0.8) break; } return k < c.length * 0.7 ? `${n(k)} of ${n(c.length)} ${r.cols ? 'groups' : FIELDS[r.rows].many} hold 80% of it.` : 'It is spread out: no small number of groups holds most of it.'; })() : '']
    : [`For everybody together it is ${fmt(g.all.v)}.`, `The highest is ${name(first[0])} with ${fmt(first[1].v)}, the lowest is ${name(last[0])} with ${fmt(last[1].v)}.`, m.turnover && first[1].v > 1 ? ABOVE : ''];
  answer(said, { kind: m.moves === 'Joined' ? 'in' : 'out', title: m.adds ? `${fmt(g.all.v)} in total` : `${fmt(g.all.v)} for everybody`, lines, todo: 'Click a number to see what is special about this group.' });
}

const low = (t) => t[0].toLowerCase() + t.slice(1);
const ABOVE = 'More than 100% means that more people left in the year than worked there on average. This happens with seasonal work and short contracts.';
const LOOK = {
  age: (t) => (/^\d/.test(t) ? `are aged ${t}` : t === 'Under 20' ? 'are under 20' : `are ${t}`), service: (t) => `have ${low(t)}${/years? or more$|years?$/.test(t) ? ' of service' : ''}`, education: (t) => `have ${/degree|doctorate/i.test(t) ? 'a ' : ''}${low(t)}${t === 'High school or less' ? '' : ''}`,
  family: (t) => `work in ${t}`, role: (t) => ({ Manager: 'are managers', 'Team leader': 'are team leaders', Staff: 'have no staff to lead' })[t] ?? `are ${low(t)}`, contract: (t) => `have a ${low(t)} contract`, department: (t) => `work in ${t}`,
};
/** Compares the people behind a number with everybody else and returns the two largest differences. */
async function special(filters) {
  const base = { ...r, filters: r.filters };
  const from = isMoves(r) ? 'moves' : `people_${MEASURES[r.measure].turnover ? '202610' : r.date}`;
  const dims = ['age', 'service', 'education', 'family', 'role', 'contract', 'department'].filter((d) => ![r.rows, r.cols].includes(d) && !r.filters.some((f) => f.field === d));
  const cond = (f) => (f.length ? f.map((x) => `${FIELDS[x.field].sql} in (${x.values.map((v) => (FIELDS[x.field].time ? Number(v) : `'${String(v).replaceAll("'", "''")}'`)).join(',')})`).join(' and ') : 'true');
  const inside = cond(filters);
  const all = [cond(base.filters), ...(isMoves(r) ? [`what = '${MEASURES[r.measure].moves}'`, `ym between ${PERIODS[r.period].from} and ${PERIODS[r.period].to}`] : [])].join(' and ');
  const parts = dims.map((d) => `select '${d}' as d, ${FIELDS[d].sql} as k, count(*) filter (${inside}) as a, count(*) as b from ${from} where ${all} group by 1, 2`);
  const rows = await query(`with x as (${parts.join(' union all ')}), t as (select *, sum(a) over (partition by d) as ta, sum(b) over (partition by d) as tb from x) select d, k, a / ta as pa, b / tb as pb, a from t where a >= 10 and k <> 'Not reported' order by abs(a / ta - b / tb) desc limit 12`);
  const out = [];
  for (const x of rows) { if (out.some((o) => o.d === x.d)) continue; if (Math.abs(x.pa - x.pb) < 0.04) break; out.push(x); if (out.length === 2) break; }
  return out.map((x) => `${pct(x.pa)} of them ${LOOK[x.d](showOf(x.d)(x.k))}. For everybody in this report it is ${pct(x.pb)}.`);
}

async function explain(a, b) {
  const m = MEASURES[r.measure];
  const c = a && b !== undefined && (b || !r.cols) ? g.cells.get(`${a}|${b}`) : a ? g.rowSum.get(a) : b ? g.colSum.get(b) : g.all;
  if (!c) return;
  const name = [a ? g.showRow(a) : '', b ? g.showCol(b) : ''].filter(Boolean).join(', ') || 'Everybody';
  shown = `${a}|${b}`;
  $$('td[data-a]', box).forEach((td) => td.classList.toggle('on', td.dataset.a === a && td.dataset.b === b));
  if (c.hidden) { answer(said, { kind: 'miss', title: `${name}: hidden`, lines: [c.second ? 'This group has ten people or more. It is hidden because another group in the same line is under 10, and its size could be worked out from the total.' : 'Fewer than ten people stand behind this number. In a small group, colleagues could recognise a person.'], todo: 'If a decision depends on this group, ask the data owner for access. Do not try to rebuild the number.' }); return; }
  const lines = [];
  const same = [...(b === '' || !r.cols ? g.rows.map((x) => [x, r.cols ? g.rowSum.get(x) : g.cells.get(`${x}|`)]) : a === '' ? g.cols.map((x) => [x, g.colSum.get(x)]) : g.rows.map((x) => [x, g.cells.get(`${x}|${b}`)]))].filter(([, x]) => x && x.n && !x.hidden && x.v !== null);
  const field = a === '' && r.cols ? FIELDS[r.cols] : FIELDS[r.rows];
  if (name !== 'Everybody') {
    if (m.adds) lines.push(`That is ${pct(c.v / g.all.v, c.v / g.all.v < 0.1 ? 1 : 0)} of everybody in this report.`);
    else { const d = c.v - g.all.v; lines.push(Math.abs(d) < 1e-9 ? 'The same as for everybody.' : m.kind === 'pct' ? `That is ${one(Math.abs(d) * 100)} percentage points ${d > 0 ? 'above' : 'below'} the ${fmt(g.all.v)} for everybody.` : `That is ${fmt(Math.abs(d))} ${d > 0 ? 'above' : 'below'} the ${fmt(g.all.v)} for everybody.`); }
    if (field.time) { const i = g.rows.indexOf(Number(a)) >= 0 ? g.rows.indexOf(Number(a)) : g.rows.indexOf(a); const p = i > 0 ? (r.cols ? g.cells.get(`${g.rows[i - 1]}|${b}`) ?? g.rowSum.get(g.rows[i - 1]) : g.cells.get(`${g.rows[i - 1]}|`)) : null; if (p?.v) lines.push(`${c.v >= p.v ? 'Up' : 'Down'} from ${fmt(p.v)} the month before.`); }
    else if (same.length > 2) { const rank = same.filter(([, x]) => x.v > c.v).length + 1; lines.push(rank === 1 ? `The highest of ${same.length} ${field.many}.` : rank === same.length ? `The lowest of ${same.length} ${field.many}.` : `Number ${rank} of ${same.length} ${field.many}.`); }
  }
  if (r.measure === 'pay') lines.push(`${n(c.n)} records show pay here.`);
  if (m.turnover) lines.push(`${n(c.part ?? 0)} people left, from an average of ${n(c.n)}.`, c.v > 1 ? ABOVE : '');
  const key = shown;
  answer(said, { kind: m.moves === 'Joined' ? 'in' : 'out', title: `${name}: ${fmt(c.v)}`, lines: [...lines, 'Looking for what is special about this group.'] });
  const filters = [a ? { field: r.rows, values: [a] } : null, b ? { field: r.cols, values: [b] } : null].filter(Boolean);
  const more = filters.length ? await special(filters).catch(() => []) : [];
  if (shown !== key) return;
  answer(said, { kind: m.moves === 'Joined' ? 'in' : 'out', title: `${name}: ${fmt(c.v)}`, lines: [...lines, ...(more.length ? ['What is different here:', more] : ['The people behind this number are much like everybody else in the report.'])], todo: filters.length ? 'Double-click the number, or press Enter twice, to look only at this group.' : 'Click a single group to compare it.', how: 'Written by fixed rules from the records, not by a language model.' });
}
box.addEventListener('click', (e) => { const t = e.target.closest('td[data-a]'); if (t) explain(t.dataset.a, t.dataset.b); });
function dig(t) { if (!t.dataset.a) return; r.filters = r.filters.filter((f) => f.field !== r.rows); r.filters.push({ field: r.rows, values: [t.dataset.a] }); const next = { department: 'unit', unit: 'job', family: 'job', job: 'age', reason: 'department', month: 'department' }[r.rows] ?? 'department'; r.rows = next; if (r.cols === next) r.cols = ''; run(); }
box.addEventListener('dblclick', (e) => { const t = e.target.closest('td[data-a]'); if (t && !t.classList.contains('few')) dig(t); });
box.addEventListener('keydown', (e) => { const t = e.target.closest('td[data-a]'); if (!t || e.key !== 'Enter') return; if (t.classList.contains('on') && !t.classList.contains('few')) dig(t); else explain(t.dataset.a, t.dataset.b); });

// ---- the choices
const opt = (v, t, on) => `<option value="${esc(v)}"${on ? ' selected' : ''}>${esc(t)}</option>`;
function controls() {
  const ok = fieldsFor(r.measure);
  $('#measure').innerHTML = Object.entries(MEASURES).map(([k, m]) => opt(k, m.label, k === r.measure)).join('');
  $('#rows').innerHTML = ok.map((f) => opt(f, FIELDS[f].label, f === r.rows)).join('');
  $('#cols').innerHTML = opt('', 'Nothing', !r.cols) + ok.filter((f) => f !== r.rows).map((f) => opt(f, FIELDS[f].label, f === r.cols)).join('');
  const moves = isMoves(r);
  const fixed = MEASURES[r.measure].turnover;
  $('#when').disabled = Boolean(fixed);
  $('#when').innerHTML = fixed ? opt('', 'Last 12 months', true) : moves ? Object.entries(PERIODS).map(([k, p]) => opt(k, p.label[0].toUpperCase() + p.label.slice(1), k === r.period)).join('') : Object.entries(DATES).reverse().map(([k, d]) => opt(k, d, k === r.date)).join('');
  $('#filter-field').innerHTML = opt('', 'Add a filter', true) + ok.map((f) => opt(f, FIELDS[f].label)).join('');
  $('#filter-value').hidden = true;
  $('#filters').innerHTML = r.filters.map((f, i) => `<button type="button" class="chip" data-x="${i}" title="Remove this filter">${FIELDS[f.field].label}: ${esc(list(f.values.map(showOf(f.field))))}<span class="sr">, remove this filter</span><span aria-hidden="true"> ×</span></button>`).join('');
}
for (const [id, key] of [['measure', 'measure'], ['rows', 'rows'], ['cols', 'cols']]) $(`#${id}`).addEventListener('change', (e) => { r[key] = e.target.value; clearTalk(); run(); });
$('#when').addEventListener('change', (e) => { if (isMoves(r)) r.period = e.target.value; else r.date = e.target.value; clearTalk(); run(); });
$('#swap').addEventListener('click', () => { if (!r.cols) return; [r.rows, r.cols] = [r.cols, r.rows]; run(); });
$('#filters').addEventListener('click', (e) => { const b = e.target.closest('[data-x]'); if (b) { r.filters.splice(Number(b.dataset.x), 1); run(); } });
$('#filter-field').addEventListener('change', async (e) => {
  const f = e.target.value;
  const v = $('#filter-value');
  if (!f) { v.hidden = true; return; }
  const from = tables(r)[0];
  await table(from, tell);
  const all = await query(`select ${FIELDS[f].sql} as k, count(*) as n from ${from} group by 1 having count(*) >= 10 order by 2 desc limit 700`);
  const show = showOf(f);
  const items = all.map((x) => [x.k ?? 'Not reported', show(x.k ?? 'Not reported')]);
  items.sort((a, b) => (FIELDS[f].order ? FIELDS[f].order.indexOf(a[0]) - FIELDS[f].order.indexOf(b[0]) : String(a[1]).localeCompare(String(b[1]))));
  v.innerHTML = opt('', 'Choose', true) + items.map(([k, t]) => opt(k, t)).join('');
  v.hidden = false;
  v.focus();
});
$('#filter-value').addEventListener('change', (e) => { const f = $('#filter-field').value; if (!e.target.value) return; const old = r.filters.find((x) => x.field === f); if (old) old.values = [...new Set([...old.values, e.target.value])]; else r.filters.push({ field: f, values: [e.target.value] }); run(); });

// ---- questions in plain English
const talk = $('#talk');
const clearTalk = () => { talk.innerHTML = ''; };
function listen(text) {
  const { report, said: guesses, back } = ask(text);
  if (back) {
    talk.innerHTML = `<div class="back"><p><b>${esc(back.ask)}</b></p><p class="note">${esc(back.why)}</p><div class="row">${back.choices.map((c, i) => `<button type="button" class="btn small" data-c="${i}">${esc(c.label)}</button>`).join('')}</div></div>`;
    $$('[data-c]', talk).forEach((b) => b.addEventListener('click', () => { r = answerWith(back.choices[Number(b.dataset.c)].change); talk.innerHTML = `<p class="note">Thank you. I show: ${esc(back.choices[Number(b.dataset.c)].label)}.</p>`; run(); }));
    return;
  }
  r = report;
  talk.innerHTML = guesses.length ? `<ul class="guesses">${guesses.map((x, i) => `<li>${esc(x.text)}${x.change ? ` <button type="button" class="link" data-g="${i}">${esc(x.change.label)}</button>` : ''}</li>`).join('')}</ul>` : '';
  $$('[data-g]', talk).forEach((b) => b.addEventListener('click', () => { Object.assign(r, structuredClone(guesses[Number(b.dataset.g)].change.patch)); b.closest('li').remove(); run(); }));
  run();
}
$('#ask').addEventListener('submit', (e) => { e.preventDefault(); listen($('#question').value); });
$('#examples').innerHTML = EXAMPLES.map((x) => `<button type="button" class="chip">${esc(x)}</button>`).join('');
$('#examples').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { $('#question').value = b.textContent; listen(b.textContent); } });

// ---- taking it with you
function texts() {
  const x = recipe(r);
  $('#as-workday').innerHTML = `<table class="folds"><tbody>${x.workday.map(([a, b]) => `<tr><th scope="row">${esc(a)}</th><td>${esc(b)}</td></tr>`).join('')}</tbody></table>`;
  $('#as-dax pre').textContent = x.dax;
  $('#as-sql pre').textContent = x.sql;
}
const tabs = $$('[role=tab]');
tabs.forEach((t, i) => { t.addEventListener('click', () => { tabs.forEach((o) => { const on = o === t; o.setAttribute('aria-selected', String(on)); o.tabIndex = on ? 0 : -1; $(`#${o.getAttribute('aria-controls')}`).hidden = !on; }); }); t.addEventListener('keydown', (e) => { const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (step) { const o = tabs[(i + step + tabs.length) % tabs.length]; o.focus(); o.click(); } }); });
$('#copy-recipe').addEventListener('click', (e) => { const on = tabs.find((t) => t.getAttribute('aria-selected') === 'true').dataset.kind; const x = recipe(r); copy(on === 'workday' ? x.workday.map((l) => l.join(': ')).join('\n') : x[on], e.currentTarget); });
$('#csv').addEventListener('click', () => {
  if (!g) return;
  const cell = (c) => (!c || !c.n ? 0 : c.hidden ? 'under 10' : MEASURES[r.measure].kind === 'pct' ? c.v.toFixed(4) : Math.round(c.v));
  const safe = (v) => { const t = String(v); return /[",\n]/.test(t) ? `"${t.replaceAll('"', '""')}"` : t; };
  const head = r.cols ? [FIELDS[r.rows].label, ...g.cols.map(g.showCol), 'All'] : [FIELDS[r.rows].label, MEASURES[r.measure].label];
  const body = g.rows.map((a) => (r.cols ? [g.showRow(a), ...g.cols.map((b) => cell(g.cells.get(`${a}|${b}`))), cell(g.rowSum.get(a))] : [g.showRow(a), cell(g.cells.get(`${a}|`))]));
  const text = [head, ...body, r.cols ? ['All', ...g.cols.map((b) => cell(g.colSum.get(b))), cell(g.all)] : ['All', cell(g.all)], [], [title(r)], [definition(r)], ['Source: Federal Workforce Data, U.S. Office of Personnel Management. Groups under 10 people are hidden.']].map((l) => l.map(safe).join(',')).join('\r\n');
  const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(new Blob([`\ufeff${text}`], { type: 'text/csv' })), download: `${title(r).toLowerCase().replace(/[^a-z0-9]+/g, '-')}.csv` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
});
onResize(() => g && paint());
controls();
const wish = new URLSearchParams(location.search).get('q');
if (wish) { $('#question').value = wish; listen(wish); } else { engine(tell).catch(() => {}); run(); }
