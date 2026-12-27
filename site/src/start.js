// The first page: 30,232 people who were in one report and not in the next, sorted by reason.
import REASONS from '../public/data/reasons.json';
import FOUND from '../public/data/findings.json';
import CHANGES from '../public/data/changes.json';
import START from '../public/data/start.json';
import { bars, C, onResize } from './lib/draw.js';
import { $, $$, answer, before, calm, few, month, n, pct, people, short } from './lib/say.js';

const box = $('#crowd');
const canvas = $('canvas', box);
const said = $('#said');
const COLOR = { left: C.out, last_day: '#8b78d2', missing: C.miss, gone: '#8f1238' };
const names = Object.keys(COLOR);
const total = START.total.slice(0, 4);
const all = total.reduce((a, b) => a + b, 0);
const [now, last] = [month(START.month), month(before(START.month))];
const next = month(START.month === '202609' ? '202610' : START.month);
let picked = null;
let plan = null;
let moving = 0;

/** Four blocks side by side. The width of a block follows its number of people, so equal area means equal people. */
function layout() {
  const w = box.clientWidth;
  const small = w < 720;
  const each = small ? 10 : 1;
  const cell = small ? { w: 7, h: 9 } : { w: 4, h: 5 }; // whole pixels keep the small cards sharp
  const gap = small ? 0 : 22;
  const counts = total.map((v) => Math.round(v / each));
  const blocks = [];
  if (small) {
    let y = 0;
    const per = Math.floor(w / cell.w);
    counts.forEach((c) => { const rows = Math.ceil(c / per); blocks.push({ x: 0, y: y + 58, per, n: c, w, h: rows * cell.h, top: y }); y += rows * cell.h + 82; });
    return { w, h: y, cell, blocks, each, small };
  }
  const room = Math.floor((w - gap * 3) / cell.w);
  const sum = counts.reduce((a, b) => a + b, 0);
  const rows = Math.ceil(sum / (room - 4)) + 1;
  let x = 0;
  counts.forEach((c) => { const per = Math.ceil(c / rows); blocks.push({ x, y: 74, per, n: c, w: per * cell.w, h: rows * cell.h, top: 0 }); x += per * cell.w + gap; });
  return { w, h: 74 + rows * cell.h, cell, blocks, each, small };
}

function spots(p) {
  const out = new Float32Array(p.blocks.reduce((a, b) => a + b.n, 0) * 2);
  let i = 0;
  for (const b of p.blocks) for (let k = 0; k < b.n; k++) { out[i++] = b.x + (k % b.per) * p.cell.w; out[i++] = b.y + Math.floor(k / b.per) * p.cell.h; }
  return out;
}

/** One badge: a small card with a coloured band. */
function draw(p, pos, share = 1) {
  const g = canvas.getContext('2d');
  const r = Math.min(2, devicePixelRatio || 1);
  if (canvas.width !== Math.round(p.w * r) || canvas.height !== Math.round(p.h * r)) { canvas.width = Math.round(p.w * r); canvas.height = Math.round(p.h * r); canvas.style.height = `${p.h}px`; }
  g.setTransform(r, 0, 0, r, 0, 0);
  g.clearRect(0, 0, p.w, p.h);
  const [bw, bh] = [p.cell.w - (p.small ? 2 : 1), p.cell.h - (p.small ? 2 : 1)];
  const band = p.small ? 3 : 2;
  let i = 0;
  p.blocks.forEach((b, k) => {
    const faded = picked !== null && picked !== names[k];
    g.fillStyle = faded ? '#fff6ee' : '#ffffff';
    for (let j = i; j < i + b.n; j++) g.fillRect(pos[j * 2], pos[j * 2 + 1], bw, bh);
    g.fillStyle = share < 0.999 && share < 0.35 ? '#a796b6' : faded ? '#e2b893' : COLOR[names[k]];
    for (let j = i; j < i + b.n; j++) g.fillRect(pos[j * 2], pos[j * 2 + 1], bw, band);
    i += b.n;
  });
}

