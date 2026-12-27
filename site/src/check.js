// Headcount check: any month since July 2011, any department, any unit. Every bar, row and point has an answer.
import CHECKS from '../public/data/checks.json';
import MONTHS from '../public/data/months.json';
import REASONS from '../public/data/reasons.json';
import UNITS from '../public/data/units.json';
import { bars, C, lines as chart, onResize, walk } from './lib/draw.js';
import { $, $$, answer, before, copy, esc, json, list, month, n, pct, people, short, sign, few } from './lib/say.js';

const COLOR = { stay: C.stay, in: C.in, out: C.out, move: C.move, miss: C.miss, small: '#8d86a3' };
const ORDER = ['joined', 'left', 'last_day', 'moved_in', 'moved_out', 'back', 'here', 'twice', 'missing', 'away', 'gone', 'untwice', 'small'];
const OPEN = ['missing', 'away', 'gone', 'untwice', 'back', 'here', 'twice'];
const at = Object.fromEntries(UNITS.cols.map((c, i) => [c, i]));
const label = (u) => (u.endsWith('~~') ? `${UNITS.names[u][0]} (${UNITS.names[u][1]})` : UNITS.names[u]?.[0] ?? u);
const dept = (u) => UNITS.names[u]?.[1];
const DECISION = { publish: ['ok', 'This number can go out'], note: ['note', 'This number can go out with a note'], hold: ['hold', 'Do not publish this number yet'] };
const NAMES = { adds_up: 'Do the records explain the change?', emptied: 'Did a unit suddenly empty?', records: 'Are all leaving records here?', twice: 'Is anybody counted twice?', codes: 'Are all unit codes known?', fields: 'Are the important fields filled in?' };
const AGENCY = { NV: 'Navy', AR: 'Army', AF: 'Air Force', DD: 'other defense', VA: 'Veterans Affairs', HS: 'Homeland Security', DJ: 'Justice', TR: 'Treasury', AG: 'Agriculture', HE: 'Health', IN: 'Interior', TD: 'Transportation', SZ: 'Social Security', CM: 'Commerce' };
const FIELD = { no_job: 'job', no_edu: 'education', no_tenure: 'type of tenure' };

const s = { m: '202609', d: '', u: '', step: null, rows: [], flows: [] };
const said = $('#said');
let steps = [];

const total = (m) => { const i = MONTHS.months.indexOf(m); return Object.fromEntries(['open', 'close', 'sent_joined', 'sent_left', ...ORDER.filter((k) => k !== 'small')].map((k) => [k, MONTHS[k][i] * (REASONS[k]?.sign ?? 1)])); };
function sum(rows) {
  const out = Object.fromEntries(['open', 'close', 'sent_joined', 'sent_left', ...ORDER].map((k) => [k, 0]));
  for (const r of rows) for (const k of Object.keys(out)) out[k] += r[at[k]] ?? 0;
  return out;
}
const chosen = () => (s.u ? s.rows.filter((r) => r[0] === s.u) : s.d ? s.rows.filter((r) => dept(r[0]) === s.d) : null);
const who = () => (s.u ? label(s.u) : s.d ? `the department ${s.d}` : 'the whole workforce');
const open = (r) => -OPEN.reduce((a, k) => a + (r[at[k]] ?? 0), 0);
const top = (k, count = 4) => (s.d ? s.rows.filter((r) => dept(r[0]) === s.d) : s.rows).filter((r) => r[at[k]] && !r[0].endsWith('~~')).sort((a, b) => Math.abs(b[at[k]]) - Math.abs(a[at[k]])).slice(0, count);

async function load() {
  const f = await json(`/data/unit/${s.m}.json`);
  [s.rows, s.flows] = [f.rows, f.flows];
  if (s.u && !s.rows.some((r) => r[0] === s.u)) s.u = '';
  show();
}

