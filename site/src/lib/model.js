// What a report can be made of: fields, measures, and the rule that hides small groups. No page code in here, so it can be tested alone.
import NAMES from '../../public/data/build/names.json';
import UNITS from '../../public/data/units.json';

export const SMALLEST = 10;
export const AGE = ['Under 20', '20-24', '25-29', '30-34', '35-39', '40-44', '45-49', '50-54', '55-59', '60-64', '65 and over', 'Not reported'];
export const SERVICE = ['Under 1 year', '1 to 2 years', '3 to 4 years', '5 to 9 years', '10 to 14 years', '15 to 19 years', '20 to 24 years', '25 to 29 years', '30 years or more', 'Not reported'];
export const EDUCATION = ['High school or less', 'Some college or associate degree', 'Bachelor degree', 'Master or professional degree', 'Doctorate', 'Not reported'];
export const REASON = { SC: 'Quit', SD: 'Retired', SE: 'Retired', SF: 'Retired', SG: 'Retired', SA: 'Moved to another agency', SB: 'Moved to another agency', SJ: 'Contract ended or dismissed', SH: 'Job cuts', AC: 'New hire, open competition', AD: 'New hire, special procedure', AE: 'New hire, senior executive', AA: 'Came from another agency', AB: 'Came from another agency' };
const unit = (u) => { const x = UNITS.names[u]; if (!x) return u; return x[0] === 'Code that is not on the list' ? `Unknown code ${u}` : x[0]; };
const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const q = (t) => `'${String(t).replaceAll("'", "''")}'`;
const pick = (column, map, other) => `case ${column} ${Object.entries(map).map(([k, v]) => `when ${q(k)} then ${q(v)}`).join(' ')} else ${q(other)} end`;

/** `sql` gives the value of a field, `show` turns a code into words, `order` fixes the order of bands. */
export const FIELDS = {
  department: { label: 'Department', many: 'departments', sql: pick('ag', NAMES.ag, 'Small agencies'), workday: 'Supervisory Organization, top level' },
  unit: { label: 'Unit', many: 'units', sql: 'u', show: unit, workday: 'Supervisory Organization' },
  age: { label: 'Age', many: 'age groups', sql: 'age', order: AGE, show: (v) => v.replace('-', ' to '), workday: 'Age Band, calculated field' },
  service: { label: 'Years of service', many: 'groups', sql: 'service', order: SERVICE, workday: 'Service Band, calculated field' },
  education: { label: 'Education', many: 'levels', sql: 'edu', order: EDUCATION, workday: 'Highest Degree' },
  family: { label: 'Job family', many: 'job families', sql: 'fam', show: (v) => NAMES.fam[v] ?? v, workday: 'Job Family Group' },
  job: { label: 'Job', many: 'jobs', sql: 'job', show: (v) => NAMES.job[v] ?? v, workday: 'Job Profile' },
  role: { label: 'Role', many: 'roles', sql: '"role"', order: ['Manager', 'Team leader', 'Staff'], workday: 'Is Manager' },
  contract: { label: 'Contract', many: 'kinds of contract', sql: 'contract', order: ['Permanent, full-time', 'Temporary or part-time'], workday: 'Employee Type' },
  hours: { label: 'Working time', many: 'kinds of working time', sql: 'sched', order: ['Full-time', 'Part-time or on call'], workday: 'Time Type' },
  state: { label: 'State', many: 'places', sql: 'st', show: (v) => NAMES.st[v] ?? (v === '' ? 'Not shown or abroad' : v), workday: 'Location, state' },
  month: { label: 'Month', many: 'months', sql: 'ym', time: true, moves: true, show: (v) => `${months[Number(String(v).slice(4)) - 1]} ${String(v).slice(0, 4)}`, workday: 'Month' },
  reason: { label: 'Reason', many: 'reasons', sql: pick('cat', REASON, 'Other'), moves: true, workday: 'Primary Termination Reason' },
};

