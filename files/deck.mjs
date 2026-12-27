// The training slides: six reasons why two headcounts differ. One hour, with notes for the person who gives it.
//
//   cd files && npm install && node deck.mjs
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const require = createRequire(process.env.PPTX_HOME ? `${process.env.PPTX_HOME}/` : import.meta.url);
const pptxgen = require('pptxgenjs');
const JSZip = createRequire(require.resolve('pptxgenjs'))('jszip');
const site = path.resolve(import.meta.dirname, '../site/public');
const T = JSON.parse(fs.readFileSync(`${site}/data/training.json`, 'utf8'));
const OUT = `${site}/files/training-deck.pptx`;

const COLORS = { dk1: '2B1840', lt1: 'FFFFFF', dk2: '564569', lt2: 'F7F3FA', accent1: '553CAC', accent2: '09A198', accent3: 'CE7C11', accent4: 'DD1B51', accent5: 'FFD0AE', accent6: 'CFC5DA', hlink: '553CAC', folHlink: '564569' };
const HUE = { move: 'accent3', miss: 'accent4', out: 'accent1', in: 'accent2', stay: 'dk2' };
const pres = new pptxgen();
const C = pres.SchemeColor;
const scheme = { accent1: C.accent1, accent2: C.accent2, accent3: C.accent3, accent4: C.accent4, dk2: C.text2 };
pres.layout = 'LAYOUT_WIDE';
pres.theme = { headFontFace: 'Arial', bodyFontFace: 'Arial' };
Object.assign(pres, { title: 'Six reasons why two headcounts differ', author: 'Amrin Barata', company: 'Everyone Accounted For', subject: 'Training for HR and reporting teams, one hour' });

// ---- frames
const title = { placeholder: { options: { name: 'title', type: 'title', x: 0.7, y: 0.45, w: 11.9, h: 1.15, fontSize: 32, bold: true, color: C.text1, align: 'left', valign: 'top', margin: 0 }, text: '' } };
const number = { x: 12.1, y: 6.95, w: 0.6, h: 0.3, fontSize: 11, color: C.text2, align: 'right' };
const foot = { text: { text: 'Six reasons why two headcounts differ', options: { x: 0.7, y: 6.95, w: 7, h: 0.3, fontSize: 11, color: C.text2, margin: 0 } } };
const left = (h = 4.9) => ({ placeholder: { options: { name: 'body', type: 'body', x: 0.7, y: 1.85, w: 5.2, h, fontSize: 17, color: C.text1, align: 'left', valign: 'top', margin: 0 }, text: '' } });
pres.defineSlideMaster({ title: 'Opening', background: { color: C.accent5 }, objects: [{ placeholder: { options: { name: 'title', type: 'title', x: 0.8, y: 0.9, w: 11.4, h: 2.1, fontSize: 54, bold: true, color: C.text1, align: 'left', valign: 'top', margin: 0 }, text: '' } }, { placeholder: { options: { name: 'body', type: 'body', x: 0.8, y: 3.1, w: 10.5, h: 0.9, fontSize: 22, color: C.text1, align: 'left', valign: 'top', margin: 0 }, text: '' } }] });
pres.defineSlideMaster({ title: 'Text and picture', background: { color: C.background1 }, objects: [title, left(), foot], slideNumber: number });
pres.defineSlideMaster({ title: 'Title only', background: { color: C.background1 }, objects: [title, foot], slideNumber: number });
pres.defineSlideMaster({ title: 'Closing', background: { color: C.text1 }, objects: [{ placeholder: { options: { name: 'title', type: 'title', x: 0.8, y: 0.7, w: 11.6, h: 1.2, fontSize: 38, bold: true, color: C.background1, align: 'left', valign: 'top', margin: 0 }, text: '' } }] });