function show() {
  const v = chosen() ? sum(chosen()) : total(s.m);
  const whole = !chosen();
  // a unit can have fewer than ten people on one side. Then the file keeps the number back
  const kept = (k) => Boolean(s.u) && chosen()[0]?.[at[k]] === null;
  const start = kept('open') ? 'Fewer than 10' : n(v.open);
  steps = [{ key: 'open', label: `End of ${month(before(s.m))}`, v: v.open, few: kept('open'), level: true, color: C.ink }];
  for (const k of ORDER) {
    if (!v[k]) continue;
    if (whole && (k === 'moved_in' || k === 'moved_out')) continue;
    steps.push({ key: k, label: REASONS[k].name, v: v[k], color: COLOR[REASONS[k].color] });
  }
  const end = steps.reduce((a, x) => a + x.v, 0);
  steps.push({ key: 'close', label: `End of ${month(s.m)}`, v: end, few: kept('close'), level: true, color: C.ink });
  s.v = v;
  s.end = end;
  const mark = steps.findIndex((x) => x.key === s.step);
  s.pick = mark >= 0 ? mark : null;
  $('#title').textContent = s.u ? label(s.u) : s.d ? s.d : 'Everybody';
  $('#change').textContent = `${start} people at the end of ${month(before(s.m))}, ${kept('close') ? 'fewer than 10' : n(end)} at the end of ${month(s.m)}. ${kept('open') || kept('close') ? '' : end === v.open ? 'No change.' : `That is ${n(Math.abs(end - v.open))} ${end > v.open ? 'more' : 'fewer'}.`}`;
  draw();
  if (s.pick === null) summary(); else explain(s.pick);
  decision();
  table();
  moves();
  history();
  message();
  const hash = `#${s.m}${s.u ? `/${s.u}` : s.d ? `/${encodeURIComponent(s.d)}` : ''}`;
  if (location.hash !== hash) window.history.replaceState(null, '', hash);
}

function draw() {
  const low = walk($('#walk'), steps, { picked: s.pick, pick: (i) => { s.pick = i; s.step = steps[i].key; draw(); explain(i); }, fmt: (x) => (x.few ? 'under 10' : x.level ? n(x.v) : sign(x.v)) });
  $('#scale').textContent = low > 0 ? `The dark bars are cut on the left: the scale starts at ${n(Math.round(low / 100) * 100)}, so that the changes are visible.` : '';
}

function summary() {
  const { v } = s;
  const gone = -(v.missing + v.away + v.gone);
  const came = v.back + v.here;
  const net = gone - came - v.twice - v.untwice;
  const share = v.open ? Math.abs(net) / v.open : 0;
  if (Math.abs(net) < 10) { answer(said, { kind: 'in', title: 'Every person has a record', lines: [`The records explain the change of ${who()} in ${month(s.m)}.`], todo: 'Click a bar to read what it means.' }); return; }
  const parts = [v.missing ? `${n(-v.missing)} are missing here and come back soon` : '', v.gone ? `${n(-v.gone)} are gone without a record` : '', v.away ? `${n(-v.away)} come back within a year` : '', came ? `${n(came)} are here without a joining record` : '', v.twice ? `${n(v.twice)} are counted twice` : '', v.untwice ? `${n(-v.untwice)} were counted twice a month before` : ''].filter(Boolean);
  answer(said, {
    kind: 'miss', title: net > 0 ? `${people(net)} are gone without an explanation` : `${people(-net)} are here without an explanation`,
    lines: [`Records explain the rest of the change of ${who()}. This part is ${pct(share, share < 0.1 ? 1 : 0)} of the people at the start of the month.`, parts.map((x) => x[0].toUpperCase() + x.slice(1))],
    todo: 'Click a red bar to see which units it comes from.',
  });
}

