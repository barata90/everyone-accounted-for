// Words for numbers. Every sentence that the pages write by themselves goes through here.
import { words } from './touch.js';

const f0 = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });
const f1 = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 });
export const n = (v) => f0.format(v);
export const one = (v) => f1.format(v);
export const sign = (v) => (v > 0 ? `+${n(v)}` : v < 0 ? `−${n(-v)}` : '0');
export const pct = (v, d = 0) => (v > 0 && v < 0.005 && d === 0 ? 'less than 1%' : `${(v * 100).toFixed(d)}%`);
export const many = (v, word, words = `${word}s`) => `${n(v)} ${v === 1 ? word : words}`;
/** A count that the files keep back, because fewer than ten people stand behind it. */
export const few = (v) => (v === null || v === undefined ? 'fewer than 10' : n(v));
export const people = (v) => many(v, 'person', 'people');
export const usd = (v) => `$${n(v)}`;
export const hours = (h) => (h < 1 ? `${Math.max(1, Math.round(h * 60))} minutes` : h < 48 ? `${one(h)} hours` : `${one(h / 24)} days`);
export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
/** 202609 becomes September 2026. */
export const month = (ym) => `${MONTHS[Number(String(ym).slice(4, 6)) - 1]} ${String(ym).slice(0, 4)}`;
export const short = (ym) => `${MONTHS[Number(String(ym).slice(4, 6)) - 1].slice(0, 3)} ${String(ym).slice(0, 4)}`;
export const before = (ym) => { const [y, m] = [Number(String(ym).slice(0, 4)), Number(String(ym).slice(4, 6))]; return m === 1 ? `${y - 1}12` : `${y}${String(m - 1).padStart(2, '0')}`; };
export const list = (a) => (a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`);
export const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
export const $ = (q, from = document) => from.querySelector(q);
export const $$ = (q, from = document) => [...from.querySelectorAll(q)];
export const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const kept = new Map();
export const json = (url) => {
  if (!kept.has(url)) kept.set(url, fetch(url).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${url}: ${r.status}`)))).catch((e) => { kept.delete(url); throw e; }));
  return kept.get(url);
};
/** Notes on this device only. A private window may refuse, and then nothing is kept. */
export const keep = {
  get(k, other) { try { return JSON.parse(localStorage.getItem(k)) ?? other; } catch { return other; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* nothing is kept */ } },
};
let touched = 0; // when the visitor last clicked, typed or moved something
for (const e of ['click', 'input', 'change', 'keydown']) globalThis.addEventListener?.(e, () => { touched = performance.now(); }, true);
const told = new WeakMap();
const TURN = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M16.2 8.2A6.6 6.6 0 0 0 4 7.1M3.8 11.8A6.6 6.6 0 0 0 16 12.9M4 3.2v3.9h3.9M16 16.8v-3.9h-3.9" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>';
/**
 * Fills an answer badge: the main point, the reasons, what to do, and how the text was made.
 * The badge also says what it is: a text that the page writes by itself from the numbers, and writes again after every click.
 * With `data-fixed` the text was written before, and only the choice follows the click. Then the badge does not claim more.
 */
export function answer(box, { kind = 'out', title, lines = [], todo = '', how = '' }) {
  const act = box.dataset.act ?? 'Click a number';
  const now = told.has(box) && touched > told.get(box); // is this the reply to something that the visitor did?
  const fixed = 'fixed' in box.dataset;
  const made = fixed ? (now ? 'This explains what you clicked.' : 'This card explains what you click.') : now ? 'Written a moment ago, from the numbers that you chose.' : 'The page writes this text by itself, from the numbers.';
  told.set(box, performance.now());
  box.className = `answer ${kind}`;
  box.innerHTML = `<p class="auto">${TURN}<span>${fixed ? 'Explanation' : 'Automatic explanation'}</span><span class="state">${now ? 'Just changed' : 'Try a click'}</span></p><h2>${esc(title)}</h2>${lines.filter(Boolean).map((l) => (Array.isArray(l) ? `<ul>${l.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : `<p>${esc(l)}</p>`)).join('')}${todo ? `<p class="do">${esc(todo)}</p>` : ''}${how ? `<p class="how">${esc(how)}</p>` : ''}<p class="self">${made} ${esc(act)} ${now ? 'again and it changes again.' : 'and it changes.'}</p>`;
  words(box);
  if (now && !calm()) { void box.offsetWidth; box.classList.add('told'); }
}
export async function copy(text, button) {
  const old = button.textContent;
  try { await navigator.clipboard.writeText(text); button.textContent = 'Copied'; } catch { button.textContent = 'Copying is blocked here'; }
  setTimeout(() => { button.textContent = old; }, 1800);
}
