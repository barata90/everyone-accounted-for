// Copies the database engine next to the pages and bundles the modules of the pages. The results are not kept in the repository.
import { copyFile, mkdir, readdir } from 'node:fs/promises';
import { join } from 'node:path';
import { build } from 'esbuild';

const site = join(import.meta.dirname, '..');
const from = join(site, 'node_modules', '@duckdb', 'duckdb-wasm', 'dist');
await mkdir(join(site, 'public', 'duckdb'), { recursive: true });
for (const f of ['duckdb-eh.wasm', 'duckdb-browser-eh.worker.js']) await copyFile(join(from, f), join(site, 'public', 'duckdb', f));

const entries = (await readdir(join(site, 'src'))).filter((f) => f.endsWith('.js')).map((f) => join(site, 'src', f));
await build({ entryPoints: entries, outdir: join(site, 'public', 'js'), bundle: true, splitting: true, format: 'esm', minify: true, target: 'es2022', legalComments: 'none', chunkNames: 'part-[hash]', logLevel: 'info' });