function explain(i) {
  const x = steps[i];
  if (x.level) {
    const first = x.key === 'open';
    const b = MONTHS.best[MONTHS.months.indexOf(s.m)];
    answer(said, { kind: 'out', title: x.few ? `Fewer than 10 people at the ${first ? 'start' : 'end'}` : first ? `${people(x.v)} at the start` : `${people(x.v)} at the end`, lines: [first ? `This is everybody in the file of ${month(before(s.m))} for ${who()}.` : `This is the number in the file of ${month(s.m)} for ${who()}.`, !first && !chosen() && b !== x.v ? `My best estimate is ${n(b)}. It adds the people who were missing and came back within three months, and counts nobody twice.` : ''], todo: first ? '' : 'Before you use this number, look at the six checks below.' });
    return;
  }
  const r = REASONS[x.key];
  const rows = s.u ? [] : top(x.key);
  const share = Math.abs(x.v) / s.v.open;
  const places = rows.map((u) => `${label(u[0])}: ${n(Math.abs(u[at[x.key]]))}`);
  const flows = s.u ? s.flows.filter((f) => f[x.key === 'moved_in' ? 1 : 0] === s.u).slice(0, 4).map((f) => `${label(f[x.key === 'moved_in' ? 0 : 1])}: ${n(f[2])}`) : [];
  answer(said, {
    kind: r.color === 'small' ? 'out' : r.color, title: `${r.name}: ${n(Math.abs(x.v))}`,
    lines: [r.meaning, `That is ${pct(share, share < 0.1 ? 1 : 0)} of ${who()} at the start of the month.`, x.key.startsWith('moved') && flows.length ? (x.key === 'moved_in' ? 'They came from:' : 'They went to:') : places.length > 1 ? 'Most of them are in:' : '', x.key.startsWith('moved') && flows.length ? flows : places.length > 1 ? places : ''],
    todo: r.todo, how: r.setting ? `In Workday, this belongs to: ${r.setting}. ${r.setting_why}.` : '',
  });
}

// ---- the six checks
function found(f) {
  const names = (rows, k) => list(rows.slice(0, 3).map(k));
  if (f.check === 'adds_up') return `The records and the file differ by ${n(Math.abs(f.n))} people, ${pct(Math.abs(f.n) / total(s.m).open, 2)} of headcount.`;
  if (f.check === 'emptied') return `${n(f.n)} people are gone from ${f.detail.length === 1 ? 'one unit' : `${f.detail.length} units`}: ${names(f.detail, (r) => `${label(r[0])} (${n(r[2])} of ${n(r[1])})`)}.`;
  if (f.check === 'records') return `Very few leaving records: ${names(f.detail, (r) => `${AGENCY[r[0]]} ${few(r[2])} instead of about ${n(r[1])}`)}.`;
  if (f.check === 'twice') return `About ${n(f.n)} records repeat another record in every field: ${names(f.detail, (r) => `${label(r[0])} (${n(r[2])})`)}.`;
  if (f.check === 'codes') return `${n(f.n)} people sit in a unit code that the list does not have.`;
  return `${n(f.n)} people have no valid ${list(f.detail.map((x) => FIELD[x]))}.`;
}

function decision() {
  const hits = CHECKS.months[s.m] ?? [];
  const i = MONTHS.months.indexOf(s.m);
  const [cls, text] = DECISION[MONTHS.decision[i]];
  const box = $('#decision');
  box.className = `verdict v-${cls}`;
  box.innerHTML = `<h2>${esc(text)}</h2><p>${month(s.m)}, whole workforce. ${hits.length ? `${hits.length === 1 ? 'One of six checks' : `${['', '', 'Two', 'Three', 'Four', 'Five', 'Six'][hits.length]} of six checks`} found something.` : 'All six checks are fine.'}</p>`;
  $('#checks').innerHTML = Object.keys(NAMES).map((k) => {
    const f = hits.find((h) => h.check === k);
    return `<li><button type="button" data-check="${k}" aria-pressed="false"><span class="pill ${f ? f.level : 'ok'}">${f ? (f.level === 'hold' ? 'Stop' : 'Note') : 'Fine'}</span><span><b>${NAMES[k]}</b><br>${esc(f ? found(f) : 'Nothing found.')}</span></button></li>`;
  }).join('');
  $$('[data-check]').forEach((b) => b.addEventListener('click', () => rule(b.dataset.check)));
  rule(hits[0]?.check ?? 'adds_up');
  $('#note').textContent = note(hits, i);
}