// ---- parts
const badge = (s, x, y, color, w = 0.34) => {
  const h = w * 1.28;
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: w * 0.16, fill: { color: C.background1 }, line: { color: C.text1, width: 1.25 }, objectName: 'Badge' });
  s.addShape(pres.ShapeType.rect, { x: x + 0.012, y: y + h * 0.1, w: w - 0.024, h: h * 0.2, fill: { color }, line: { type: 'none' }, objectName: 'Badge colour' });
};
const say = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontSize: 16, color: C.text1, align: 'left', valign: 'top', ...o });
const card = (s, x, y, w, h, color = C.background2) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.12, fill: { color }, line: { type: 'none' }, objectName: 'Card' });
const slide = (name, sectionTitle, text, notes) => { const s = pres.addSlide({ masterName: name, sectionTitle }); s.addText(text, { placeholder: 'title' }); s.addNotes(notes); return s; };
const n = (v) => new Intl.NumberFormat('en-US').format(v);

// ---- opening
pres.addSection({ title: 'Start' });
{
  const s = slide('Opening', 'Start', 'Why do two headcounts differ?', 'Welcome, 2 minutes\nSay who you are and why you give this training. Then ask the group: who has ever seen two different headcounts for the same month? Count the hands aloud.\n\nSay: today we use real numbers from two million real records. Nobody is named.\n\nYou need: this file, a screen, the page Training on the site, and one sheet of paper for each person.');
  s.addText('Training for HR and reporting teams. One hour, with real months.', { placeholder: 'body' });
  const kinds = [...Array(20).fill(C.accent1), ...Array(14).fill(C.accent4), ...Array(34).fill(C.accent4)];
  kinds.forEach((c, i) => badge(s, 0.8 + (i % 23) * 0.51, 4.75 + Math.floor(i / 23) * 0.68, i < 20 ? C.accent1 : i < 34 ? C.accent3 : c, 0.36));
}
{
  const s = slide('Title only', 'Start', 'After this hour you can do three things', 'Goals, 2 minutes\nRead the three goals. Ask each person to write down one report in which they have seen a strange number. We come back to it at the end.\n\nThe plan: 5 minutes start, 30 minutes for the six reasons, 20 minutes practice, 5 minutes for the first step of tomorrow.');
  [['Find the reason', 'You see a difference between two months and know where to look first.', C.accent3], ['Decide', 'You can say whether the number goes out, goes out with a note, or has to wait.', C.accent4], ['Ask well', 'You write a short question to the unit, and the answer comes on the same day.', C.accent2]].forEach(([a, b, c], i) => {
    const x = 0.7 + i * 4.05;
    card(s, x, 2, 3.8, 3.6);
    badge(s, x + 0.35, 2.35, c, 0.5);
    say(s, a, { x: x + 0.35, y: 3.25, w: 3.1, h: 0.45, fontSize: 22, bold: true });
    say(s, b, { x: x + 0.35, y: 3.8, w: 3.1, h: 1.5, fontSize: 16 });
  });
}
{
  const s = slide('Title only', 'Start', 'The sum is wrong by 15,624 people. Is that a mistake?', 'The puzzle, 4 minutes\nShow the sum slowly. Last month plus joined minus left should give this month. It does not.\n\nAsk: what would you write to a director who asks why? Take three answers. Do not correct them yet.\n\nThen say: every one of the missing people has a reason. In the next half hour we learn the six reasons that explain almost all of them.');
  [['End of August 2026', n(2024832), C.text1], ['Joined, with a record', `+${n(22163)}`, C.accent2], ['Left, with a record', `−${n(14350)}`, C.accent1], ['This should be September', n(2032645), C.text1], ['This is September', n(2017021), C.accent4]].forEach(([a, b, c], i) => {
    const y = 1.95 + i * 0.92 + (i > 2 ? 0.18 : 0);
    if (i > 2) card(s, 0.7, y - 0.12, 11.9, 0.86, i === 3 ? C.background2 : C.accent5);
    say(s, a, { x: 1, y, w: 6, h: 0.62, fontSize: 24, valign: 'middle' });
    say(s, b, { x: 7.2, y, w: 5, h: 0.62, fontSize: 32, bold: true, color: c, align: 'right', valign: 'middle' });
  });
}

