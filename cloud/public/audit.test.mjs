import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import app from './public.mjs';
const source=readFileSync(new URL('audit.js',import.meta.url),'utf8');
const fixture=JSON.parse(readFileSync(new URL('inspection.fixture.json',import.meta.url),'utf8')).audit_project_state;
class Element{value='';textContent='';children=[];hidden=false;append(e){this.children.push(e)}replaceChildren(){this.children=[]}click(){}}
function harness(){
 const nodes={},calls=[],downloads=[];const el=id=>nodes[id]??=new Element();let intercept;
 const allow=async()=>({success:true});
 const env={RATE:{limit:allow},COMPUTE_LIMIT:{limit:allow},NATIVE_CONTEXT:{getByName:()=>({fetch:async()=>Response.json(fixture)})}};
 const document={documentElement:{},getElementById:el,querySelectorAll:()=>[],createElement:()=>new Element()};
 const context={document,location:{search:''},URLSearchParams,TextEncoder,AbortController,Blob,confirm:()=>true,setTimeout:()=>1,clearTimeout(){},URL:{createObjectURL:b=>{downloads.push(b);return 'blob:test'},revokeObjectURL(){}},fetch:async(path,options)=>{const req=JSON.parse(options.body);calls.push(req);if(intercept){const r=await intercept(req);if(r)return r;}return app.fetch(new Request('https://example.org'+path,options),env)}};
 runInNewContext(source,context);
 return {el,calls,downloads,document,submit:()=>el('form').onsubmit({preventDefault(){}}),intercept:fn=>intercept=fn};
}
test('real Worker response renders cards, exports verbatim and translates without another call',async()=>{
 const h=harness();h.el('example').onclick();await h.submit();assert.equal(h.calls.length,3);
 assert.equal(h.el('cards').children.length,3);assert.equal(h.el('download').hidden,false);
 const value=JSON.parse(h.el('raw').textContent);assert.equal(value.action_authorized,false);
 h.el('download').onclick();assert.deepEqual(JSON.parse(await h.downloads[0].text()),value);
 h.el('language').onclick();assert.equal(h.document.documentElement.lang,'en');assert.equal(h.calls.length,3);assert.match(h.el('status').textContent,/Review complete/);
 h.el('snapshot').oninput();assert.equal(h.el('download').hidden,true);assert.equal(h.el('cards').children.length,0);
});
test('invalid JSON and oversized snapshots send no requests',async()=>{
 const h=harness();h.el('snapshot').value='{';await h.submit();assert.match(h.el('status').textContent,/JSON invalide/);
 h.el('snapshot').value=JSON.stringify({project:'x'.repeat(25000)});await h.submit();assert.equal(h.calls.length,0);assert.match(h.el('status').textContent,/volumineux/);
});
test('field errors and rate limits never expose a successful export',async()=>{
 const h=harness();h.el('example').onclick();const args=JSON.parse(h.el('snapshot').value);args.tasks[1].id='tests';h.el('snapshot').value=JSON.stringify(args);await h.submit();assert.match(h.el('status').textContent,/\/tasks\/1\/id.*duplicate_task_id/);assert.equal(h.el('download').hidden,true);
 h.intercept(()=>new Response(null,{status:429}));await h.submit();assert.match(h.el('status').textContent,/Limite temporaire/);assert.equal(h.el('run').disabled,false);
});
test('edits invalidate an in-flight response even if the transport ignores abort',async()=>{
 const h=harness();h.el('example').onclick();let release;
 h.intercept(req=>req.method==='tools/call'?new Promise(resolve=>release=resolve):undefined);
 const pending=h.submit();while(!release)await new Promise(r=>setImmediate(r));h.el('snapshot').oninput();
 release(Response.json({jsonrpc:'2.0',id:h.calls.at(-1).id,result:{structuredContent:fixture}}));await pending;
 assert.equal(h.el('cards').children.length,0);assert.equal(h.el('download').hidden,true);assert.equal(h.el('status').textContent,'');
});
test('untrusted project text is rendered as text and malformed pointers fail closed',async()=>{
 const h=harness();h.el('example').onclick();h.intercept(req=>{
  if(req.method!=='tools/call')return;
  return Response.json({jsonrpc:'2.0',id:req.id,result:{structuredContent:{...fixture,summary:{scope:'caller_snapshot',action_authorized:false,evidence_verified:false,review_items:[{kind:'blocked_task',path:'/__proto__/bad'}],omitted_review_items:0}}}});
 });await h.submit();assert.equal(h.el('cards').children.length,0);assert.equal(h.el('download').hidden,true);assert.match(h.el('status').textContent,/inattendue/);
 assert.ok(!source.includes('innerHTML'));
});
test('embedded audit pages exactly match maintained source files',async()=>{
 for(const [route,file] of [['/audit','audit.html'],['/audit.js','audit.js']]){const r=await app.fetch(new Request('https://example.org'+route),{});assert.equal(r.status,200);assert.equal(await r.text(),readFileSync(new URL(file,import.meta.url),'utf8'));}
});