/** `n` counts the people behind a number. It decides whether the number may be shown. */
export const MEASURES = {
  people: { label: 'People', kind: 'n', v: 'count(*)', n: 'count(*)', adds: true, workday: 'Count', dax: 'COUNTROWS(People)' },
  pay: { label: 'Average pay', kind: 'usd', v: 'avg(pay) * 1000', n: 'count(pay)', workday: 'Average of Total Base Pay Annualized', dax: 'AVERAGE(People[Annual pay])', domain: 'Worker Data: Compensation' },
  managers: { label: 'Share of managers', kind: 'pct', v: `avg(("role" = 'Manager')::int)`, part: `sum(("role" = 'Manager')::int)`, n: 'count(*)', workday: 'Percent of Is Manager', dax: 'DIVIDE(CALCULATE(COUNTROWS(People), People[Role] = "Manager"), COUNTROWS(People))' },
  older: { label: 'Share aged 60 and over', kind: 'pct', v: `avg((age in ('60-64','65 and over'))::int)`, part: `sum((age in ('60-64','65 and over'))::int)`, n: 'count(*)', workday: 'Percent of Age Band 60 and over', dax: 'DIVIDE(CALCULATE(COUNTROWS(People), People[Age] IN {"60 to 64", "65 and over"}), COUNTROWS(People))' },
  young: { label: 'Share under 30', kind: 'pct', v: `avg((age in ('Under 20','20-24','25-29'))::int)`, part: `sum((age in ('Under 20','20-24','25-29'))::int)`, n: 'count(*)', workday: 'Percent of Age Band under 30', dax: 'DIVIDE(CALCULATE(COUNTROWS(People), People[Age] IN {"Under 20", "20 to 24", "25 to 29"}), COUNTROWS(People))' },
  joined: { label: 'People who joined', kind: 'n', v: 'count(*)', n: 'count(*)', moves: 'Joined', adds: true, workday: 'Hire Count', dax: 'CALCULATE(COUNTROWS(Moves), Moves[What] = "Joined")' },
  left: { label: 'People who left', kind: 'n', v: 'count(*)', n: 'count(*)', moves: 'Left', adds: true, workday: 'Termination Count', dax: 'CALCULATE(COUNTROWS(Moves), Moves[What] = "Left")' },
  turnover: { label: 'Turnover in 12 months', kind: 'pct', turnover: true, workday: 'Turnover Rate, calculated field', dax: 'DIVIDE(CALCULATE(COUNTROWS(Moves), Moves[What] = "Left"), AVERAGEX({[People at the start], [People at the end]}, [Value]))' },
};
export const PERIODS = { year: { label: 'last 12 months', from: 202511, to: 202610 }, three: { label: 'last 36 months', from: 202311, to: 202610 }, month: { label: 'October 2026', from: 202610, to: 202610 }, before: { label: 'the 12 months before that', from: 202411, to: 202510 } };
export const DATES = { 202610: 'October 2026', 202609: 'September 2026', 202510: 'October 2025' };

export const isMoves = (r) => Boolean(MEASURES[r.measure].moves);
export const fresh = () => ({ measure: 'people', rows: 'department', cols: '', filters: [], date: '202610', period: 'year' });
/** Fields that make sense for this measure. A month or a reason exists only for people who joined or left. */
export const fieldsFor = (measure) => Object.keys(FIELDS).filter((f) => !FIELDS[f].moves || MEASURES[measure].moves);
/** Makes a report valid again after a change, instead of showing an error. */
export function tidy(r) {
  const ok = fieldsFor(r.measure);
  const out = { ...r, filters: r.filters.filter((f) => ok.includes(f.field) && f.values.length) };
  if (!ok.includes(out.rows)) out.rows = 'department';
  if (out.cols && (!ok.includes(out.cols) || out.cols === out.rows)) out.cols = '';
  return out;
}

const where = (filters, more = []) => { const all = [...more, ...filters.map((f) => `${FIELDS[f.field].sql} in (${f.values.map((v) => (FIELDS[f.field].time ? Number(v) : q(v))).join(', ')})`)]; return all.length ? ` where ${all.join(' and ')}` : ''; };
export const tables = (r) => (MEASURES[r.measure].turnover ? ['people_202610', 'people_202510', 'moves'] : isMoves(r) ? ['moves'] : [`people_${r.date}`]);

