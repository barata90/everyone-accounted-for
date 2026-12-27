// One reporting day for every office. Everything is worked out in the browser, so any mix of offices can be tried.
import D from '../public/data/calendar.json';
import { $, $$, answer, esc, keep, list, many, MONTHS } from './lib/say.js';

const DAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const Y = D.year;
const S = { who: ['Kuala Lumpur', 'Houston', 'Oslo'], nth: 3, m: 1, d: 0, clock: null, ...keep.get('calendar', {}) };
S.who = S.who.filter((c) => D.cities.some((x) => x.city === c));
if (S.who.length < 1) S.who = ['Kuala Lumpur', 'Houston', 'Oslo'];
const cities = () => D.cities.filter((c) => S.who.includes(c.city));
const long = (m) => new Date(Date.UTC(Y, m, 0)).getUTCDate();
const week = (m, d) => new Date(Date.UTC(Y, m - 1, d)).getUTCDay();
const key = (m, d) => `${String(m).padStart(2, '0')}${String(d).padStart(2, '0')}`;
const spell = (m, d) => `${DAY[week(m, d)]}, ${d} ${MONTHS[m - 1]}`;
/** Why an office is closed on a day, or null when people work. */
const shut = (c, m, d) => { const h = c.free[key(m, d)]; if (h) return { why: h[0], guess: h[1], holiday: true }; return c.weekend.includes(week(m, d)) ? { why: 'weekend', guess: 0, holiday: false } : null; };
const nth = (c, m) => { let left = S.nth; for (let d = 1; d <= long(m); d++) if (!shut(c, m, d) && --left === 0) return d; return 0; };
/** The first day on which every office has reached the working day and nobody is closed. */
function due(m) {
  const all = cities();
  const own = all.map((c) => ({ city: c.city, d: nth(c, m) }));
  for (let d = Math.max(...own.map((o) => o.d)); d <= long(m); d++) if (all.every((c) => !shut(c, m, d))) return { d, own };
  return { d: 0, own };
}
let dates = [];

function why({ d, own }, m) {
  const last = own.filter((o) => o.d === Math.max(...own.map((x) => x.d))).map((o) => o.city);
  const early = Math.min(...own.map((o) => o.d));
  if (own.every((o) => o.d === d)) return `It is working day ${S.nth} in every office.`;
  const parts = [`${list(own.filter((o) => o.d === early).map((o) => o.city))} could send on the ${early}${end(early)}, but ${list(last)} ${last.length > 1 ? 'reach' : 'reaches'} working day ${S.nth} only on the ${Math.max(...own.map((o) => o.d))}${end(Math.max(...own.map((o) => o.d)))}.`];
  const reasons = cities().filter((c) => last.includes(c.city)).flatMap((c) => { const out = []; for (let x = 1; x < Math.max(...own.map((o) => o.d)); x++) { const s = shut(c, m, x); if (s?.holiday && !c.weekend.includes(week(m, x))) out.push(`${s.why} in ${c.country}`); } return out; });
  if (reasons.length) parts.push(`Holiday on the way: ${list([...new Set(reasons)])}.`);
  if (d > Math.max(...own.map((o) => o.d))) parts.push('On the days after that, at least one office is closed.');
  return parts.join(' ');
}
const end = (d) => (d > 3 && d < 21 ? 'th' : ['th', 'st', 'nd', 'rd'][d % 10] ?? 'th');