function sort() {
  const to = spots(plan);
  if (calm()) { draw(plan, to); return; }
  // Everybody starts mixed, exactly as in the file, and then walks to the block of the reason.
  const count = to.length / 2;
  const order = new Uint32Array(count).map((_, i) => i);
  for (let i = count - 1; i > 0; i--) { const j = Math.floor(((i * 7919 + 104729) % 2147483647) / 2147483647 * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
  const from = new Float32Array(to.length);
  for (let i = 0; i < count; i++) { from[i * 2] = to[order[i] * 2]; from[i * 2 + 1] = to[order[i] * 2 + 1]; }
  const pos = new Float32Array(to.length);
  const begin = performance.now() + 500;
  const step = (t) => {
    const s = Math.min(1, Math.max(0, (t - begin) / 1500));
    const e = s < 0.5 ? 4 * s ** 3 : 1 - (-2 * s + 2) ** 3 / 2;
    for (let i = 0; i < to.length; i++) pos[i] = from[i] + (to[i] - from[i]) * e;
    draw(plan, pos, e);
    moving = s < 1 ? requestAnimationFrame(step) : 0;
  };
  cancelAnimationFrame(moving);
  moving = requestAnimationFrame(step);
}

function place() {
  $$('button', box).forEach((b, k) => { const p = plan.blocks[k]; Object.assign(b.style, { left: `${p.x}px`, top: `${p.top}px`, width: `${Math.max(p.w, plan.small ? p.w : 120)}px`, height: `${p.y - p.top + p.h}px` }); });
  $('.scale').textContent = plan.each === 1 ? 'One badge is one person.' : 'One badge stands for ten people.';
}

const TELL = {
  left: () => [`${people(total[0])} left in ${now}, and a leaving record says so.`, 'This is how it should be: one person less, one record that explains it.'],
  last_day: () => [`${people(total[1])} had their last day on the last day of ${last}.`, `Their leaving record belongs to ${last}, but they were still in that month's file. A report that only compares two files counts them one month late.`],
  missing: () => [`${people(total[2])} are not in the ${now} file, have no leaving record, and are back in ${next}.`, 'They were most likely employees all along. The Army and other defense offices sent an incomplete file, and the publisher confirms that about 10,000 Army records are missing.'],
  gone: () => [`${people(total[3])} are gone, and no record says why.`, `The Army sent fewer than 10 leaving records for the whole month. About 1,900 is normal. So most of these people may have left, but nobody can prove it from the data yet.`],
};
const TODO = {
  left: 'Nothing to do. Publish this part.',
  last_day: 'Write one sentence under the report: people who leave on the last day of the month still count in that month.',
  missing: 'Ask for the missing file before anybody quotes the headcount. Until then, add these people back in the best estimate.',
  gone: 'Send the list to the units, by unit, and ask for the leaving records. Do not publish turnover for them.',
};

function pick(k) {
  picked = picked === k ? null : k;
  $$('button', box).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.k === picked)));
  if (!moving) draw(plan, spots(plan));
  if (picked === null) { hello(); return; }
  const i = names.indexOf(k);
  const by = Object.entries(START.departments).map(([d, v]) => [d, v[i]]).filter(([, v]) => v).sort((a, b) => b[1] - a[1]).slice(0, 4);
  answer(said, { kind: { left: 'out', last_day: 'out' }[k] ?? 'miss', title: REASONS[k].name, lines: [...TELL[k](), `That is ${pct(total[i] / all)} of everybody who disappeared. Most of them: ${by.map(([d, v]) => `${d} ${n(v)}`).join(', ')}.`], todo: TODO[k], how: 'Found by following every record from one month to the next, without a name or an employee number.' });
}

