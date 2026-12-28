// On a phone and on a tablet people tap. The pages are written for a mouse, so the words change when somebody opens them there.
const touch = globalThis.matchMedia?.('(hover: none) and (pointer: coarse)').matches ?? false;
export const tap = (text) => text.replace(/\bclicked\b/g, 'tapped').replace(/\bclicks\b/g, 'taps').replace(/\bClick\b/g, 'Tap').replace(/\bclick\b/g, 'tap');
export function words(root) {
  if (!touch) return;
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const text = walk.currentNode;
    if (/click/i.test(text.data) && !text.parentElement?.closest('pre, code, textarea, script, style')) text.data = tap(text.data);
  }
}
