// Small charts in SVG. Each mark can be clicked or reached with the keyboard, and every click has an answer.
import { esc } from './say.js';

export const C = { in: '#09a198', out: '#553cac', move: '#ce7c11', miss: '#dd1b51', stay: '#cfc5da', ink: '#2b1840', soft: '#72657f', line: '#e6deec' };
export const width = (box, most = 1240) => Math.max(280, Math.min(most, box.clientWidth || most));

/** Puts a drawing into its box and connects clicks, keys and the note beside the pointer. */
export function mount(box, svg, { pick, tip } = {}) {
  box.classList.add('chart');
  const focus = document.activeElement?.closest?.('[data-i]') && box.contains(document.activeElement) ? document.activeElement.dataset.i : null;
  box.innerHTML = svg;
  if (focus !== null) box.querySelector(`[data-i="${CSS.escape(focus)}"]`)?.focus({ preventScroll: true });
  box.onclick = (e) => { const m = e.target.closest('[data-i]'); if (m && pick) pick(m.dataset.i); };
  box.onkeydown = (e) => { const m = e.target.closest('[data-i]'); if (m && pick && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); pick(m.dataset.i); } };
  if (!tip) return;
  let note = null;
  box.onpointermove = (e) => {
    const m = e.target.closest('[data-i]');
    const text = m && e.pointerType !== 'touch' ? tip(m.dataset.i) : '';
    if (!text) { note?.remove(); note = null; return; }
    note ??= box.appendChild(Object.assign(document.createElement('div'), { className: 'tip' }));
    if (note.dataset.t !== text) { note.innerHTML = text; note.dataset.t = text; }
    const b = box.getBoundingClientRect();
    note.style.left = `${Math.max(0, Math.min(e.clientX - b.left + 14, b.width - note.offsetWidth))}px`;
    note.style.top = `${e.clientY - b.top + 18}px`;
  };
  box.onpointerleave = () => { note?.remove(); note = null; };
}

export function onResize(draw) {
  let [last, wait] = [innerWidth, 0];
  addEventListener('resize', () => { if (innerWidth === last) return; last = innerWidth; clearTimeout(wait); wait = setTimeout(draw, 120); });
}

/** Headcount before, every reason for a change, headcount after. One row for each step. */
export function walk(box, steps, { picked = null, pick, fmt }) {
  const w = width(box);
  const narrow = w < 620;
  const labelW = narrow ? 0 : Math.min(350, w * 0.42);
  const valueW = 104;
  const plot = w - labelW - valueW;
  const rowH = narrow ? 54 : 44;
  const bar = 20;
  let run = 0;
  const at = steps.map((s) => { const from = s.level ? 0 : run; run = s.level ? s.v : run + s.v; return [from, run]; });
  const seen = at.flatMap(([a, b], i) => (steps[i].level ? [b] : [a, b])).filter((v) => v > 0);
  const [lo, hi] = [Math.min(...seen), Math.max(...seen)];
  const low = (hi - lo) / hi > 0.6 ? 0 : Math.max(0, lo - Math.max((hi - lo) * 0.45, hi * 0.0005));
  const x = (v) => labelW + ((Math.max(v, low) - low) / Math.max(1, hi - low)) * plot;
  const g = steps.map((s, i) => {
    const y = i * rowH;
    const by = narrow ? y + 26 : y + (rowH - bar) / 2;
    const [a, b] = s.level ? [labelW, x(at[i][1])] : [x(Math.min(...at[i])), x(Math.max(...at[i]))];
    const ty = narrow ? y + 17 : y + rowH / 2 + 6;
    const next = i < steps.length - 1 ? `<path d="M${x(at[i][1]).toFixed(1)} ${by + bar}V${(narrow ? y + rowH + 26 : y + rowH + (rowH - bar) / 2).toFixed(1)}" stroke="${C.ink}" stroke-opacity=".35"/>` : '';
    return `<g class="hit" data-i="${i}" tabindex="0" role="button" aria-label="${esc(`${s.label} ${fmt(s)}`)}" opacity="${picked === null || picked === i || s.level ? 1 : 0.45}"><rect x="0" y="${y}" width="${w}" height="${rowH}" fill="${picked === i ? '#fff1e6' : 'transparent'}" class="ring" rx="6"/><text x="6" y="${ty}" font-size="${narrow ? 15.5 : 16.5}" font-weight="${s.level ? 700 : 480}">${esc(s.label)} </text>${s.v || s.level ? `<rect x="${a.toFixed(1)}" y="${by}" width="${Math.max(2.5, b - a).toFixed(1)}" height="${bar}" rx="4" fill="${s.color}"/>` : ''}${s.level && low > 0 ? `<path d="M${labelW + 12} ${by - 2}l6 12l-6 12" fill="none" stroke="#fff" stroke-width="3.5"/>` : ''}${next}<text x="${w - 6}" y="${ty}" text-anchor="end" font-size="16.5" font-weight="680">${fmt(s)}</text></g>`;
  }).join('');
  mount(box, `<svg viewBox="0 0 ${w} ${rowH * steps.length}" height="${rowH * steps.length}">${g}</svg>`, { pick: (i) => pick(Number(i)) });
  return low;
}

