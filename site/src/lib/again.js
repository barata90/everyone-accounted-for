// A file that does not arrive is asked for again: after half a second, after one and a half, and after four. Only then does the page give up, and it says so.
const WAITS = [500, 1500, 4000];
export async function again(work, waits = WAITS) {
  for (const ms of waits) {
    try { return await work(); } catch { await new Promise((done) => setTimeout(done, ms)); }
  }
  try { return await work(); } catch (e) { globalThis.dispatchEvent?.(new Event('missing')); throw e; }
}
/** The answer to a request, or an error when the server refused it. */
export const get = async (url) => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r;
};