function rule(k) {
  $$('[data-check]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.check === k)));
  const r = CHECKS.rules[k];
  const f = (CHECKS.months[s.m] ?? []).find((h) => h.check === k);
  answer($('#rule'), { kind: f ? (f.level === 'hold' ? 'miss' : 'move') : 'in', title: r.ask, lines: [f ? found(f) : `Nothing found in ${month(s.m)}.`, r.rule, r.why], todo: f ? r.do : 'Nothing to do.' });
}

function note(hits, i) {
  const [m, close, best] = [month(s.m), MONTHS.close[i], MONTHS.best[i]];
  const lead = `Headcount at the end of ${m}: ${n(close)}.`;
  if (!hits.length) return `${lead} All six checks are fine.`;
  const has = (k) => hits.find((h) => h.check === k);
  const out = [MONTHS.decision[i] === 'hold' ? `Not for publication yet. ${lead}` : lead];
  if (has('adds_up')) out.push(`Joining and leaving records do not explain ${n(Math.abs(has('adds_up').n))} of the change.`);
  if (has('emptied')) out.push(`Files of ${has('emptied').detail.length === 1 ? 'one unit' : `${has('emptied').detail.length} units`} seem to be incomplete, first of all ${label(has('emptied').detail[0][0])}.`);
  if (has('twice')) out.push(`About ${n(has('twice').n)} records are repeated and should be counted once.`);
  if (has('records')) out.push(`Leaving records of ${list(has('records').detail.map((r) => AGENCY[r[0]]))} are incomplete, so turnover is not shown for them.`);
  if (has('codes')) out.push(`${n(has('codes').n)} people are in a unit code that is not on the list yet.`);
  if (has('fields')) out.push(`The ${list(has('fields').detail.map((x) => FIELD[x]))} is not valid for ${n(has('fields').n)} people, because a code list changed or a file came without it.`);
  if (best !== close) out.push(`Best estimate today: ${n(best)}.`);
  return out.join(' ');
}

// ---- units and moves
function table() {
  const rows = s.rows.filter((r) => !r[0].endsWith('~~') && (!s.d || dept(r[0]) === s.d)).map((r) => ({ r, gap: open(r) })).filter((x) => Math.abs(x.gap) >= 10).sort((a, b) => Math.abs(b.gap) - Math.abs(a.gap)).slice(0, 14);
  $('#units-title').textContent = s.d ? `Units of ${s.d} with the most open questions` : 'Units with the most open questions';
  $('#units').innerHTML = rows.length ? `<thead><tr><th scope="col">Unit</th><th scope="col" class="r">People at the start</th><th scope="col" class="r">Not explained</th><th scope="col" class="r">Share</th></tr></thead><tbody>${rows.map(({ r, gap }) => `<tr tabindex="0" data-u="${esc(r[0])}" aria-selected="${r[0] === s.u}"><td>${esc(label(r[0]))}<br><small>${esc(dept(r[0]))}</small></td><td class="r" data-h="People at the start">${r[1] === null ? 'under 10' : n(r[1])}</td><td class="r" data-h="Not explained">${gap > 0 ? `${n(gap)} gone` : `${n(-gap)} extra`}</td><td class="r" data-h="Share">${r[1] ? pct(Math.abs(gap) / r[1], 1) : ''}</td></tr>`).join('')}</tbody>` : '<tbody><tr><td>No unit has ten or more people without an explanation in this month.</td></tr></tbody>';
}
function choose(u) { s.u = s.u === u ? '' : u; if (s.u) { s.d = ''; } s.step = null; sync(); show(); $('#title').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
$('#units').addEventListener('click', (e) => { const r = e.target.closest('[data-u]'); if (r) choose(r.dataset.u); });
$('#units').addEventListener('keydown', (e) => { const r = e.target.closest('[data-u]'); if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); choose(r.dataset.u); } });

