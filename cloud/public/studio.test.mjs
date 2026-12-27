import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import app from './public.mjs';
const get=path=>app.fetch(new Request('https://example.org'+path),{});
assert.match(await (await get('/')).text(),/href=['"]\/studio['"]/);
for(const [path,file,type] of [['/studio','studio.html','text/html'],['/studio/','studio.html','text/html'],['/studio.js','studio.js','application/javascript']]){
 const r=await get(path);
 assert.equal(r.status,200);
 assert.ok(r.headers.get('content-type').startsWith(type));
 assert.equal(await r.text(),readFileSync(new URL(file,import.meta.url),'utf8'));
}
console.log('Studio routes match source');