function year() {
  dates = MONTHS.map((_, i) => due(i + 1));
  if (!S.d) S.d = dates[S.m - 1].d || 1;
  const all = cities();
  $('#year').innerHTML = MONTHS.map((name, i) => {
    const m = i + 1; const lead = (week(m, 1) + 6) % 7;
    const cells = Array.from({ length: long(m) }, (_, k) => {
      const d = k + 1; const off = all.filter((c) => shut(c, m, d)).length;
      const cls = dates[i].d === d ? 'due' : off === all.length ? 'none' : off ? 'part' : '';
      const words = dates[i].d === d ? 'reporting day' : off === all.length ? 'all offices closed' : off ? `${many(off, 'office')} closed` : 'everybody works';
      return `<li${d === 1 ? ` style="grid-column:${lead + 1}"` : ''}><button type="button" class="${cls}" data-m="${m}" data-d="${d}" aria-pressed="${S.m === m && S.d === d}" tabindex="${S.m === m && S.d === d ? 0 : -1}" aria-label="${spell(m, d)}, ${words}">${d}</button></li>`;
    }).join('');
    return `<div class="mon"><h3>${name}</h3><ol>${['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((w) => `<li class="w" aria-hidden="true">${w}</li>`).join('')}${cells}</ol></div>`;
  }).join('');
  table();
}
function table() {
  $('#dates').innerHTML = `<thead><tr><th scope="col">Month reported</th><th scope="col">Reporting day</th><th scope="col">Why this day</th></tr></thead><tbody>${dates.map((x, i) => `<tr tabindex="0" data-m="${i + 1}"><td>${i ? `${MONTHS[i - 1]} ${Y}` : `December ${Y - 1}`}</td><td data-h="Reporting day"><b style="font-weight:620">${x.d ? spell(i + 1, x.d) : 'No common day'}</b></td><td data-h="Why this day">${esc(why(x, i + 1))}</td></tr>`).join('')}</tbody>`;
  const same = dates.filter((x) => x.own.every((o) => o.d === x.d)).length;
  $('#sum').textContent = S.who.length === 1 ? `With one office, the date depends only on the holidays in ${cities()[0].country}.` : same === 12 ? `Working day ${S.nth} is the same date in all offices, in every month.` : `Working day ${S.nth} falls on the same date in all ${S.who.length} offices in ${same} of 12 months. In the other ${12 - same}, a rule such as "working day ${S.nth}" would give two teams two different dates.`;
}
function day() {
  const all = cities(); const m = S.m; const d = S.d;
  const off = all.map((c) => ({ c, s: shut(c, m, d) })).filter((x) => x.s);
  const best = dates[m - 1]; const is = best.d === d;
  const hol = off.filter((x) => x.s.holiday).map((x) => `${x.c.city}: ${x.s.why}${x.s.guess ? ' (estimated, it depends on the moon)' : ''}`);
  const wk = off.filter((x) => !x.s.holiday).map((x) => x.c.city);
  answer($('#said'), {
    kind: is ? 'in' : off.length === all.length ? 'stay' : off.length ? 'move' : 'out',
    title: is ? `${spell(m, d)}: send the numbers` : off.length === all.length ? `${spell(m, d)}: nobody is there` : off.length ? `${spell(m, d)}: ${many(off.length, 'office')} closed` : `${spell(m, d)}: everybody works`,
    lines: [is ? why(best, m) : '', hol.length ? hol : '', wk.length ? `Weekend in ${list(wk)}.` : '', !off.length && !is ? (d < best.d ? `Not every office has reached working day ${S.nth} yet.` : 'A good day for questions about the report.') : ''],
    todo: is ? 'Tell every office this date now, not in the week before.' : best.d ? `Reporting day of this month: ${spell(m, best.d)}.` : `In this month there is no day that works for all ${all.length} offices. Send in two groups.`,
  });
  $$('#year button').forEach((b) => { const on = Number(b.dataset.m) === m && Number(b.dataset.d) === d; b.setAttribute('aria-pressed', String(on)); b.tabIndex = on ? 0 : -1; });
  clock();
}

// ---- the hours that all offices share
function shift(zone, m, d) {
  const at = new Date(Date.UTC(Y, m - 1, d, 12));
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: zone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' }).formatToParts(at).map((x) => [x.type, Number(x.value)]));
  return (Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - at.getTime()) / 3600000;
}
const hour = (h) => { const x = ((h % 24) + 24) % 24; return `${Math.floor(x)}:${String(Math.round((x % 1) * 60)).padStart(2, '0')}`; };
function clock() {
  const all = cities();
  const home = all.find((c) => c.city === S.clock) ?? all[0];
  const base = shift(home.zone, S.m, S.d);
  // office hours of every city, told in the time of the chosen one
  const rows = all.map((c) => { const from = 8 - shift(c.zone, S.m, S.d) + base; return { c, from, to: from + 9, closed: shut(c, S.m, S.d) }; });
  const fold = (a) => [a - 24, a, a + 24];
  let both = [];
  for (const f of fold(rows[0].from)) both.push([f, f + 9]);
  for (const r of rows.slice(1)) both = both.flatMap(([a, b]) => fold(r.from).map((f) => [Math.max(a, f), Math.min(b, f + 9)])).filter(([a, b]) => b - a > 0.01);
  both = both.filter(([a]) => a >= 0 && a < 24);
  const bar = ([a, b], cls) => { const from = Math.max(0, a); const to = Math.min(24, b); return to > from ? `<i class="${cls}" style="left:${(from / 24) * 100}%;width:${((to - from) / 24) * 100}%"></i>` : ''; };
  $('#clock').innerHTML = `<div class="hours">${rows.map((r) => `<button type="button" data-city="${r.c.city}" aria-pressed="${r.c === home}"><span>${r.c.city}</span><span class="day">${fold(r.from).map((f) => bar([f, f + 9], r.closed ? 'shut' : '')).join('')}${r.closed ? '' : both.map((x) => bar(x, 'both')).join('')}</span></button>`).join('')}</div><div class="scale" style="margin-top:8px"><span>Time in ${home.city}</span><div>${[0, 6, 12, 18, 24].map((h) => `<span>${h}:00</span>`).join('')}</div></div>`;
  const total = both.reduce((a, [x, y]) => a + y - x, 0);
  const far = rows.map((r) => ({ city: r.c.city, h: r.from - 8 })).filter((r) => r.city !== home.city);
  const closed = rows.filter((r) => r.closed).map((r) => r.c.city);
  answer($('#clock-said'), {
    kind: total ? 'in' : 'move',
    title: all.length === 1 ? 'One office, no overlap needed' : total ? `${Math.floor(total) === total ? total : total.toFixed(1)} common ${total === 1 ? 'hour' : 'hours'}, from ${hour(both[0][0])} to ${hour(both.at(-1)[1])} in ${home.city}` : 'No common office hour',
    lines: [far.length ? `When it is 8:00 in ${home.city}, it is ${list(far.map((r) => `${hour(8 - r.h)} in ${r.city}`))}.` : '', closed.length ? `Closed on this day: ${list(closed)}.` : ''],
    todo: all.length === 1 ? '' : total ? 'Keep this time free for questions on reporting days.' : 'Take turns with the early and the late call, so that it is not always the same team that gets up early. Write the open questions down before one office goes home.',
  });
  keep.set('calendar', { who: S.who, nth: S.nth });
}