// ---- the six reasons
pres.addSection({ title: 'Six reasons' });
const HEAD = { moved: 'People moved to another unit', late: 'A file arrived incomplete or late', unsent: 'Leaving records were not sent', lastday: 'They left on the last day of the month', corrected: 'The number was corrected later', definition: 'Two definitions of who counts' };
const NOTES = {
  moved: 'Ask first: did 12,825 people leave the Futures Command in one month? Then show the second pair of bars.\n\nTypical mistake: somebody reports high turnover for the old unit and strong hiring for the new one. Both are wrong.\n\nIn Workday: look at the transfer counts, and check the prompt Include Subordinate Organizations.',
  late: 'Say: a missing file looks exactly like people leaving. The difference is that they come back.\n\nAsk: how would you notice this on the first day, when nobody has come back yet? Answer: many people disappear at once from units with the same sender, and there are no leaving records.\n\nIn Workday: check that every feed has arrived before the report runs.',
  unsent: 'Compare this with the reason before. Here the file is complete, but the records about leaving are missing.\n\nWhy it matters: headcount is right, turnover is wrong. A director who sees a turnover of almost zero may stop a programme that is still needed.\n\nNote: fewer than ten records are never shown as an exact number, also not here.',
  lastday: 'This one surprises most people. The leaving record belongs to September. The person is still in the list of 30 September. So the headcount falls in October.\n\nAsk: does somebody whose last working day is 30 September count in the headcount of 30 September? Both answers are fine, but the whole company needs the same one.\n\nIn Workday there is a setting for it: Include Terminations on Period End Date.',
  corrected: 'Both numbers were right on the day they were made. Late corrections change old months.\n\nAsk: which number do you put into a yearly report? Answer: the newest one, with the date of the data next to it.\n\nIn Workday, the Number of Retroactive Periods decides how far back months can still change.',
  definition: 'Same day, same source, different number. One counts permanent full-time staff, the other one counts everybody.\n\nLet two people read the definitions of their own reports aloud. In most groups they differ in at least one word.\n\nThe word list gives one meaning for every term.',
};
T.lessons.forEach((l, i) => {
  const s = slide('Text and picture', 'Six reasons', `${i + 1}. ${HEAD[l.key]}`, `Reason ${i + 1}, 5 minutes\n${l.real}\n\n${NOTES[l.key]}`);
  s.addText([{ text: 'How you recognise it', options: { bold: true, breakLine: true } }, { text: l.see, options: { breakLine: true, paraSpaceAfter: 14 } }, { text: 'What to do', options: { bold: true, breakLine: true } }, { text: l.do }], { placeholder: 'body' });
  const hue = HUE[l.color];
  const rows = [...l.bars].reverse();
  card(s, 6.4, 1.75, 6.25, 4.75);
  say(s, l.key === 'definition' ? 'The scale starts at 260,000 people' : 'People', { x: 6.7, y: 1.95, w: 5.6, h: 0.3, fontSize: 12, color: C.text2 });
  s.addChart(pres.charts.BAR, [{ name: 'People', labels: rows.map(([a, v]) => (v === null ? `${a} (under 10)` : a)), values: rows.map(([, v]) => v ?? 0) }], {
    x: 6.6, y: 2.25, w: 5.9, h: 4.1, barDir: 'bar', barGapWidthPct: 55, chartColors: rows.map(([, v], k) => (({ moved: [0, 2], late: [1] }[l.key] ?? [0]).includes(k) ? COLORS[hue] : COLORS.accent6)),
    showLegend: false, showTitle: false, showValue: true, dataLabelFormatCode: '#,##0;;', dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelColor: COLORS.dk1, dataLabelFontFace: '+mn-lt', dataLabelPosition: 'outEnd',
    catAxisLabelFontSize: 13, catAxisLabelColor: COLORS.dk1, catAxisLabelFontFace: '+mn-lt', catAxisLineShow: false, valAxisHidden: true, valAxisMinVal: l.key === 'definition' ? 260000 : 0, valAxisMaxVal: Math.max(...rows.map(([, v]) => v ?? 0)) * (l.key === 'definition' ? 1.006 : 1.25), valGridLine: { style: 'none' }, catGridLine: { style: 'none' }, altText: l.real,
  });
});

