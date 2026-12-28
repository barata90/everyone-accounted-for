// Runs before everything else and needs no other file. When a script of a page does not arrive, the clicks of that page do nothing,
// and nobody would know why. So the page loads once more by itself. If that does not help, it says so and offers a button.
(() => {
  const KEY = 'arrive';
  const say = () => {
    if (document.querySelector('.missing')) return;
    const box = document.createElement('div');
    box.className = 'missing';
    box.setAttribute('role', 'alert');
    box.innerHTML = '<p><b>A part of this page did not arrive.</b> Some answers cannot appear yet. Check your connection, then try again.</p><button type="button" class="btn small">Try again</button>';
    box.querySelector('button').addEventListener('click', () => location.reload());
    document.body.append(box);
  };
  /** Once a minute, so that a page without a connection does not load again and again. */
  const mayReload = () => {
    try {
      if (Date.now() - Number(sessionStorage.getItem(KEY) ?? 0) < 60_000) return false;
      sessionStorage.setItem(KEY, String(Date.now()));
      return true;
    } catch {
      return false;
    }
  };
  let failed = false;
  const fail = () => {
    if (failed) return;
    failed = true;
    const act = () => (mayReload() ? setTimeout(() => location.reload(), 1000) : say());
    if (document.readyState === 'loading') addEventListener('DOMContentLoaded', act, { once: true });
    else act();
  };
  addEventListener('error', (e) => { if (e.target instanceof HTMLScriptElement || (e.target instanceof HTMLLinkElement && e.target.rel === 'stylesheet')) fail(); }, true);
  addEventListener('missing', say); // the numbers behind a chart did not arrive, after several tries
})();
