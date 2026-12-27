// Finds the lines of a job ad for which this site has a proof. It looks for words. It does not judge.
const clean = (line) => line.replace(/^[\s•·▪◦*\-–—\d.)]+/, '').replace(/\s+/g, ' ').trim();
/** One requirement in each line: ads use lines, bullet points and long sentences. */
export function lines(text) {
  return String(text).split(/\r?\n|(?<=[a-z)])[;•▪]\s+|(?<=[a-z)]{2}[.!?])\s+(?=[A-Z])/).map(clean).filter((l) => l.length > 3);
}
const heading = (l) => /:$/.test(l) || (l.split(' ').length <= 5 && !/[.,;]$/.test(l) && /^[A-Z]/.test(l) && /^(what|who|about|your|our|why|key|main|the role|job|minimum requirements|requirements|responsibilities|qualifications|benefits|skills)\b/i.test(l));
export function match(text, skills) {
  const rules = skills.map((s) => new RegExp(`(?<![a-z])(?:${s.words})`, 'gi'));
  const found = [];
  const open = [];
  for (const [k, line] of lines(text).entries()) {
    if (heading(line) || (k === 0 && line.split(' ').length < 7)) continue; // the first short line is the title of the job
    const hits = rules.map((r, i) => ({ i, score: [...line.matchAll(r)].reduce((a, m) => a + m[0].trim().length, 0) * (skills[i].weight ?? 1) })).filter((h) => h.score > 0).sort((a, b) => b.score - a.score || a.i - b.i);
    if (hits.length) found.push({ line, skills: hits.slice(0, 3).map((h) => h.i) });
    else if (line.split(' ').length > 2) open.push(line); // a single word without a match is a place or a heading
  }
  return { found, open };
}