// ---- practice
pres.addSection({ title: 'Practice' });
{
  const s = slide('Title only', 'Practice', 'Five steps find most reasons in ten minutes', 'The order, 3 minutes\nThe order saves time: the first steps are quick and explain the largest numbers.\n\nDo step 1 together with last month\'s number of one person in the room.');
  ['Compare the definitions and the dates of both reports', 'Look for units that grew or shrank by a fifth', 'Add up joined, left and moved for each of them', 'Count the leaving records of every large department', 'Send what is still open to the unit, with a number and a date'].forEach((x, i) => {
    const y = 1.95 + i * 0.92;
    s.addShape(pres.ShapeType.ellipse, { x: 0.75, y, w: 0.62, h: 0.62, fill: { color: C.text1 }, line: { type: 'none' }, objectName: 'Step' });
    say(s, String(i + 1), { x: 0.75, y, w: 0.62, h: 0.62, fontSize: 20, bold: true, color: C.background1, align: 'center', valign: 'middle' });
    say(s, x, { x: 1.7, y, w: 10.6, h: 0.62, fontSize: 21, valign: 'middle' });
  });
}
[0, 2, 5].forEach((k, i) => {
  const q = T.quiz[k];
  const s = slide('Title only', 'Practice', `Practice ${i + 1}: what happened here?`, `Practice ${i + 1}, 5 minutes\nTwo minutes in pairs, then one pair explains.\n\nThe answer: ${T.answers[q.a].toLowerCase()}. ${q.w}\n\nShow it on the site: ${q.l}`);
  say(s, q.t, { x: 0.7, y: 1.35, w: 11.8, h: 0.4, fontSize: 18, color: C.text2 });
  s.addTable(q.rows.map(([a, b]) => [{ text: a, options: { fontSize: 19, color: C.text1 } }, { text: b, options: { fontSize: 22, bold: true, align: 'right', color: C.text1 } }]), { x: 0.7, y: 2.05, w: 7, colW: [4.4, 2.6], rowH: 0.82, border: { type: 'solid', pt: 0.75, color: COLORS.accent6 }, fill: { color: C.background1 }, valign: 'middle', objectName: 'Numbers' });
  card(s, 8.2, 2.05, 4.45, 3.95, C.accent5);
  say(s, 'Which one is it?', { x: 8.55, y: 2.3, w: 3.8, h: 0.4, fontSize: 19, bold: true });
  s.addText(q.o.map((o, j) => ({ text: T.answers[o], options: { bullet: { type: 'alphaUcPeriod' }, breakLine: j < q.o.length - 1, paraSpaceAfter: 9 } })), { isTextBox: true, margin: 0, x: 8.55, y: 2.9, w: 3.8, h: 2.9, fontSize: 16, color: C.text1, valign: 'top' });
});