function hello() {
  answer(said, { kind: 'miss', title: `Only ${pct((total[0] + total[1]) / all)} have a leaving record`, lines: [`${n(all)} people were in the ${last} report and not in the ${now} report. ${n(total[0] + total[1])} of them left, and a record says so.`, `The other ${n(total[2] + total[3])} are the reason why the usual sum is wrong by 15,624.`], todo: 'Click a group to read who they are and what to do.' });
}

plan = layout();
place();
hello();
sort();
$$('button', box).forEach((b) => b.addEventListener('click', () => pick(b.dataset.k)));
onResize(() => { plan = layout(); place(); draw(plan, spots(plan)); });

// The four findings. Each opens with a small chart, and each bar says what it means.
const usual = { AR: 1862 };
const CHARTS = [
  { items: () => FOUND.twice.units.flatMap(([u, extra, [may, june, july]]) => [{ label: `${u}, May`, v: may, u, extra, june: false }, { label: `${u}, June`, v: june, u, extra, june: true, color: C.miss }, { label: `${u}, July`, v: july, u, extra, june: false }]),
    say: (d) => (d.june ? `${d.u}: ${n(d.v)} records in June. ${n(d.extra)} of them repeat another record in all ${FOUND.fields} fields.` : `${d.u}: ${people(d.v)}. This is the normal size of the unit.`) },
  { items: () => FOUND.left.AR.map(([ym, v]) => ({ label: short(ym), v: v ?? 0, kept: v, ym, color: v < 0.3 * usual.AR ? C.miss : C.stay })),
    say: (d) => (d.v < 0.3 * usual.AR ? `${month(d.ym)}: ${few(d.kept)} leaving records for the Army. That is ${pct(Math.max(d.v, 9) / usual.AR)} of a usual month.` : `${month(d.ym)}: ${n(d.v)} leaving records for the Army.${d.ym === '202509' ? ' Many people had agreed to leave on 30 September 2025.' : ''}`) },
  { items: () => Object.entries(FOUND.tenure).flatMap(([ym, t]) => [{ label: `${short(ym)}, code 3`, v: t.three, ym, old: true, color: C.stay }, { label: `${short(ym)}, not valid`, v: t.invalid, ym, color: C.miss }]),
    say: (d) => (d.old ? `${month(d.ym)}: ${people(d.v)} with code 3, for limited appointments.` : `${month(d.ym)}: ${people(d.v)} marked as not valid.${d.v > 60000 ? ' Almost exactly the number that had code 3 before.' : ''}`) },
  { items: () => CHANGES.accessions.flatMap(([ym, a, b, v]) => [{ label: `${short(ym)}, first number`, v: a, a, b, ym, v0: v, color: C.stay }, { label: `${short(ym)}, today`, v: b, a, b, ym, v0: v, now: true, color: C.in }]),
    say: (d) => `${month(d.ym)}: ${n(d.a)} people joined on the first day of publication, ${n(d.b)} in version ${d.v0}. That is ${pct(1 - d.b / d.a)} fewer.` },
];
const drawn = CHARTS.map(() => null);
function open(i) {
  const c = CHARTS[i];
  const host = $(`#find${i} .mini`);
  const items = c.items();
  const paint = () => bars($('.mini-chart', host), items, { picked: drawn[i], fmt: (v, d) => (d.kept === null ? 'under 10' : n(v)), labelShare: 0.44, pick: (k) => { drawn[i] = k; $('.mini-said', host).textContent = c.say(items[k]); paint(); } });
  if (drawn[i] === null) { drawn[i] = i === 1 ? items.length - 3 : i === 3 ? 4 : 1; $('.mini-said', host).textContent = c.say(items[drawn[i]]); }
  paint();
}
$$('[data-find]').forEach((b, i) => b.addEventListener('click', () => { const on = b.getAttribute('aria-expanded') === 'true'; b.setAttribute('aria-expanded', String(!on)); $(`#find${i}`).hidden = on; if (!on) open(i); }));
onResize(() => $$('[data-find][aria-expanded="true"]').forEach((b) => open(Number(b.getAttribute('aria-controls').slice(4)))));
