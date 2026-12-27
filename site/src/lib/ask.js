// Turns a question in plain English into a report. Fixed rules, no language model: the same question always gives the same report,
// every guess is said aloud, and a question that can mean two things is answered with a question.
import NAMES from '../../public/data/build/names.json';
import UNITS from '../../public/data/units.json';
import { AGE, FIELDS, fresh, MEASURES, PERIODS, tidy } from './model.js';

const DEPARTMENTS = { VA: 'veterans affairs|veterans|va', AR: 'army', NV: 'navy|naval', AF: 'air force', DD: 'other defense', HS: 'homeland security|homeland', DJ: 'justice', TR: 'treasury', AG: 'agriculture', HE: 'health and human services|health department|department of health', IN: 'interior', TD: 'transportation', SZ: 'social security', CM: 'commerce', NN: 'nasa|space agency', DN: 'energy', EP: 'environment|environmental protection|epa', DL: 'labor|labour', ST: 'state department|department of state', GS: 'general services', HU: 'housing', SB: 'small business', ED: 'education department|department of education', OM: 'personnel management', NU: 'nuclear regulation' };
const JOBS = { '0610': 'nurses?', '0602': 'doctors?|physicians?|medical officers?', '2152': 'air traffic controllers?', '0905': 'lawyers?|attorneys?', '0510': 'accountants?', '0201': 'hr staff|human resources staff|hr people', '1895': 'border officers?|customs officers?', '0007': 'prison officers?|correctional officers?', '0083': 'police officers?|police', '0081': 'firefighters?', '0318': 'secretar(?:y|ies)', '0855': 'electronics engineers?', '0830': 'mechanical engineers?', '0810': 'civil engineers?', '1530': 'statisticians?', '1560': 'data scientists?', '0110': 'economists?', '1701': 'teachers?', '3566': 'cleaners?|custodians?' };
const FAMILIES = { '08': 'engineers?|engineering', 22: 'it staff|it people|it specialists?|information technology|programmers?|developers?', '06': 'medical staff|medical jobs?|health workers?', 17: 'teaching staff|education jobs?', '02': 'human resources|hr', '09': 'legal staff|legal jobs?', '05': 'finance|accounting staff', 13: 'physical scientists?', '04': 'biologists?', 15: 'mathematicians?|mathematics' };
const BY = [
  ['family', 'job famil(?:y|ies)|professions?|fields? of work|kinds? of jobs?|types? of jobs?'], ['job', 'jobs?|occupations?|positions?'], ['department', 'departments?|agenc(?:y|ies)|ministr(?:y|ies)'],
  ['unit', 'units?|offices?|organi[sz]ations?|teams?|divisions?'], ['age', 'ages?|age groups?|age bands?'], ['service', 'years of service|length of service|service|experience|seniority|tenure'], ['education', 'education|degrees?|school'],
  ['role', 'roles?|levels?|managers?|managers and staff|supervisors?'], ['contract', 'contracts?|permanent and temporary|kinds? of contract|employment types?'], ['hours', 'working times?|full.?time and part.?time|hours'],
  ['state', 'states?|locations?|places?|cit(?:y|ies)|regions?'], ['month', 'months?|monthly'], ['reason', 'reasons?|causes?'],
];
const has = (t, re) => new RegExp(`(?:^|[^a-z])(?:${re})(?=$|[^a-z])`).test(t);
const set = (r, field, values) => { const f = r.filters.find((x) => x.field === field); if (f) f.values = [...new Set([...f.values, ...values])]; else r.filters.push({ field, values }); };
const band = (low, high) => AGE.filter((a) => { const from = a === 'Under 20' ? 15 : parseInt(a, 10); return Number.isFinite(from) && from >= low && from < high; });

const units = Object.entries(UNITS.names).filter(([u, x]) => !u.endsWith('~~') && !u.endsWith('**') && x[0].length > 8).map(([u, x]) => [u, x[0].toLowerCase()]).sort((a, b) => b[1].length - a[1].length);
const states = Object.entries(NAMES.st).map(([k, v]) => [k, v.toLowerCase().replace(/[.,]/g, '')]).sort((a, b) => b[1].length - a[1].length);
const jobNames = Object.entries(NAMES.job).map(([k, v]) => [k, v.toLowerCase()]).filter(([, v]) => v.length > 6 && v !== 'not reported').sort((a, b) => b[1].length - a[1].length);