// ---- controls
function chips() { $('#cities').innerHTML = D.cities.map((c) => `<button class="btn" type="button" data-c="${c.city}" aria-pressed="${S.who.includes(c.city)}">${c.city}</button>`).join(''); }
function all() { S.d = 0; year(); day(); }
$('#cities').addEventListener('click', (e) => {
  const c = e.target.closest('[data-c]')?.dataset.c; if (!c) return;
  if (S.who.includes(c)) { if (S.who.length === 1) return; S.who = S.who.filter((x) => x !== c); } else S.who = [...S.who, c];
  $$('[data-c]').forEach((b) => b.setAttribute('aria-pressed', String(S.who.includes(b.dataset.c))));
  all();
});
$('#nth').value = String(S.nth);
$('#nth').addEventListener('change', (e) => { S.nth = Number(e.target.value); all(); });
$('#year').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { S.m = Number(b.dataset.m); S.d = Number(b.dataset.d); day(); } });
$('#year').addEventListener('keydown', (e) => {
  const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key]; if (!step) return;
  e.preventDefault();
  const t = new Date(Date.UTC(Y, S.m - 1, S.d + step)); if (t.getUTCFullYear() !== Y) return;
  S.m = t.getUTCMonth() + 1; S.d = t.getUTCDate(); day(); $(`#year [data-m="${S.m}"][data-d="${S.d}"]`).focus();
});
const go = (e) => { const r = e.target.closest('tr[data-m]'); if (r) { S.m = Number(r.dataset.m); S.d = dates[S.m - 1].d || 1; day(); $('#year').scrollIntoView({ behavior: 'smooth', block: 'center' }); } };
$('#dates').addEventListener('click', go);
$('#dates').addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(e); } });
$('#clock').addEventListener('click', (e) => { const b = e.target.closest('[data-city]'); if (b) { S.clock = b.dataset.city; clock(); } });
const save = (text, name, type) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); };
const reported = (i) => (i ? `${MONTHS[i - 1]} ${Y}` : `December ${Y - 1}`);
$('#ics').addEventListener('click', () => save(['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Everyone Accounted For//Reporting days//EN', ...dates.flatMap((x, i) => (x.d ? ['BEGIN:VEVENT', `UID:reporting-${Y}${key(i + 1, x.d)}@everyone-accounted-for`, `DTSTAMP:${Y - 1}1227T000000Z`, `DTSTART;VALUE=DATE:${Y}${key(i + 1, x.d)}`, `SUMMARY:Send the numbers for ${reported(i)}`, 'END:VEVENT'] : [])), 'END:VCALENDAR'].join('\r\n'), `reporting-days-${Y}.ics`, 'text/calendar'));
$('#csv').addEventListener('click', () => save(`\ufeffMonth reported,Reporting day,Why this day\r\n${dates.map((x, i) => `${reported(i)},${x.d ? `${Y}-${String(i + 1).padStart(2, '0')}-${String(x.d).padStart(2, '0')}` : ''},"${why(x, i + 1).replace(/"/g, '""')}"`).join('\r\n')}`, `reporting-days-${Y}.csv`, 'text/csv'));
chips();
all();
