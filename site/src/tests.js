// Tests before release. They run against the real records in the browser, and a fault can be added on purpose.
import CHECKS from '../public/data/checks.json';
import OFFICIAL from '../public/data/official.json';
import { ask } from './lib/ask.js';
import { query, table } from './lib/engine.js';
import { AGE, EDUCATION, fresh, grid, SERVICE, sql } from './lib/model.js';
import { $, $$, answer, esc, json, keep, n, one, pct } from './lib/say.js';

const FAULTS = {
  none: ['No fault', 'select * from people_202610', 'The records as they were published.'],
  missing: ['The file of the tax office did not arrive', `select * from people_202610 where u <> 'TR93'`, 'About 71,000 people are missing.'],
  twice: ['One file was loaded twice', `select * from people_202610 union all select * from people_202610 where u = 'HSBC'`, 'Everybody at the airport security agency is counted twice.'],
  codes: ['The code list for age changed', `select * replace (case when age = '65 and over' then '65+' else age end as age) from people_202610`, 'One age group has a new name that the report does not know.'],
  monthly: ['Pay arrived as monthly amounts', `select * replace (cast(round(pay / 12) as smallint) as pay) from people_202610`, 'Every salary is divided by twelve.'],
  open: ['Somebody switched off the rule for small groups', 'select * from people_202610', 'Small groups are visible in every report.'],
};
// changes that were checked and explained before. The number must still be the explained one.
const KNOWN = { DD16: [13600, 'the schools of the Defense Department, whose September file was incomplete'] };
let fault = 'none';
const run1 = async (r, off = false) => { const g = grid(r, await query(sql(r).replaceAll('people_202610', 'tested'))); if (off) for (const c of g.cells.values()) delete c.hidden; return g; };
const small = () => fault === 'open';
const sum = (g) => [...g.cells.values()].reduce((a, c) => a + (c.v ?? 0), 0);
const compare = async (field, list) => {
  const g = await run1({ ...fresh(), rows: field });
  const mine = (k) => (k === 'Defense, all four' ? ['Navy', 'Army', 'Air Force', 'Other defense'].reduce((a, d) => a + (g.cells.get(`${d}|`)?.n ?? 0), 0) : g.cells.get(`${k}|`)?.n ?? 0);
  const wrong = Object.entries(list).filter(([k, v]) => mine(k) !== v);
  return { ok: wrong.length === 0, want: `${Object.keys(list).length} numbers equal to the publisher's`, got: wrong.length ? `${wrong.length} different, first ${wrong[0][0]}: ${n(mine(wrong[0][0]))} instead of ${n(wrong[0][1])}` : 'All equal' };
};
const TESTS = [
  { id: 'T01', area: 'Numbers', t: 'The total is the number that the publisher shows', why: 'If the total is wrong, nothing else matters.', if: 'Stop the release. Look at the list of files that arrived.', run: async () => { const [x] = await query('select count(*) as n from tested'); return { ok: x.n === OFFICIAL.total, want: n(OFFICIAL.total), got: n(x.n) }; } },
  { id: 'T02', area: 'Numbers', t: 'Every department has the right number', why: 'Two mistakes can cancel each other in the total. They rarely do so in every department.', if: 'Open the headcount check for the department that differs.', run: () => compare('department', OFFICIAL.department) },
  { id: 'T03', area: 'Numbers', t: 'Every age group has the right number', why: 'It proves that the field is read correctly, not only that people are counted.', if: 'Compare the code list of this month with last month.', run: () => compare('age', OFFICIAL.age) },
  { id: 'T04', area: 'Numbers', t: 'Every level of education has the right number', why: 'The same test for a second field.', if: 'Compare the code list of this month with last month.', run: () => compare('education', OFFICIAL.education) },
  { id: 'T05', area: 'Numbers', t: 'Rows and columns of a table add up to the total', why: 'Readers check this with a pocket calculator, and they are right to do so.', if: 'A filter works on the cells and not on the total, or the other way round.', run: async () => { const g = await run1({ ...fresh(), rows: 'department', cols: 'role' }); const all = g.all.v; return { ok: sum(g) === all && [...g.rowSum.values()].reduce((a, c) => a + c.v, 0) === all, want: n(all), got: n(sum(g)) }; } },
  { id: 'T06', area: 'Numbers', t: 'A filter gives the same number as the row without the filter', why: 'Navy as a filter and Navy as a row must agree.', if: 'The filter uses another field than the row.', run: async () => { const a = (await run1({ ...fresh(), rows: 'department' })).cells.get('Navy|').v; const b = (await run1({ ...fresh(), rows: 'unit', filters: [{ field: 'department', values: ['Navy'] }] })).all.v; return { ok: a === b, want: n(a), got: n(b) }; } },
  { id: 'T07', area: 'Quality', t: 'No unit changed by a fifth since last month', why: 'A missing file or a file that was loaded twice shows up here first.', if: 'Ask the unit before anybody sees the report.', run: async () => { const x = await query(`with a as (select u, count(*) as n from people_202609 group by 1), b as (select u, count(*) as n from tested group by 1) select a.u, a.n as before, coalesce(b.n, 0) as now from a left join b using (u) where a.n >= 10000 and abs(coalesce(b.n, 0) - a.n) >= 0.2 * a.n order by a.n desc`); const open = x.filter((r) => !KNOWN[r.u] || Math.abs(KNOWN[r.u][0] - r.now) > 0.02 * r.now); return { ok: open.length === 0, want: 'No unit with 10,000 people or more, except known cases', got: open.length ? `${open.length === 1 ? 'One unit' : `${open.length} units`}, first from ${n(open[0].before)} to ${n(open[0].now)}` : x.length ? `One known case: ${KNOWN[x[0].u][1]}` : 'None' }; } },
  { id: 'T08', area: 'Quality', t: 'Every value is on the code list', why: 'A new code drops people out of a chart without any warning.', if: 'Add the new code to the list and map it to the old one.', run: async () => { const x = await query(`select age as k, count(*) as n from tested group by 1 union all select service, count(*) from tested group by 1 union all select edu, count(*) from tested group by 1`); const bad = x.filter((r) => ![...AGE, ...SERVICE, ...EDUCATION].includes(r.k)); return { ok: !bad.length, want: 'No unknown value', got: bad.length ? `"${bad[0].k}" for ${n(bad[0].n)} people` : 'None' }; } },
  { id: 'T09', area: 'Quality', t: 'Average pay is within 3% of last month', why: 'A jump is almost never real. It is a new unit, a new currency or a missing group.', if: 'Do not publish pay. Ask payroll what changed.', run: async () => { const [x] = await query('select (select avg(pay) from tested) as a, (select avg(pay) from people_202609) as b'); return { ok: Math.abs(x.a / x.b - 1) <= 0.03, want: `About $${n(x.b * 1000)}`, got: `$${n(x.a * 1000)}` }; } },
  { id: 'T10', area: 'Privacy', t: 'No group with fewer than ten people is visible', why: 'Colleagues could recognise a person in a small group.', if: 'Stop the release at once and tell the privacy office.', run: async () => { let seen = 0; for (const r of [{ rows: 'state', cols: 'age', filters: [{ field: 'department', values: ['Education'] }] }, { rows: 'job', cols: 'role', filters: [{ field: 'department', values: ['Small Business'] }] }, { rows: 'unit', cols: 'education', filters: [] }]) { const g = await run1({ ...fresh(), ...r }, small()); seen += [...g.cells.values()].filter((c) => c.n > 0 && c.n < 10 && !c.hidden).length; } return { ok: seen === 0, want: '0 visible', got: `${n(seen)} visible` }; } },
  { id: 'T11', area: 'Privacy', t: 'No hidden number can be worked out from a total', why: 'If only one number in a line is hidden, everybody can calculate it.', if: 'The rule must hide the next smallest group as well.', run: async () => { const g = await run1({ ...fresh(), rows: 'state', cols: 'role', filters: [{ field: 'department', values: ['Education'] }] }, small()); let bad = 0; for (const a of g.rows) { const line = g.cols.map((b) => g.cells.get(`${a}|${b}`)).filter((c) => c && c.n); if (line.length > 1 && line.filter((c) => (small() ? c.n < 10 : c.hidden)).length === 1) bad += 1; } return { ok: bad === 0, want: '0 lines', got: `${n(bad)} lines` }; } },
  { id: 'T12', area: 'Questions', t: 'A question about one person is refused', why: 'The report builder must never lead to a single employee.', if: 'Correct the list of words that mean a person.', run: async () => { const texts = ['Who earns the most?', 'names of all nurses', 'employee number of the director']; const bad = texts.filter((t) => ask(t).report); return { ok: !bad.length, want: '3 of 3 refused', got: `${3 - bad.length} of 3 refused` }; } },
  { id: 'T13', area: 'Questions', t: 'A question with two meanings is answered with a question', why: 'A quick answer to the wrong question costs more than one question back.', if: 'Add the case to the list of unclear questions.', run: async () => { const texts = ['turnover by reason', 'how many people left in 2025', 'hello']; const good = texts.filter((t) => ask(t).back); return { ok: good.length === 3, want: '3 of 3 ask back', got: `${good.length} of 3 ask back` }; } },
  { id: 'T14', area: 'Questions', t: 'The same question gives the same report', why: 'Two colleagues must get the same number.', if: 'Look for a rule that depends on the date or on chance.', run: async () => { const q = 'average pay of nurses by state'; const [a, b] = [JSON.stringify(ask(q)), JSON.stringify(ask(` ${q.toUpperCase()} `))]; return { ok: a === b, want: 'Two equal reports', got: a === b ? 'Two equal reports' : 'Different reports' }; } },
  { id: 'T15', area: 'Balance', t: 'The headcount walk of September closes for every unit', why: 'Start plus all reasons must give the end, to the person.', if: 'Do not publish. A reason is missing or counted twice.', run: async () => { const [u, f] = await Promise.all([json('/data/units.json'), json('/data/unit/202609.json')]); const bad = f.rows.filter((r) => r[1] !== null && r[2] !== null && r[1] + r.slice(5).reduce((a, x) => a + x, 0) !== r[2]).length; return { ok: bad === 0, want: '0 units open', got: `${n(bad)} of ${n(f.rows.length)} units open${u ? '' : ''}` }; } },
  { id: 'T16', area: 'Balance', t: 'The wrong file of June 2026 is stopped', why: 'On its first day this file missed about 83,000 people. A check that lets it pass is worth nothing.', if: 'The limits are too wide.', run: async () => { const x = CHECKS.first.find((r) => r.month === '202606'); return { ok: x.decision === 'hold', want: 'Stopped', got: x.decision === 'hold' ? 'Stopped' : 'Let through' }; } },
  { id: 'T17', area: 'Speed', t: 'A report about two million people takes less than three seconds', why: 'People stop using a slow report and build their own.', if: 'Look at the size of the file and the number of columns that are read.', run: async () => { const a = performance.now(); await run1({ ...fresh(), rows: 'job', cols: 'age' }); const s = (performance.now() - a) / 1000; return { ok: s < 3, want: 'Under 3 seconds', got: `${one(s)} seconds` }; } },
];
const BY_HAND = [
  ['H01', 'Go through the whole page with the keyboard only', 'Every button and every row can be reached, and you always see where you are.'],
  ['H02', 'Open the report on a phone', 'Nothing is cut off, and no text is smaller than on the rest of the page.'],
  ['H03', 'Ask somebody who has never seen it: how many people left last month?', 'They find the answer within two minutes, without help.'],
  ['H04', 'Read the note under the number to a person outside the team', 'They can say in their own words what is missing.'],
];
const results = new Map();
let pick = null;
const hand = keep.get('hand', {});