const ruler = document.createElement('canvas').getContext('2d');
/** Splits a name into at most two lines, measured in the bold letters of a chosen bar, so that nothing moves after a click. */
function twoLines(text, room) {
  ruler.font = '680 16px Mona, system-ui, sans-serif';
  const fits = (t) => ruler.measureText(t).width <= room;
  if (fits(text)) return [text];
  const words = text.split(' ');
  let first = words.shift();
  while (words.length && fits(`${first} ${words[0]}`)) first += ` ${words.shift()}`;
  let rest = words.join(' ');
  if (!fits(rest)) { while (rest && !fits(`${rest}…`)) rest = rest.slice(0, -1); rest = `${rest.trimEnd()}…`; }
  return [first, rest];
}
/** Ranked bars with the value at the end. */
export function bars(box, items, { picked = null, pick, fmt, color = C.out, labelShare = 0.4, labelMax = 330, tip, most }) {
  const w = width(box);
  const narrow = w < 520;
  const labelW = narrow ? 0 : Math.min(labelMax, w * labelShare);
  const valueW = 92;
  const max = most ?? Math.max(...items.map((d) => d.v), 1e-9);
  let y = 0;
  const g = items.map((d, i) => {
    const name = twoLines(d.label, narrow ? w - 12 : labelW - 16);
    const rowH = (narrow ? 50 : 36) + (name.length - 1) * 19;
    const by = narrow ? y + 24 + (name.length - 1) * 19 : y + rowH / 2 - 9;
    const top = narrow ? y + 17 : y + rowH / 2 + 6 - (name.length - 1) * 9.5;
    const len = Math.max(d.v > 0 ? 2.5 : 0, (d.v / max) * (w - labelW - valueW));
    const row = `<g class="hit" data-i="${i}" tabindex="0" role="button" aria-label="${esc(`${name.join(' ')} ${fmt(d.v, d)}`)}"><rect class="ring" x="0" y="${y + 1}" width="${w}" height="${rowH - 2}" rx="6" fill="${picked === i ? '#fff1e6' : 'transparent'}"/><text font-size="16" font-weight="${picked === i ? 680 : 480}">${name.map((t, k) => `<tspan x="6" y="${top + k * 19}">${esc(t)} </tspan>`).join('')}</text><rect x="${labelW}" y="${by}" width="${len.toFixed(1)}" height="18" rx="4" fill="${d.color ?? color}" opacity="${picked === null || picked === i ? 1 : 0.5}"/><text x="${(labelW + len + 8).toFixed(1)}" y="${by + 14.5}" font-size="16" font-weight="640">${fmt(d.v, d)}</text></g>`;
    y += rowH;
    return row;
  }).join('');
  mount(box, `<svg viewBox="0 0 ${w} ${y}" height="${y}">${g}</svg>`, { pick: (i) => pick?.(Number(i)), tip: tip && ((i) => tip(items[i])) });
}

