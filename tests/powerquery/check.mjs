// Microsoft's own parser for Power Query reads the text. A single wrong comma stops this test.
import PQP from '@microsoft/powerquery-parser';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const read = (text) => PQP.TaskUtils.tryLexParse(PQP.DefaultSettings, text);
const good = await read(fs.readFileSync(new URL('../../excel/compare-lists.pq', import.meta.url), 'utf8'));
assert.equal(good.resultKind, 'Ok', good.error?.message);
assert.equal((await read('let a = 1 +, b in a')).resultKind, 'Error');
console.log('The query is readable');