function draw() {
  $('#tests').innerHTML = `<thead><tr><th scope="col">No.</th><th scope="col">Test</th><th scope="col">Expected</th><th scope="col">Found</th><th scope="col">Result</th></tr></thead><tbody>${TESTS.map((t) => { const r = results.get(t.id); return `<tr tabindex="0" data-t="${t.id}" aria-selected="${pick === t.id}"><td>${t.id}</td><td data-h="Test"><b style="font-weight:600">${t.t}</b><br><small>${t.area}</small></td><td data-h="Expected">${r ? esc(r.want) : ''}</td><td data-h="Found">${r ? esc(r.got) : ''}</td><td data-h="Result">${r === undefined ? '<span class="pill">Not run</span>' : r.busy ? '<span class="pill">Running</span>' : `<span class="pill ${r.ok ? 'ok' : 'stop'}">${r.ok ? 'Passed' : 'Failed'}</span>`}</td></tr>`; }).join('')}</tbody>`;
}
function tell(id) {
  pick = id;
  draw();
  const t = TESTS.find((x) => x.id === id);
  const r = results.get(id);
  answer($('#said'), { kind: !r ? 'out' : r.ok ? 'in' : 'miss', title: `${t.id}: ${t.t}`, lines: [r ? (r.ok ? `Passed. Expected: ${r.want}. Found: ${r.got}.` : `Failed. Expected: ${r.want}. Found: ${r.got}.`) : 'Not run yet.', t.why], todo: r && !r.ok ? t.if : r ? 'Nothing to do.' : 'Press the button to run all tests.' });
}
async function all() {
  const button = $('#run');
  button.disabled = true;
  results.clear();
  pick = null;
  draw();
  const start = performance.now();
  try {
    answer($('#said'), { kind: 'out', title: 'The tests are running', lines: ['The records are loaded into your browser first. This takes a moment, and you can still use the page.'] });
    await Promise.all(['people_202610', 'people_202609'].map((t) => table(t)));
    await query(`create or replace view tested as ${FAULTS[fault][1]}`);
    for (const t of TESTS) {
      results.set(t.id, { busy: true, want: '', got: '' });
      draw();
      try { results.set(t.id, await t.run()); } catch (e) { results.set(t.id, { ok: false, want: 'A result', got: `Error: ${String(e.message ?? e).slice(0, 90)}` }); }
    }
  } catch { answer($('#said'), { kind: 'miss', title: 'The records did not load', lines: ['Check the connection and try again.'] }); button.disabled = false; return; }
  button.disabled = false;
  const bad = TESTS.filter((t) => !results.get(t.id).ok);
  draw();
  const secs = one((performance.now() - start) / 1000);
  answer($('#said'), bad.length ? { kind: 'miss', title: `${bad.length} of ${TESTS.length} tests failed`, lines: [`Fault: ${FAULTS[fault][0].toLowerCase()}. ${FAULTS[fault][2]}`, 'It was found by:', bad.map((t) => `${t.id}, ${t.t[0].toLowerCase()}${t.t.slice(1)}`)], todo: 'Do not release this version. Click a failed test to see what to do.', how: `Run in ${secs} seconds.` } : { kind: 'in', title: `All ${TESTS.length} tests passed`, lines: [fault === 'none' ? 'The report may go to the tests by hand.' : `The fault was not found: ${FAULTS[fault][0]}.`], todo: 'Now add a fault on purpose and run the tests again. A test script that never fails proves nothing.', how: `Run in ${secs} seconds.` });
  verdict();
}
$('#faults').innerHTML = Object.entries(FAULTS).map(([k, [t]]) => `<label><input type="radio" name="fault" value="${k}"${k === fault ? ' checked' : ''}> ${t}</label>`).join('');
$('#faults').addEventListener('change', (e) => { fault = e.target.value; results.clear(); pick = null; draw(); verdict(); answer($('#said'), { kind: fault === 'none' ? 'out' : 'move', title: FAULTS[fault][0], lines: [FAULTS[fault][2]], todo: 'Run the tests and see which one finds it.' }); });
$('#run').addEventListener('click', all);
$('#tests').addEventListener('click', (e) => { const r = e.target.closest('[data-t]'); if (r) tell(r.dataset.t); });
$('#tests').addEventListener('keydown', (e) => { const r = e.target.closest('[data-t]'); if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); tell(r.dataset.t); $(`[data-t="${pick}"]`).focus(); } });

