// Words for numbers. Every sentence that the pages write by themselves goes through here.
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
/** Fills an answer badge: the main point, the reasons, what to do, and how the text was made. */
export function answer(box, { kind = 'out', title, lines = [], todo = '', how = '' }) {
  box.className = `answer ${kind}`;
  box.innerHTML = `<h2>${esc(title)}</h2>${lines.filter(Boolean).map((l) => (Array.isArray(l) ? `<ul>${l.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : `<p>${esc(l)}</p>`)).join('')}${todo ? `<p class="do">${esc(todo)}</p>` : ''}${how ? `<p class="how">${esc(how)}</p>` : ''}`;
}
export async function copy(text, button) {
  const old = button.textContent;
  try { await navigator.clipboard.writeText(text); button.textContent = 'Copied'; } catch { button.textContent = 'Copying is blocked here'; }
  setTimeout(() => { button.textContent = old; }, 1800);
}
