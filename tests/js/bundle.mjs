// The browser modules import JSON directly. This puts one of them into a file that Node can load.
import { mkdtemp } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const site = join(import.meta.dirname, '..', '..', 'site');
const { build } = createRequire(join(site, 'package.json'))('esbuild');
export async function bundle(name) {
  const out = join(await mkdtemp(join(tmpdir(), 'eaf-')), name.replace('.js', '.mjs'));
  await build({ entryPoints: [join(site, 'src', 'lib', name)], outfile: out, bundle: true, format: 'esm', platform: 'node', logLevel: 'error' });
  return import(pathToFileURL(out).href);
}