/** How many records a report reads. */
export const records = (r) => tables(r).reduce((a, t) => a + NAMES.records[t], 0);

/** One query gives the cells, the totals of rows and columns, and the total of everything. */
export function sql(r) {
  const m = MEASURES[r.measure];
  const keys = [r.rows, r.cols].filter(Boolean).map((f, i) => `${FIELDS[f].sql} as ${'ab'[i]}`);
  const sets = r.cols ? 'grouping sets ((a, b), (a), (b), ())' : 'grouping sets ((a), ())';
  const mark = r.cols ? 'grouping(a) as ga, grouping(b) as gb' : 'grouping(a) as ga, 0 as gb';
  if (m.turnover) {
    const part = (from, more, name) => `select ${keys.join(', ')}, '${name}' as kind from ${from}${where(r.filters, more)}`;
    const all = `${part('moves', [`what = 'Left'`, 'ym between 202511 and 202610'], 'left')} union all ${part('people_202510', [], 'start')} union all ${part('people_202610', [], 'end')}`;
    return `select a${r.cols ? ', b' : ''}, ${mark}, count(*) filter (kind = 'left') / nullif((count(*) filter (kind = 'start') + count(*) filter (kind = 'end')) / 2, 0) as v, (count(*) filter (kind = 'start') + count(*) filter (kind = 'end')) / 2 as n, count(*) filter (kind = 'left') as part from (${all}) group by ${sets}`;
  }
  const p = PERIODS[r.period];
  const more = m.moves ? [`what = '${m.moves}'`, `ym between ${p.from} and ${p.to}`] : [];
  return `select a${r.cols ? ', b' : ''}, ${mark}, ${m.v} as v, ${m.n} as n${m.part ? `, ${m.part} as part` : ''} from (select *, ${keys.join(', ')} from ${m.moves ? 'moves' : `people_${r.date}`}${where(r.filters, more)}) group by ${sets}`;
}

/**
 * Hides every group with fewer than ten people. If only one group is hidden in a row or a column, its size could be
 * worked out from the total, so the next smallest group is hidden with it.
 */
export function protect(cells, { rows, cols, smallest = SMALLEST, adds = true }) {
  const at = (a, b) => cells.get(`${a}|${b}`);
  let hidden = 0;
  const hide = (c) => { c.hidden = true; hidden += 1; };
  for (const c of cells.values()) if (c.n > 0 && (c.n < smallest || (c.part !== undefined && c.part > 0 && c.part < smallest))) hide(c);
  if (!adds) return hidden;
  for (let again = true; again; ) {
    again = false;
    const groups = [...rows.map((a) => cols.map((b) => at(a, b)))];
    if (cols.length > 1 || rows.length > 1) groups.push(...cols.map((b) => rows.map((a) => at(a, b))));
    for (const line of groups) {
      const here = line.filter((c) => c && c.n > 0);
      if (here.length > 1 && here.filter((c) => c.hidden).length === 1) {
        const next = here.filter((c) => !c.hidden).sort((x, y) => x.n - y.n)[0];
        if (next) { hide(next); next.second = true; again = true; }
      }
    }
  }
  return hidden;
}

