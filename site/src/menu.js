import './lib/hint.js';
import { words } from './lib/touch.js';

words(document.body);

const top = document.querySelector('.top');
const button = top.querySelector('.menu');
button.addEventListener('click', () => button.setAttribute('aria-expanded', String(top.classList.toggle('open'))));

// On a small screen the explanation stands below the chart or the list. After a click it comes into view when it is out of sight.
addEventListener('click', (e) => {
  const box = e.target.closest?.('.with-answer');
  const said = box && [...box.querySelectorAll('.answer')].find((a) => a.offsetParent);
  if (!said || said.contains(e.target) || !e.target.closest('button, tr, .hit, [tabindex]')) return;
  setTimeout(() => {
    const r = said.getBoundingClientRect();
    if (r.top > innerHeight - 140 || r.bottom < 80) said.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }, 90);
}, true); // before the page draws the chart again and the clicked bar is gone
