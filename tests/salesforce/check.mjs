// Salesforce's own library reads the whole package and turns it into a deployment, and a parser reads every line of code.
import { ApexParserFactory } from '@apexdevtools/apex-parser';
import { ComponentSet, MetadataConverter } from '@salesforce/source-deploy-retrieve';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '../../salesforce/force-app');
const set = ComponentSet.fromSource(root);
const kinds = {};
for (const c of set.getSourceComponents()) (kinds[c.type.name] ??= []).push(c.fullName);
assert.deepEqual(Object.keys(kinds).sort(), ['ApexClass', 'ApexTrigger', 'CustomField', 'ListView', 'PermissionSet', 'Queue', 'Report', 'ReportFolder', 'ValidationRule']);
const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'desk-'));
await new MetadataConverter().convert(set, 'metadata', { type: 'directory', outputDirectory: folder, packageName: 'desk' });
const list = fs.readFileSync(path.join(folder, 'desk', 'package.xml'), 'utf8');
for (const [kind, names] of Object.entries(kinds)) for (const name of names) assert.ok(list.includes(name), `${kind} ${name} is missing in the deployment`);

let read = 0;
for (const [dir, rule] of [['classes', 'compilationUnit'], ['triggers', 'triggerUnit']]) {
  for (const file of fs.readdirSync(path.join(root, 'main/default', dir)).filter((f) => !f.endsWith('.xml'))) {
    const parser = ApexParserFactory.createParser(fs.readFileSync(path.join(root, 'main/default', dir, file), 'utf8'));
    const errors = [];
    parser.removeErrorListeners();
    parser.addErrorListener({ syntaxError: (_r, _s, line, column, message) => errors.push(`${file} ${line}:${column} ${message}`), reportAmbiguity() {}, reportAttemptingFullContext() {}, reportContextSensitivity() {} });
    parser[rule]();
    assert.deepEqual(errors, []);
    read++;
  }
}
console.log(`${Object.values(kinds).flat().length} parts and ${read} code files are readable`);