/** Turns the lines of the database into a grid with words, in a sensible order. */
export function grid(r, lines) {
  const [fr, fc] = [FIELDS[r.rows], r.cols ? FIELDS[r.cols] : null];
  const m = MEASURES[r.measure];
  const cells = new Map();
  const rowSum = new Map();
  const colSum = new Map();
  let all = null;
  for (const x of lines) {
    const c = { v: x.v === null ? null : Number(x.v), n: Number(x.n), ...(x.part === undefined || x.part === null ? {} : { part: Number(x.part) }) };
    const [a, b] = [x.a ?? 'Not reported', r.cols ? x.b ?? 'Not reported' : ''];
    if (Number(x.ga) && (Number(x.gb) || !r.cols)) all = c;
    else if (Number(x.ga)) colSum.set(b, c);
    else if (Number(x.gb)) rowSum.set(a, c);
    else cells.set(`${a}|${b}`, c);
  }
  if (!r.cols) for (const [k, c] of cells) rowSum.set(k.split('|')[0], c);
  const sort = (f, sums) => { const keys = [...sums.keys()]; if (f.order) return keys.sort((x, y) => f.order.indexOf(x) - f.order.indexOf(y)); if (f.time) return keys.sort((x, y) => x - y); return keys.sort((x, y) => (sums.get(y).v ?? -1) - (sums.get(x).v ?? -1)); };
  const live = (sums) => (k) => sums.get(k).n > 0; // a share needs people behind it
  const rows = sort(fr, rowSum).filter(live(rowSum));
  const cols = fc ? sort(fc, colSum).filter(live(colSum)) : [''];
  const hidden = protect(cells, { rows, cols, adds: m.adds || Boolean(m.part) || Boolean(m.turnover) });
  for (const s of [rowSum, colSum]) for (const c of s.values()) if (c.n > 0 && c.n < SMALLEST) c.hidden = true;
  const show = (f) => (v) => (v === 'Not reported' ? v : f.show ? f.show(String(v)) : String(v));
  return { rows, cols, cells, rowSum, colSum, all, hidden, showRow: show(fr), showCol: fc ? show(fc) : () => '' };
}

const words = (r) => r.filters.map((f) => `${FIELDS[f.field].label.toLowerCase()} is ${f.values.map((v) => (FIELDS[f.field].show ? FIELDS[f.field].show(String(v)) : v)).join(' or ')}`);
/** One sentence that says who is counted. */
export function definition(r) {
  const m = MEASURES[r.measure];
  const when = m.turnover ? 'November 2025 to October 2026' : m.moves ? PERIODS[r.period].label : `at the end of ${DATES[r.date]}`;
  const who = m.turnover ? 'People who left in twelve months, divided by the average of the headcount at the start and at the end' : m.moves === 'Joined' ? 'Everybody with a joining record' : m.moves === 'Left' ? 'Everybody with a leaving record, on the date it took effect' : r.measure === 'pay' ? 'Everybody whose pay is shown in the source, a year of full-time work before bonuses' : 'Everybody in the monthly file, permanent and temporary, full-time and part-time';
  return `${who}, ${when}${r.filters.length ? `, where ${words(r).join(' and ')}` : ''}.`;
}
export const title = (r) => `${MEASURES[r.measure].label} by ${FIELDS[r.rows].label.toLowerCase()}${r.cols ? ` and ${FIELDS[r.cols].label.toLowerCase()}` : ''}`;

/** The same report, written for the tools of an HR team. */
export function recipe(r) {
  const m = MEASURES[r.measure];
  const f = [r.rows, r.cols].filter(Boolean);
  const flt = words(r);
  const source = m.moves || m.turnover ? 'Trended Workers' : 'Workers for HCM Reporting';
  return {
    workday: [
      ['Report type', r.cols ? 'Matrix' : m.turnover || f.includes('month') ? 'Trending' : 'Matrix'], ['Data source', source], ['Primary business object', m.moves || m.turnover ? 'Trended Worker' : 'Worker'],
      ['Group by rows', FIELDS[r.rows].workday], ...(r.cols ? [['Group by columns', FIELDS[r.cols].workday]] : []), ['Summarization', m.workday],
      ['Filter', [...flt.map((x) => x[0].toUpperCase() + x.slice(1)), 'Exclude From Headcount is not selected'].join('; ')], ['Filter on aggregations', `Count is greater than or equal to ${SMALLEST}`],
      ['Prompts', m.moves || m.turnover ? 'Time Series Start Date, Time Series End Date, Organization, Include Subordinate Organizations' : 'Effective Date, Organization, Include Subordinate Organizations'],
      ['Drill down', 'Worker, Job Profile, Location'], ['Share with', 'A security group, never single people'],
    ],
    dax: `${m.label} =\nVAR group_size = COUNTROWS(${m.moves ? 'Moves' : 'People'})\nRETURN\n    IF(group_size >= ${SMALLEST}, ${m.dax})`,
    sql: sql(r).replace(/ (from|where|group by|union all) /g, '\n$1 ').replace(/ and /g, '\n  and '),
  };
}
