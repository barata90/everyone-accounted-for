// How a person is found again in the next month: eight rounds, one bar for each.
import Q from '../public/data/quality.json';
import { bars, C, onResize } from './lib/draw.js';
import { $, answer, n, pct } from './lib/say.js';

const word = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth'];
const later = Q.rounds.map((r, i) => ({ ...r, i })).slice(1); // the first round finds nine out of ten people, and the text above says so
let at = 3;
function draw() {
  bars($('#rounds'), later.map((r) => ({ label: `${word[r.i]} round`, v: r.n, color: r.i === 4 ? C.move : C.in })), { picked: at, fmt: n, labelMax: 150, pick: (i) => { at = i; draw(); } });
  const r = later[at];
  const share = r.n / Q.followed;
  answer($('#round-said'), { kind: r.i === 4 ? 'move' : 'in', title: `${n(r.n)} people in the ${word[r.i].toLowerCase()} round`, lines: [r.why, `That is ${pct(share, share < 0.01 ? 2 : 1)} of the ${n(Q.followed)} people who were followed from August to September 2026.`], todo: r.i === 4 ? 'Each of them is shown as a move, never as one person leaving and another one joining.' : r.i === 7 ? 'The weakest evidence. It concerns fewer than one person in a thousand.' : 'The date that counts for service is the same in every round. It rarely changes.' });
}
draw();
onResize(draw);