const nice = (v) => { const e = 10 ** Math.floor(Math.log10(v)); return [1, 2, 2.5, 5, 10].map((k) => k * e).find((k) => k >= v) ?? v; };
export function ticks(lo, hi, count = 4) { const step = nice((hi - lo || 1) / count); const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-6; v += step) out.push(v); return out; }

/** One or more lines over time. A point can be clicked; `marks` puts a dot on points that need a look. */
export function lines(box, xs, series, { height = 300, picked = null, pick, fmt, xLabel, from0 = false, marks = [], tip, lo: givenLo, hi: givenHi, name = 'Line chart' }) {
  const w = width(box);
  const [L, R, T, B] = [w < 560 ? 52 : 66, 14, 14, 30];
  const all = series.flatMap((s) => s.v).filter((v) => v !== null && Number.isFinite(v));
  const hi = givenHi ?? Math.max(...all);
  const lo = givenLo ?? (from0 ? 0 : Math.min(...all) - (hi - Math.min(...all)) * 0.08);
  const X = (i) => L + (i / Math.max(1, xs.length - 1)) * (w - L - R);
  const Y = (v) => T + (1 - (v - lo) / (hi - lo || 1)) * (height - T - B);
  const grid = ticks(lo, hi, 4).map((v) => `<path d="M${L} ${Y(v).toFixed(1)}H${w - R}" stroke="${C.line}"/><text x="${L - 9}" y="${(Y(v) + 5).toFixed(1)}" text-anchor="end" font-size="14" fill="${C.soft}" style="fill:${C.soft}">${fmt(v)}</text>`).join('');
  const every = Math.ceil(xs.length / Math.max(2, Math.floor((w - L) / 118)));
  const labels = xs.map((x, i) => ((xs.length - 1 - i) % every === 0 ? `<text x="${X(i).toFixed(1)}" y="${height - 8}" text-anchor="${i === xs.length - 1 ? 'end' : 'middle'}" font-size="14" style="fill:${C.soft}">${xLabel(x)}</text>` : '')).join('');
  const paths = series.map((s) => { let d = ''; let on = false; s.v.forEach((v, i) => { if (v === null || !Number.isFinite(v)) { on = false; return; } d += `${on ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`; on = true; }); return `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.thin ? 1.6 : 2.4}" stroke-linejoin="round" ${s.dash ? 'stroke-dasharray="6 5"' : ''}/>`; }).join('');
  const dots = marks.map((m) => `<circle cx="${X(m.i).toFixed(1)}" cy="${Y(m.v).toFixed(1)}" r="5.5" fill="${m.color}" stroke="#fff" stroke-width="2"/>`).join('');
  const sel = picked === null ? '' : `<path d="M${X(picked).toFixed(1)} ${T}V${height - B}" stroke="${C.ink}" stroke-width="1.5"/>${series.map((s) => (s.v[picked] === null || !Number.isFinite(s.v[picked]) ? '' : `<circle cx="${X(picked).toFixed(1)}" cy="${Y(s.v[picked]).toFixed(1)}" r="6.5" fill="${s.color}" stroke="#fff" stroke-width="2.5"/>`)).join('')}`;
  const slot = (w - L - R) / Math.max(1, xs.length - 1);
  const hits = xs.map((x, i) => `<rect class="hit" data-i="${i}" x="${(X(i) - slot / 2).toFixed(1)}" y="${T}" width="${Math.max(1, slot).toFixed(1)}" height="${height - T - B}" fill="transparent"/>`).join('');
  mount(box, `<svg viewBox="0 0 ${w} ${height}" height="${height}" role="img" aria-label="${esc(name)}">${grid}${labels}${paths}${dots}${sel}${hits}</svg>`, { pick: (i) => pick?.(Number(i)), tip: tip && ((i) => tip(Number(i))) });
}
