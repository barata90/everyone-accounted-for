// DuckDB in the browser. The database lives in a background thread, so a question about two million people never stops the page.
import * as duckdb from '@duckdb/duckdb-wasm';
import { again, get } from './again.js';

let started;

/** Starts the database once. `tell(share, text)` reports the progress of the download. */
export function engine(tell = () => {}) {
  started ??= (async () => {
    // The code of the background thread is fetched first. A thread whose code does not arrive reports nothing, and every question would wait for ever.
    const code = await again(async () => (await get('/duckdb/duckdb-browser-eh.worker.js')).blob());
    const db = new duckdb.AsyncDuckDB(new duckdb.VoidLogger(), new Worker(URL.createObjectURL(code)));
    await db.instantiate(`${location.origin}/duckdb/duckdb-eh.wasm`, null, (p) => tell(p.bytesTotal ? p.bytesLoaded / p.bytesTotal : 0, 'Loading the database'));
    await db.open({ path: ':memory:', query: { castBigIntToDouble: true, castDecimalToDouble: true } });
    // The part that reads Parquet files is a separate file. It is kept on this site, so nothing is fetched from elsewhere.
    const con = await db.connect();
    await con.query(`set custom_extension_repository = '${location.origin}/engine'`);
    await con.query('install parquet');
    await con.query('load parquet');
    return { db, con, files: new Map() };
  })().catch((e) => {
    started = undefined;
    throw e;
  });
  return started;
}

async function download(url, tell) {
  const r = await get(url);
  const size = Number(r.headers.get('content-length')) || 0;
  const [parts, reader] = [[], r.body.getReader()];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    got += value.length;
    tell(size ? Math.min(1, got / size) : 0, 'Loading the records');
  }
  const all = new Uint8Array(got);
  let at = 0;
  for (const p of parts) {
    all.set(p, at);
    at += p.length;
  }
  return all;
}

/** Makes one record file available as a table of the same name. A file is loaded when a question needs it, and only once. */
export function table(name, tell = () => {}) {
  return engine(tell).then((e) => {
    if (!e.files.has(name)) {
      e.files.set(name, (async () => {
        await e.db.registerFileBuffer(`${name}.parquet`, await again(() => download(`/data/build/${name}.parquet`, tell)));
        await e.con.query(`create or replace view ${name} as select * from read_parquet('${name}.parquet')`);
      })().catch((x) => { e.files.delete(name); throw x; }));
    }
    return e.files.get(name);
  });
}

export async function query(sql) {
  const { con } = await engine();
  return (await con.query(sql)).toArray().map((r) => r.toJSON());
}
