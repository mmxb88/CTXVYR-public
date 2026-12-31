// Keep the single-file Worker deployment byte-identical to the editable UI.
// Run `node embed-studio.mjs` after editing Studio, or --check in validation.
import {readFileSync, writeFileSync} from 'node:fs';
const worker = new URL('public.mjs', import.meta.url);
const original = readFileSync(worker, 'utf8');
let source = original;
for (const [prefix, file, type] of [
 ["  if(p==='/resume')return reply(", 'studio.html', 'text/html'],
 ["  if(p==='/studio'||p==='/studio/')return reply(", 'studio.html', 'text/html'],
 ["  if(p==='/studio.js')return reply(", 'studio.js', 'application/javascript']
]) {
 const lines = source.split('\n');
 const matches = lines.map((line, i) => line.startsWith(prefix) ? i : -1).filter(i => i >= 0);
 if (matches.length !== 1) throw Error('Expected one Studio route: ' + file);
 lines[matches[0]] = prefix + JSON.stringify(readFileSync(new URL(file, import.meta.url), 'utf8')) + ",200,'" + type + "');";
 source = lines.join('\n');
}
if (process.argv.includes('--check')) {
 if (source !== original) throw Error('Studio bundle is stale; run node embed-studio.mjs');
} else writeFileSync(worker, source);