export const EXAMPLES = ['How many people work in each department?', 'Why do people leave the Treasury?', 'Average pay of nurses by state', 'Which jobs have the most people over 60?', 'Turnover by age', 'How many engineers joined each month?', 'Share of managers by department', 'Who earns the most?'];
const NOT_HERE = [
  ['gender|women|woman|men|man|female|male|sex', 'The file has no field for gender', 'The publisher removed it in 2025. In a company I would first ask what the number is for, because this is sensitive data and not everybody may see it.'],
  ['race|ethnic(?:ity)?|religion|disabilit(?:y|ies)|nationality|nationalities', 'The file has no field for this', 'It is sensitive personal data. In a company I would ask who needs it, and for what, before any report is made.'],
  ['performance|ratings?|high performers?|talent', 'The file has no performance rating for single records', 'The dashboard shows the published ratings for the whole government, on the page Talent and succession.'],
  ['sick|absen(?:t|ce)|leave days|holidays?|vacation|overtime|training|courses?|engagement|satisfaction', 'The file does not have this', 'It holds one line for each employee: unit, job, age group, service, education, contract, place and pay.'],
];

/** Returns { report, said, back }. `said` lists every guess, `back` is a question to the reader when the request is not clear. */
export function ask(text) {
  const t = ` ${text.toLowerCase().replace(/[’']/g, '').replace(/[?!.,;:]/g, ' ').replace(/\s+/g, ' ')} `;
  const r = fresh();
  const said = [];
  let back = null;
  const choice = (label, change) => ({ label, change });
  if (!t.trim()) return { report: null, said, back: { ask: 'What would you like to know?', why: 'Type a question, or choose one of the examples.', choices: [] } };

  // ---- questions about one person, and fields that do not exist
  if (/ who (?:is|earns?|makes|has|gets) | name of | names of | list (?:of )?(?:all )?(?:employees|people) | employee (?:id|number) | highest paid person /.test(t) && !/ who (?:is|are) (?:leaving|joining) /.test(t)) {
    return { report: null, said, back: { ask: 'I do not show single people. Would a group help?', why: 'Every report here needs at least ten people behind each number, so nobody can be singled out.', choices: [choice('Average pay by job', { measure: 'pay', rows: 'job' }), choice('Average pay by department', { measure: 'pay', rows: 'department' }), choice('People by job', { rows: 'job' })] } };
  }
  for (const [re, head, why] of NOT_HERE) if (has(t, re) && !(re.startsWith('gender') && / men in black /.test(t))) return { report: null, said, back: { ask: `${head}. What decision is the number for?`, why, choices: [choice('People by department', {}), choice('People by age', { rows: 'age' }), choice('People by education', { rows: 'education' })] } };

  // ---- what to measure
  const older = / (?:over|above|older than|aged) (?:the age of )?(?:60|sixty) | 60 (?:and|or) (?:over|older|more) | close to retirement | near retirement | can retire | old(?:er)? (?:people|staff|workers) /.test(t);
  const young = / (?:under|below|younger than) (?:the age of )?(?:30|thirty) | young(?:er)? (?:people|staff|workers) /.test(t);
  const share = / (?:share|percent|percentage|proportion|ratio|rate|part) /.test(t) || /%/.test(text);
  const manager = / (?:managers?|supervisors?) /.test(t);
  const known = [];
  if (/ (?:turnover|attrition|retention) /.test(t)) { r.measure = 'turnover'; known.push('m'); }
  else if (/ (?:left|leaves?|leaving|leavers?|quit|quits|quitting|resign(?:ed|s|ations?)?|retired|retirements?|retire|laid off|layoffs?|job cuts|dismissed|separations?|terminations?|exits?) /.test(t) && !/ (?:can|close to|near|could) retire/.test(t) && !/ close to retirement | near retirement /.test(t)) {
    r.measure = 'left'; known.push('m');
    if (/ (?:quit|quits|quitting|resign(?:ed|s|ations?)?) /.test(t)) set(r, 'reason', ['Quit']);
    if (/ (?:retired|retirements?|retire) /.test(t)) set(r, 'reason', ['Retired']);
    if (/ (?:laid off|layoffs?|job cuts) /.test(t)) set(r, 'reason', ['Job cuts']);
  } else if (/ (?:joined|join|joining|joiners?|hired|hires?|hiring|recruited|starters?|newcomers?|started) /.test(t)) { r.measure = 'joined'; known.push('m'); }
  else if (/ (?:pay|paid|salary|salaries|earn|earns|earnings|wages?|compensation|income) /.test(t)) { r.measure = 'pay'; known.push('m'); }
  else if (share && manager) { r.measure = 'managers'; known.push('m'); }
  else if (older && (share || / most | highest | many of /.test(t))) { r.measure = 'older'; known.push('m'); if (!share) said.push({ text: 'I show the share of people aged 60 and over. A large job always has more of them in numbers.', change: { label: 'Show the number instead', patch: { measure: 'people', filters: [{ field: 'age', values: band(60, 99) }] } } }); }
  else if (young && share) { r.measure = 'young'; known.push('m'); }
  else if (/ (?:how many|number of|count|people|headcount|employees|staff|workforce|workers|colleagues|personnel) /.test(t)) known.push('m');

  // ---- by what
  const asks = [];
  const lead = '(?:by|per|for each|for every|in each|in every|at each|across|between|each|every|which|what|over)';
  for (const [field, re] of BY) {
    const m = new RegExp(` ${lead} (?:the )?(?:largest |biggest |different )?(?:${re})(?= )`).exec(t) ?? new RegExp(` ${lead} [a-z ]{3,30} and (?:by )?(?:${re})(?= )`).exec(t);
    if (m && !asks.some((a) => a.field === field) && !(field === 'job' && asks.some((a) => a.field === 'family' && a.from === m.index)) && !(field === 'service' && / social security | service in /.test(t) && !/ by (?:years of |length of )?service /.test(t))) asks.push({ field, from: m.index, at: m.index + m[0].length });
  }
  asks.sort((a, b) => a.at - b.at);
  if (/ why /.test(t) && r.measure === 'left' && !asks.some((a) => a.field === 'reason')) asks.unshift({ field: 'reason', at: 0 });
  if (/ where /.test(t) && !asks.length) asks.push({ field: 'state', at: 0 });
  if (/ (?:over time|trend|develop(?:ed|ment)?) /.test(t) && (r.measure === 'left' || r.measure === 'joined') && !asks.some((a) => a.field === 'month')) asks.push({ field: 'month', at: 999 });
  if (/ compare /.test(t) && !asks.length) asks.push({ field: 'department', at: 0 });

  // ---- only for whom
  const byField = (f) => asks.some((a) => a.field === f);
  for (const [code, re] of Object.entries(DEPARTMENTS)) if (has(t, re) && !(code === 'ED' && byField('education'))) set(r, 'department', [NAMES.ag[code]]);
  const u = units.find(([, name]) => t.includes(` ${name} `));
  if (u) { r.filters = r.filters.filter((f) => f.field !== 'department'); set(r, 'unit', [u[0]]); }
  const known2 = Object.entries(JOBS).filter(([, re]) => has(t, re));
  for (const [code] of known2) if (NAMES.job[code]) set(r, 'job', [code]);
  if (!known2.length) { const j = jobNames.find(([, name]) => t.includes(` ${name} `)); if (j) set(r, 'job', [j[0]]); }
  if (!r.filters.some((f) => f.field === 'job')) for (const [code, re] of Object.entries(FAMILIES)) if (has(t, re)) set(r, 'family', [code.padStart(2, '0')]);
  for (const [code, name] of states) if (t.includes(` ${name} `) && !(name === 'washington' && / washington dc /.test(t))) { set(r, 'state', [code]); break; }
  if (/ washington dc | dc /.test(t)) set(r, 'state', ['DC']);
  if (manager && r.measure !== 'managers' && !byField('role')) set(r, 'role', ['Manager']);
  const range = / (?:between|from|aged) (\d\d) (?:and|to) (\d\d) /.exec(t);
  if (range) set(r, 'age', band(Number(range[1]), Number(range[2]) + 1));
  else if (older && r.measure !== 'older') set(r, 'age', band(60, 99));
  else if (young && r.measure !== 'young') set(r, 'age', band(0, 30));
  else if (!older && !young) { const over = / (?:over|above|older than) (?:the age of )?(\d\d) /.exec(t); const under = / (?:under|below|younger than) (?:the age of )?(\d\d) /.exec(t); if (over) set(r, 'age', band(Math.ceil(Number(over[1]) / 5) * 5, 99)); if (under) set(r, 'age', band(0, Number(under[1]))); }
  if (/ (?:doctorate|phd|phds) /.test(t)) set(r, 'education', ['Doctorate']);
  if (/ (?:permanent) /.test(t) && !byField('contract')) set(r, 'contract', ['Permanent, full-time']);
  if (/ (?:temporary|temps?) /.test(t) && !byField('contract')) set(r, 'contract', ['Temporary or part-time']);
  if (/ part.?time /.test(t) && !byField('hours')) set(r, 'hours', ['Part-time or on call']);

  // ---- when
  const mv = r.measure === 'left' || r.measure === 'joined';
  if (/ (?:three|3) years | 36 months /.test(t)) r.period = 'three';
  if (mv && / (?:in|during|last|this) (?:october|month) /.test(t)) r.period = 'month';
  if (!mv && / october 2025 | a year ago | last year /.test(t)) r.date = '202510';
  if (!mv && / september(?: 2026)? /.test(t)) r.date = '202609';
  const year = / (?:in|during|for|since) (20\d\d) /.exec(t);

  // ---- put it together
  if (asks.length) r.rows = asks[0].field;
  if (asks.length > 1) r.cols = asks[1].field;
  if (r.rows === 'month' && r.cols) [r.rows, r.cols] = [r.rows, r.cols];
  else if (r.cols === 'month') [r.rows, r.cols] = ['month', r.rows];
  const single = asks.length === 0;
  if (single) {
    const d = r.filters.find((f) => f.field === 'department');
    r.rows = d && d.values.length === 1 ? 'unit' : r.filters.some((f) => f.field === 'unit' || f.field === 'job' || f.field === 'family') ? (r.filters.some((f) => f.field === 'department' || f.field === 'unit') ? 'age' : 'department') : 'department';
    if (d && d.values.length > 1) r.rows = 'department';
  }

  // ---- questions back, when a request can mean two things
  if (!known.length && !asks.length && !r.filters.length) return { report: null, said, back: { ask: 'I am not sure what you want to count. Which of these is closest?', why: 'A clear question saves both of us a second round.', choices: [choice('How many people work here', {}), choice('Who joined', { measure: 'joined' }), choice('Who left, and why', { measure: 'left', rows: 'reason' }), choice('What people earn', { measure: 'pay' })] } };
  if (r.measure === 'turnover' && [r.rows, r.cols].some((f) => f === 'reason' || f === 'month')) {
    const f = [r.rows, r.cols].includes('reason') ? 'reason' : 'month';
    return { report: null, said, back: { ask: f === 'reason' ? 'Turnover has no reason. Do you want the number of leavers by reason?' : 'Turnover needs twelve months. Do you want the number of leavers for each month?', why: f === 'reason' ? 'Turnover divides the people who left by the people who work here. People who are still here have no reason for leaving.' : 'In a single month the number jumps with the season, so it is easy to read too much into it. The dashboard shows it for twelve months at a time.', choices: [choice(`Leavers by ${f}`, { measure: 'left', rows: f, filters: r.filters }), choice('Turnover by department', { measure: 'turnover', rows: 'department', filters: r.filters.filter((x) => x.field !== 'reason') })] } };
  }
  if (year && Number(year[1]) < 2026) return { report: null, said, back: { ask: `Which twelve months do you mean with ${year[1]}?`, why: 'Many HR teams use a financial year that does not start in January, so I would rather ask.', choices: mv ? [choice('The last 12 months, to October 2026', { ...r, period: 'year' }), choice('November 2024 to October 2025', { ...r, period: 'before' }), choice('The last 36 months, month by month', { ...r, period: 'three', rows: 'month', cols: '' })] : [choice('Headcount in October 2025', { ...r, date: '202510' }), choice('Headcount in October 2026', { ...r, date: '202610' })] } };

  // ---- say every guess
  if (r.measure === 'people' && !r.filters.some((f) => f.field === 'contract')) said.push({ text: 'I counted everybody in the file, permanent and temporary.', change: { label: 'Only permanent, full-time staff', patch: { filters: [...r.filters, { field: 'contract', values: ['Permanent, full-time'] }] } } });
  if (mv && r.period === 'year') said.push({ text: 'I took the last twelve months, November 2025 to October 2026.', change: { label: 'Take 36 months', patch: { period: 'three' } } });
  if (r.measure === 'left' && (r.filters.some((f) => f.field === 'department' && f.values.some((v) => v === 'Army' || v === 'Air Force')) || r.rows === 'department')) said.push({ text: 'The Army and the Air Force sent almost no leaving records since August 2026, so their numbers are too low.' });
  if (r.measure === 'pay') said.push({ text: 'The average uses only records that show pay. The publisher hides pay for about half of them, mostly in defense and security.' });
  if (r.measure === 'turnover') said.push({ text: 'Turnover counts everybody who left, also people who moved to another agency or retired.' });
  if (single && known.length) said.push({ text: `You did not say how to split the number, so I show it by ${FIELDS[r.rows].label.toLowerCase()}.` });
  back = null;
  return { report: tidy(r), said, back };
}

/** Applies a choice to a new report. */
export const answerWith = (change) => tidy({ ...fresh(), ...change });
export { MEASURES, PERIODS };
