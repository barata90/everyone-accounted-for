// The designs for Workday, the request form with every step of its flow, and the release of the monthly numbers.
import S from '../public/data/systems.json';
import { follow, QUESTIONS } from './lib/request.js';
import { $, $$, answer, calm, esc, list, many } from './lib/say.js';

const chips = (a) => a.map((x) => `<span>${esc(x)}</span>`).join('');
const long = new Intl.DateTimeFormat('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const words = (d) => long.format(new Date(`${d}T00:00:00Z`));

// ---- Workday: one design at a time
function report(i) {
  const r = S.reports[i];
  $$('[data-r]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.r) === i)));
  $('#r-name').textContent = r.name;
  $('#r-question').textContent = r.question;
  const fields = r.fields ?? [...(r.rows ?? []), ...(r.columns ?? []), ...(r.summaries ?? [])];
  const rows = [
    ['Type', `${esc(r.type)} report`], ['Reads from', esc([r.data_source, r.data_source_filter].filter(Boolean).join(', limited by ') || 'Other reports of this list')],
    r.rows?.length && ['One line for each', chips(r.rows)], r.columns?.length && ['Columns', chips(r.columns)], r.summaries?.length && ['Numbers', chips(r.summaries)], r.fields && ['Fields', chips(r.fields)], r.parts && ['Parts', chips(r.parts.map((p) => p.name ?? p))],
    r.prompts?.length && ['The reader chooses', chips(r.prompts)], r.filters?.length && ['Filters', chips(r.filters.map((f) => (typeof f === 'string' ? f : Object.values(f).join(' '))))],
    r.drill_down?.length && ['A click opens', chips(r.drill_down)], r.domain && ['Who may see it', `Everybody with the security domain ${esc(r.domain)}`], r.schedule && ['When it runs', esc(r.schedule)],
  ].filter(Boolean);
  $('#r-facts').innerHTML = rows.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('');
  const own = (r.calculated ?? []).length ? r.calculated : fields.filter((f) => S.fields.some((c) => c.name === f));
  answer($('#r-said'), {
    kind: 'out', title: `Why a ${r.type.toLowerCase()} report?`.replace('a advanced', 'an advanced'),
    lines: [S.why[r.type] ?? '', own.length ? `${many(own.length, 'field')} must be calculated first: ${list(own)}.` : 'It needs no calculated field.', r.note ?? ''], todo: r.here ? `You can see these numbers here: ${r.here.replaceAll('"', '')}.` : '', how: S.notes[r.type === 'Matrix' ? 1 : 0],
  });
}
$('#reports').addEventListener('click', (e) => { const b = e.target.closest('[data-r]'); if (b) report(Number(b.dataset.r)); });
function field(i) {
  const f = S.fields[i];
  const used = S.reports.filter((r) => [...(r.calculated ?? []), ...(r.fields ?? []), ...(r.summaries ?? []), ...(r.rows ?? []), ...(r.columns ?? [])].includes(f.name)).map((r) => r.name);
  $('#f-said').textContent = `Function: ${f.function}\nBuilt on: ${f.object}\nHow: ${f.setup}\nTest: ${f.test}${used.length ? `\nUsed in: ${list(used)}` : ''}`;
}
$('#f-pick').addEventListener('change', (e) => field(Number(e.target.value)));

// ---- steps that appear one after the other
let run = 0;
async function steps(box, items) {
  const mine = ++run;
  box.innerHTML = '';
  for (const s of items) {
    if (mine !== run) return false;
    box.insertAdjacentHTML('beforeend', `<li class="${s.kind ?? ''}"><b>${esc(s.t)}</b>${s.p ? `<p>${esc(s.p)}</p>` : ''}</li>`);
    if (!calm()) await new Promise((r) => { setTimeout(r, 170); });
  }
  return mine === run;
}
const mail = (m) => `<article class="mail"><p class="head">Message to ${esc(m.to)}. Subject: ${esc(m.subject)}</p>${m.body}</article>`;

// ---- the request form
const form = $('#ask');
const now = new Date();
const today = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
form.Subject.innerHTML = S.subjects.map((s) => `<option>${esc(s)}</option>`).join('');
form.NeededBy.min = today;
const samples = { ForWhom: 'Head of engineering', Decision: 'How many engineers to hire next year', AsOf: 'End of October 2026', Group: 'All permanent engineers', NeededBy: new Date(Date.parse(`${today}T00:00:00Z`) + 9 * 864e5).toISOString().slice(0, 10) };
const facts = () => ({ Title: form.Title.value.trim() || 'A number', Subject: form.Subject.value, SinglePeople: form.SinglePeople.checked, ...Object.fromEntries(QUESTIONS.map(([k]) => [k, form[k].value.trim()])) });
async function send(agrees) {
  const f = facts();
  const [, owner, deputy, away] = S.knows.find(([s]) => s === f.Subject);
  const knows = { owner, deputy, away: away ? '2999-12-31' : null };
  const r = follow(f, { today, knows, free: S.holidays, agrees: agrees ?? true });
  QUESTIONS.forEach(([k]) => form[k].closest('.field').classList.toggle('bad', !f[k]));
  $('#ask-mail').innerHTML = '';
  const box = $('#ask-steps');
  const first = [{ t: 'Your request is in the list', p: 'The flow starts by itself within five minutes.' }];
  if (r.missing) {
    if (await steps(box, [...first, { t: `${many(r.missing.length, 'fact')} missing`, kind: 'stop', p: 'The flow does not start work that cannot be finished.' }, { t: 'You get one message with every open question', p: 'One message, not one message for each question.' }, { t: 'The request waits for you', kind: 'person', p: 'Nobody else has to remember it.' }]))
      $('#ask-mail').innerHTML = mail({ to: 'you', subject: `One more question about your request: ${f.Title}`, body: `<p>Thank you for your request. We can start as soon as we know this:</p><ul>${r.missing.map((q) => `<li>${q}</li>`).join('')}</ul><p>Reply to this message, and we take it from there.</p>` });
    return;
  }
  const asked = f.SinglePeople ? [{ t: 'The data owner is asked', kind: 'person', p: 'Data about single people never leaves without a yes from the person who is responsible for it.' }] : [];
  if (f.SinglePeople && agrees === undefined) {
    if (await steps(box, [...first, { t: 'All five facts are there', kind: 'done' }, ...asked])) $('#ask-mail').innerHTML = '<p class="row"><button class="btn small" type="button" data-say="yes">The data owner says yes</button><button class="btn small" type="button" data-say="no">The data owner says no</button></p>';
    return;
  }
  if (r.status === 'Offered groups instead') {
    if (await steps(box, [...first, { t: 'All five facts are there', kind: 'done' }, ...asked, { t: 'The answer is no', kind: 'stop' }, { t: 'You get an offer, not only a refusal' }]))
      $('#ask-mail').innerHTML = mail({ to: 'you', subject: `Your request: ${f.Title}`, body: '<p>We cannot give out data about single people for this purpose.</p><p>What we can do: the same question for groups of 10 or more people. Shall we prepare it? Reply with yes, and you get it within five working days.</p>' });
    return;
  }
  const wish = f.NeededBy === r.due ? 'This is the day that you asked for.' : f.NeededBy < r.due ? 'The day that you asked for is too early. This is the next working day.' : 'You asked for a later day. Nobody waits longer than five working days.';
  if (await steps(box, [...first, { t: 'All five facts are there', kind: 'done' }, ...asked, ...(asked.length ? [{ t: 'The answer is yes', kind: 'done' }] : []), { t: `The list says who knows this subject: ${r.owner}`, kind: 'person', p: r.away ? `${owner} is away, so the deputy takes over. The request does not wait for the end of a holiday.` : `If ${owner} is away, ${deputy} takes over.` }, { t: `The date is ${words(r.due)}`, p: `${wish} Weekends and public holidays in Kuala Lumpur do not count.` }, { t: 'You get one name and one date', kind: 'done' }]))
    $('#ask-mail').innerHTML = mail({ to: 'you', subject: `We are working on it: ${f.Title}`, body: `<p>${r.owner} takes care of your request, and you get an answer by <b>${words(r.due)}</b>.</p><p>This is what we understood: ${esc(f.ForWhom)} needs it for this decision: ${esc(f.Decision)}. Group: ${esc(f.Group)}. As of: ${esc(f.AsOf)}.</p><p>Something is wrong? Just reply.</p>` });
}
form.addEventListener('submit', (e) => { e.preventDefault(); send(); });
$('#fill').addEventListener('click', () => { for (const [k, v] of Object.entries(samples)) if (!form[k].value.trim()) form[k].value = v; send(); });
$('#ask-mail').addEventListener('click', (e) => { const b = e.target.closest('[data-say]'); if (b) send(b.dataset.say === 'yes'); });

// ---- the release of the monthly numbers: every path comes from a run of the flow file
const picks = ['#p-checks', '#p-lead', '#p-deputy'].map((q) => $(q));
function release() {
  const [checks, lead, deputy] = picks.map((p) => p.value);
  $('#w-lead').hidden = checks === 'Hold';
  $('#w-deputy').hidden = checks === 'Hold' || lead !== 'silent';
  const p = S.paths[`${checks}|${lead}|${deputy}`];
  $('#p-steps').innerHTML = p.steps.map((s) => `<li class="${s.human ? 'person' : s.t.startsWith('Send the number') ? 'done' : /not go out|new attempt/.test(s.t) ? 'stop' : ''}"><b>${esc(s.t)}</b>${s.silent ? '<p>No answer within one day. The flow goes on by itself.</p>' : ''}</li>`).join('');
  const who = lead === 'silent' ? 'the deputy' : 'the lead';
  answer($('#p-said'), p.sent
    ? { kind: checks === 'Publish' ? 'in' : 'move', title: 'The number goes out today', lines: [`A person has said yes: ${who}. The name is kept in the list, so everybody can see later who decided.`, checks === 'Publish' ? '' : 'The number goes out together with the open part and the best estimate. Readers hear it from us first.'], todo: lead === 'silent' ? 'One holiday does not stop the report. The deputy decides after one day.' : '' }
    : checks === 'Hold'
      ? { kind: 'miss', title: 'The number stays here, and the readers know it', lines: ['Too much is open. The flow asks the five units with the largest open part, and it tells the readers that the number comes later.', 'Tomorrow it tries again by itself.'], todo: 'Nobody has to guess why there is no report today.' }
      : { kind: 'miss', title: 'The number does not go out', lines: [lead === 'silent' && deputy === 'silent' ? 'Nobody has answered. Silence is never a yes.' : `A person has said no: ${who}. The reason is written down.`, 'The team gets a message, so that somebody can act.'], todo: 'A flow may prepare a decision. It must not make it.' });
  $('#p-mail').innerHTML = p.mails.map(mail).join('');
}
picks.forEach((p) => p.addEventListener('change', release));

report(1);
field(0);
release();
send();
