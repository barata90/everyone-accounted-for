// Signs that say what can be clicked. The first click is the hardest one, so the page points at a good place for it,
// and the button Show me how makes three clicks by itself, one after the other.
import { words } from './touch.js';

const calm = matchMedia('(prefers-reduced-motion: reduce)');
const HAND = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.6 12.6V4.4a1.7 1.7 0 0 1 3.4 0v5.4a1.6 1.6 0 0 1 3.1.4 1.6 1.6 0 0 1 3 .7 1.5 1.5 0 0 1 2.9.6v3.7a7 7 0 0 1-7 7h-1a7 7 0 0 1-5.5-2.7L3.6 14.7a1.7 1.7 0 0 1 2.5-2.2z" fill="#fff" stroke="#2b1840" stroke-width="1.8" stroke-linejoin="round"/></svg>';
const CLICKABLE = 'button, tr[tabindex], td[tabindex], .hit, input, select, a';
const wait = (ms) => new Promise((ok) => { setTimeout(ok, ms); });

/** The part of the page that a sign belongs to: the chart or the list, and the explanation beside it. */
const area = (hint) => hint.closest('.with-answer') ?? (hint.nextElementSibling?.matches('.with-answer') ? hint.nextElementSibling : hint.parentElement);
const targets = (hint) => (hint.dataset.tries ?? '').split('|').filter(Boolean).map((q) => { try { return area(hint).querySelector(q) ?? document.querySelector(q); } catch { return null; } }).filter((e) => e && e.getClientRects().length);

/** Where to point: at the coloured bar of a line in a chart, at the lower right corner of a button, otherwise a little left of the middle. The words stay readable. */
function spot(target) {
  const bar = target.matches?.('.hit') ? [...target.querySelectorAll('rect:not(.ring)')].at(-1) : null;
  const r = (bar ?? target).getBoundingClientRect();
  if (target.matches('button, input, label') && r.width < 420 && r.height < 120) return [r.right + scrollX - (r.width < 60 ? r.width / 3 : 16), r.bottom + scrollY - 9];
  const x = bar ? r.left + Math.min(r.width / 2, 120) : r.left + Math.min(r.width * 0.42, 220);
  return [x + scrollX, r.top + scrollY + Math.min(r.height / 2, 70)];
}

/** A ring that calls for the first click. It goes away as soon as somebody clicks in this part of the page. */
function beacon(hint) {
  const el = document.createElement('div');
  el.className = 'beacon';
  el.setAttribute('aria-hidden', 'true');
  el.innerHTML = `<i></i>${HAND}<b>Click here</b>`;
  words(el);
  document.body.append(el);
  let last = '';
  const put = () => {
    const t = targets(hint)[0];
    el.hidden = !t;
    if (!t) return;
    const [x, y] = spot(t).map(Math.round);
    if (`${x},${y}` !== last) { last = `${x},${y}`; el.style.left = `${x}px`; el.style.top = `${y}px`; }
  };
  put();
  const again = setInterval(put, 500); // the chart is drawn again after a resize or when the data arrive
  const stop = () => { clearInterval(again); el.remove(); removeEventListener('click', watch, true); };
  function watch(e) { if (area(hint).contains(e.target) && e.target.closest?.(CLICKABLE)) stop(); }
  addEventListener('click', watch, true);
  return stop;
}

/** Clicks three places while the visitor watches the explanation change. A real click or the Escape key ends it. */
async function demo(hint, button) {
  const say = button.textContent;
  const hand = document.createElement('div');
  hand.className = 'demo-hand';
  hand.setAttribute('aria-hidden', 'true');
  hand.innerHTML = HAND;
  if (area(hint).getBoundingClientRect().top > innerHeight * 0.45) hint.scrollIntoView({ block: 'start', behavior: calm.matches ? 'auto' : 'smooth' });
  let on = true;
  const end = (e) => { if (e.isTrusted && (e.type === 'click' || e.key === 'Escape')) on = false; };
  const from = button.getBoundingClientRect();
  Object.assign(hand.style, { left: `${from.left + scrollX + 40}px`, top: `${from.top + scrollY + 20}px` });
  document.body.append(hand);
  await wait(450);
  addEventListener('click', end, true); addEventListener('keydown', end, true);
  const all = targets(hint).length;
  for (let i = 0; i < all && on; i += 1) {
    button.textContent = `Example ${i + 1} of ${all}`;
    const t = targets(hint)[i];
    if (!t) break;
    const [x, y] = spot(t);
    Object.assign(hand.style, { left: `${x}px`, top: `${y}px` });
    await wait(calm.matches ? 200 : 900);
    if (!on) break;
    hand.classList.add('press');
    (targets(hint)[i] ?? t).dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
    await wait(220);
    hand.classList.remove('press');
    for (let k = 0; k < 30 && on; k += 1) await wait(100);
  }
  removeEventListener('click', end, true); removeEventListener('keydown', end, true);
  hand.remove();
  button.textContent = say.replace('Show me how', 'Show me again');
}

const hints = [...document.querySelectorAll('.hint[data-tries]')];
if (hints.length) {
  // The first sign gets the ring, a moment after the page is ready, so that it does not compete with the title.
  setTimeout(() => beacon(hints[0]), calm.matches ? 300 : 1600);
  for (const h of hints) {
    const b = h.querySelector('.demo');
    if (b) b.addEventListener('click', () => { if (!b.dataset.on) { b.dataset.on = '1'; demo(h, b).finally(() => { delete b.dataset.on; }); } });
  }
}