let flow = null;
function moves() {
  const f = s.flows.filter(([a, b]) => (s.u ? a === s.u || b === s.u : s.d ? dept(a) === s.d || dept(b) === s.d : true)).slice(0, 10);
  const all = MONTHS.moved_in[MONTHS.months.indexOf(s.m)];
  $('#moves-text').textContent = f.length ? `${people(all)} changed unit in ${month(s.m)}. This does not change the total, but it can empty one unit and fill another. Only moves of ten people or more are listed.` : `No group of ten or more people changed unit here in ${month(s.m)}.`;
  const box = $('#moves');
  if (!f.length) { box.innerHTML = ''; box.className = ''; $('#moves-said').textContent = ''; return; }
  const items = f.map(([a, b, v]) => ({ label: `${label(a)} to ${label(b)}`, v, a, b }));
  const say = (d) => { const r = s.rows.find((x) => x[0] === d.a); const share = r?.[1] ? d.v / r[1] : 0; return `${people(d.v)} went from ${label(d.a)} to ${label(d.b)}.${share ? ` That is ${pct(share)} of the unit they left.` : ''} ${share > 0.5 ? 'A whole unit got a new name or a new place. Show both units in one line, so that nobody reads it as people leaving.' : 'A normal move between units.'}`; };
  flow = 0;
  const paint = () => { bars(box, items, { picked: flow, fmt: n, color: C.move, labelShare: 0.56, labelMax: 640, pick: (i) => { flow = i; paint(); } }); $('#moves-said').textContent = say(items[flow]); };
  paint();
  moves.again = paint;
}

// ---- all months
function history() {
  const share = MONTHS.gap.map((g, i) => g / MONTHS.open[i]);
  const color = { note: C.move, hold: C.miss };
  const marks = MONTHS.decision.map((d, i) => ({ i, v: share[i], color: color[d] })).filter((m) => m.color);
  const here = MONTHS.months.indexOf(s.m);
  chart($('#history'), MONTHS.months, [{ v: share, color: C.out, thin: true }], { height: 280, name: 'Difference between the file and its records, as a share of headcount, for every month since July 2011', picked: here, marks, fmt: (v) => pct(v, 0).replace('-', '−'), xLabel: short, pick: (i) => { s.m = MONTHS.months[i]; s.step = null; sync(); load(); }, tip: (i) => `<b>${month(MONTHS.months[i])}</b><br>${sign(MONTHS.gap[i])} people, ${pct(share[i], 2).replace('-', '−')}<br>${DECISION[MONTHS.decision[i]][1]}` });
  $('#history-said').textContent = `${month(s.m)}: the file has ${n(Math.abs(MONTHS.gap[here]))} ${MONTHS.gap[here] > 0 ? 'more' : 'fewer'} people than the records explain, ${pct(Math.abs(share[here]), 2)} of headcount. ${Math.abs(share[here]) <= 0.005 ? 'This is within the normal range of half a percent.' : `Only ${CHECKS.numbers.months - CHECKS.numbers.within} of ${CHECKS.numbers.months} months are outside the normal range of half a percent.`}`;
}