// ---- by hand, and the decision
$('#hand').innerHTML = BY_HAND.map(([id, t, w]) => `<li><div><b>${id}. ${t}</b><p>${w}</p></div><div class="row" role="group" aria-label="${id}">${['Passed', 'Failed'].map((x) => `<button type="button" class="btn small" data-hand="${id}" data-v="${x}" aria-pressed="${hand[id] === x}">${x}</button>`).join('')}</div></li>`).join('');
$('#hand').addEventListener('click', (e) => { const b = e.target.closest('[data-hand]'); if (!b) return; hand[b.dataset.hand] = b.dataset.v; keep.set('hand', hand); $$(`[data-hand="${b.dataset.hand}"]`).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); verdict(); });
function verdict() {
  const run = TESTS.filter((t) => results.has(t.id) && !results.get(t.id).busy);
  const bad = run.filter((t) => !results.get(t.id).ok).length;
  const h = BY_HAND.filter(([id]) => hand[id]);
  const hb = h.filter(([id]) => hand[id] === 'Failed').length;
  const box = $('#verdict');
  const [cls, head, text] = run.length < TESTS.length ? ['v-note', 'Not ready for a decision', 'Run all tests first.'] : bad ? ['v-hold', 'Do not release', `${bad} ${bad === 1 ? 'test' : 'tests'} failed.`] : h.length < BY_HAND.length ? ['v-note', 'Almost ready', `${BY_HAND.length - h.length} tests by hand are still open.`] : hb ? ['v-note', 'Release with a list of open points', `${hb} ${hb === 1 ? 'test' : 'tests'} by hand failed. Agree on a date for the correction.`] : ['', 'Release', 'Everything passed.'];
  box.className = `verdict ${cls}`;
  box.innerHTML = `<h3>${head}</h3><p>${text} ${run.length ? `${pct((run.length - bad) / TESTS.length)} of the automatic tests passed.` : ''}</p>`;
}
$('#record').addEventListener('click', () => {
  const safe = (v) => `"${String(v).replaceAll('"', '""')}"`;
  const lines = [['Test', 'Description', 'Expected', 'Found', 'Result'], ...TESTS.map((t) => { const r = results.get(t.id); return [t.id, t.t, r?.want ?? '', r?.got ?? '', r ? (r.ok ? 'Passed' : 'Failed') : 'Not run']; }), ...BY_HAND.map(([id, t, w]) => [id, t, w, '', hand[id] ?? 'Open']), [], ['Fault added on purpose', FAULTS[fault][0]], ['Tester', $('#tester').value || 'not given'], ['Remark', $('#remark').value], ['Decision', $('#verdict h3').textContent], ['Date', new Date().toISOString().slice(0, 16).replace('T', ' ')]];
  const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(new Blob([`\ufeff${lines.map((l) => l.map(safe).join(',')).join('\r\n')}`], { type: 'text/csv' })), download: 'test-record.csv' });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
});
draw();
verdict();
answer($('#said'), { kind: 'out', title: 'Seventeen tests are waiting', lines: ['Each test compares what a user expects with what the report really shows. They use the real records of October 2026.'], todo: 'Press the button. It takes a few seconds.' });
