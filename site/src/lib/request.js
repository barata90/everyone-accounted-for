// The rules of the flow "A new request" (power-platform/build.py), so that the form on the page behaves like the real one.
// tests/js/request.test.mjs compares both with the same requests.
export const QUESTIONS = [['ForWhom', 'Who needs the number?'], ['Decision', 'Which decision will it support?'], ['AsOf', 'For which date or month?'], ['Group', 'For which group of people?'], ['NeededBy', 'By when do you need it?']];
const day = (d) => d.toISOString().slice(0, 10);
const plus = (date, k) => { const d = new Date(`${date}T00:00:00Z`); d.setUTCDate(d.getUTCDate() + k); return day(d); };
export const missing = (facts) => QUESTIONS.filter(([k]) => !String(facts[k] ?? '').trim());
/** The next working days after today: no weekends, and none of the free days. */
export const workingDays = (today, free = []) => Array.from({ length: 21 }, (_, i) => plus(today, i + 1)).filter((d) => ![0, 6].includes(new Date(`${d}T00:00:00Z`).getUTCDay()) && !free.includes(d));
/** The wish of the requester when it is possible, the next working day at the earliest and the fifth one at the latest. */
export function due(wish, today, free) {
  const w = workingDays(today, free);
  return wish < w[0] ? w[0] : wish < w[4] ? wish : w[4];
}
/** What the flow does: the result, the person, the date. */
export function follow(facts, { today, knows, free = [], agrees = true, lead = 'the reporting lead' }) {
  const open = missing(facts);
  if (open.length) return { status: 'Waiting for the requester', missing: open.map(([, q]) => q) };
  if (facts.SinglePeople && !agrees) return { status: 'Offered groups instead' };
  const away = Boolean(knows?.away && knows.away >= today);
  return { status: 'In work', due: due(facts.NeededBy, today, free), owner: away ? knows.deputy : (knows?.owner ?? lead), away };
}