// ---- the question to the unit
function message() {
  const { v } = s;
  const m = month(s.m);
  const gone = -(v.missing + v.away + v.gone);
  const box = $('#message');
  const to = s.u ? label(s.u) : s.d ? s.d : 'the units in the table';
  if (gone < 10) { box.textContent = `Hello,\n\nthe ${m} headcount of ${to} is closed. Every change has a record, so there is nothing to check on your side.\n\nThank you for sending the records on time. It made this month easy.`; return; }
  box.textContent = `Subject: ${m} headcount, ${n(gone)} people without a leaving record\n\nHello,\n\nbefore we publish the ${m} headcount, I would like to be sure that ${to} ${s.u || s.d ? 'is' : 'are'} shown correctly. ${n(gone)} people were in the file of ${month(before(s.m))} and are not in the new one, and we have no leaving record for them. That is ${pct(gone / v.open, 1)} of the people at the start of the month, so your number would look lower than it probably is.\n\nCould you tell me which of these it is?\n1. The ${m} file was not complete.\n2. These people left, and the leaving records are on their way.\n3. They moved to another unit or another code.\n\nThe list is in the shared folder of the reporting team, and only you and I can open it. Please do not send names by email.\n\nIf I do not hear from you before the closing day, I will publish the number with a note, and correct it when your answer arrives.\n\nThank you,`;
}
$('#copy-note').addEventListener('click', (e) => copy($('#note').textContent, e.currentTarget));
$('#copy-message').addEventListener('click', (e) => copy($('#message').textContent, e.currentTarget));

// ---- choices
const [mSel, dSel, uIn] = [$('#month'), $('#dept'), $('#unit')];
mSel.innerHTML = [...MONTHS.months].reverse().map((m) => { const d = MONTHS.decision[MONTHS.months.indexOf(m)]; return `<option value="${m}">${month(m)}${d === 'publish' ? '' : d === 'note' ? ', needs a note' : ', stopped'}</option>`; }).join('');
const depts = [...new Set(Object.values(UNITS.names).map((x) => x[1]))].sort();
dSel.innerHTML = `<option value="">All departments</option>${depts.map((d) => `<option>${esc(d)}</option>`).join('')}`;
const byName = new Map(Object.keys(UNITS.names).filter((u) => !u.endsWith('~~')).map((u) => [`${label(u)}, ${dept(u)}`, u]));
$('#unit-list').innerHTML = [...byName.keys()].sort().map((x) => `<option value="${esc(x)}"></option>`).join('');
function sync() { mSel.value = s.m; dSel.value = s.d; uIn.value = s.u ? `${label(s.u)}, ${dept(s.u)}` : ''; $('#clear').hidden = !(s.u || s.d); }
mSel.addEventListener('change', () => { s.m = mSel.value; s.step = null; load(); });
dSel.addEventListener('change', () => { [s.d, s.u, s.step] = [dSel.value, '', null]; sync(); show(); });
uIn.addEventListener('change', () => { const u = byName.get(uIn.value); if (!u && uIn.value) return; [s.u, s.d, s.step] = [u ?? '', '', null]; sync(); if (s.u && !s.rows.some((r) => r[0] === s.u)) { answer(said, { kind: 'out', title: 'This unit has no people in this month', lines: [`${label(s.u)} does not exist in the file of ${month(s.m)}. Choose another month.`] }); return; } show(); });
$('#clear').addEventListener('click', () => { [s.u, s.d, s.step] = ['', '', null]; sync(); show(); });
$$('[data-go]').forEach((b) => b.addEventListener('click', () => { const i = MONTHS.months.indexOf(s.m) + Number(b.dataset.go); if (!MONTHS.months[i]) return; s.m = MONTHS.months[i]; s.step = null; sync(); load(); }));
$$('[data-jump]').forEach((b) => b.addEventListener('click', () => { [s.m, s.u, s.d, s.step] = [b.dataset.jump, '', '', null]; sync(); load(); $('#title').scrollIntoView({ block: 'center', behavior: 'smooth' }); }));
function fromHash() { const [m, x] = decodeURIComponent(location.hash.slice(1)).split('/'); if (MONTHS.months.includes(m)) s.m = m; if (x && UNITS.names[x]) [s.u, s.d] = [x, '']; else if (depts.includes(x)) [s.d, s.u] = [x, '']; }
addEventListener('hashchange', () => { fromHash(); sync(); load(); });
onResize(() => { draw(); history(); moves.again?.(); });
fromHash();
sync();
load().catch(() => { answer(said, { kind: 'miss', title: 'The file of this month did not load', lines: ['Check the connection and choose the month again.'] }); });