// ---- decide and ask
pres.addSection({ title: 'Decide and ask' });
{
  const s = slide('Title only', 'Decide and ask', 'Three decisions, and silence is not one of them', 'Decide, 4 minutes\nThe limits come from 184 real months. In 171 of them the difference was within half a percent.\n\nAsk: what is worse for a leader, a number that comes a day later or a number that has to be taken back? Let the group discuss for one minute.');
  [['Publish', 'All checks are fine. The records explain the change within 0.5% of headcount.', 'The number and who is counted', C.accent2], ['Publish with a note', 'Something is open, but it does not change the picture. Between 0.5% and 1%.', 'The number and one clear sentence', C.accent3], ['Do not publish yet', 'More than 1% is open, or people are counted twice.', 'A message today: when it comes, and why', C.accent4]].forEach(([a, b, c, hue], i) => {
    const x = 0.7 + i * 4.05;
    card(s, x, 1.95, 3.8, 4.35);
    badge(s, x + 0.35, 2.25, hue, 0.5);
    say(s, a, { x: x + 0.35, y: 3.1, w: 3.15, h: 0.45, fontSize: 21, bold: true });
    say(s, b, { x: x + 0.35, y: 3.65, w: 3.15, h: 1.35 });
    say(s, 'Readers get', { x: x + 0.35, y: 5.05, w: 3.15, h: 0.3, fontSize: 13, color: C.text2 });
    say(s, c, { x: x + 0.35, y: 5.33, w: 3.15, h: 0.7, bold: true });
  });
}
{
  const s = slide('Title only', 'Decide and ask', 'A good question can be answered in one line', 'Ask, 4 minutes\nRead both messages aloud. Ask which one they would answer first.\n\nThe good question has a number, a month, two possible answers and a day. It never contains names of employees.\n\nExercise: each person rewrites the last question they sent to a unit.');
  [['This one waits for a week', 'Hello, your headcount looks strange this month. Can you please check and get back to me as soon as possible? Thank you.', C.background2], ['This one is answered today', 'In the file of October, 563 people of your unit are missing, and we have no leaving record for them. Did your file arrive complete, or did a group move to another unit? One line is enough. The report goes out on Thursday.', C.accent5]].forEach(([a, b, fill], i) => {
    const x = 0.7 + i * 6.1;
    card(s, x, 1.95, 5.8, 3.9, fill);
    say(s, a, { x: x + 0.4, y: 2.25, w: 5, h: 0.4, fontSize: 20, bold: true });
    say(s, b, { x: x + 0.4, y: 2.9, w: 5, h: 2.7, fontSize: 18 });
  });
}
{
  const s = slide('Title only', 'Decide and ask', 'Keep this page', 'Summary, 2 minutes\nHand out this page on paper. Ask the group to put it next to the screen for one month.\n\nReturn to the strange numbers that everybody wrote down at the start. Which of the six reasons fits?');
  s.addTable([['Reason', 'You see', 'You do'], ['Moved', 'One unit shrinks, another one grows by the same number', 'Show both in one line'], ['Late file', 'Many people gone at once, back a month later', 'Ask the sender, show the best estimate'], ['Records missing', 'People are gone, almost nobody has left', 'Wait with turnover'], ['Last day', 'Leavers in one month, the fall in the next', 'Agree on one rule'], ['Corrected', 'Two dates on two reports', 'Write the date of the data under it'], ['Definition', 'One number is always lower', 'Give the second one another name']].map((r, i) => r.map((text, j) => ({ text, options: { bold: i === 0 || j === 0, fontSize: 17, color: C.text1, fill: { color: i === 0 ? C.accent5 : C.background1 } } }))), { x: 0.7, y: 1.75, w: 11.9, colW: [2.5, 5.2, 4.2], rowH: 0.66, border: { type: 'solid', pt: 0.75, color: COLORS.accent6 }, valign: 'middle', objectName: 'Six reasons' });
}
{
  const s = slide('Closing', 'Decide and ask', 'Tomorrow morning', 'End, 3 minutes\nEach person says aloud which of the three steps they do first, and when.\n\nAfter one week, send a short message and ask: did you find a reason by yourself? After one month, ask for one page of the guide that was not clear, and correct it.\n\nAll material is on the site, on the page Training.');
  ['Write one sentence under your report that says who is counted', 'Do the eight practice cases on the page Training', 'Find one difference by yourself, and send one good question'].forEach((x, i) => {
    const y = 2.35 + i * 1.25;
    badge(s, 0.85, y, [C.accent2, C.accent3, C.accent4][i], 0.6);
    say(s, x, { x: 1.85, y: y + 0.02, w: 10.2, h: 0.75, fontSize: 25, color: C.background1, valign: 'middle' });
  });
}

// ---- write the file, and put the colours into its theme, so that they can be changed in one place
await pres.writeFile({ fileName: OUT });
const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
for (const name of Object.keys(zip.files).filter((f) => /^ppt\/theme\/theme\d+\.xml$/.test(f))) {
  const xml = await zip.file(name).async('string');
  const colours = Object.entries(COLORS).map(([k, v]) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`).join('');
  zip.file(name, xml.replace(/<a:clrScheme[\s\S]*?<\/a:clrScheme>/, `<a:clrScheme name="Badge">${colours}</a:clrScheme>`));
}
for (const name of Object.keys(zip.files).filter((f) => /^ppt\/charts\/chart\d+\.xml$/.test(f))) zip.file(name, (await zip.file(name).async('string')).replaceAll('<c:crossesAt val="autoZero"/>', '<c:crosses val="autoZero"/>'));
for (const name of Object.keys(zip.files).filter((f) => zip.files[f].dir)) delete zip.files[name]; // only files, no folder entries
fs.writeFileSync(OUT, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
console.log('training-deck.pptx written');
