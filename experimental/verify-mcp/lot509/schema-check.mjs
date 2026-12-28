import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import base from './base/cloud/public/public.mjs';
import candidate from './candidate/cloud/public/public.mjs';
const fixtures=JSON.parse(fs.readFileSync(new URL('./base/cloud/public/inspection.fixture.json',import.meta.url)));
const limit=async()=>({success:true});
let computes=0,inspect=0;
const env={RATE:{limit},COMPUTE_LIMIT:{limit},NATIVE_CONTEXT:{getByName:()=>({fetch:async(url,req)=>{
 if(url.endsWith('/inspect')){inspect++;return Response.json(fixtures[JSON.parse(req.body).name]);}
 computes++;return new Response(execFileSync('python3',['-c','import sys,json; from core import compute;print(json.dumps(compute(json.load(sys.stdin))))'],{cwd:new URL('./candidate/cloud/native/',import.meta.url),input:req.body}))
}})}};
const rpc=async(app,params,method='tools/call',path='/v2/mcp')=>(await app.fetch(new Request('https://example.org'+path,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})}),env)).json();
const old=await rpc(base,{},'tools/list'),fresh=await rpc(candidate,{},'tools/list');
assert.equal(old.result.tools.length,5);assert.equal(fresh.result.tools.length,5);
const records=[];
for(const t of fresh.result.tools){
 const args=t.inputSchema.examples[0];
 const pair={name:t.name,arguments:args};
 const a=await rpc(base,pair),b=await rpc(candidate,pair);
 assert.deepEqual(a,b);assert.equal(b.result.isError,false);
 assert.deepEqual(t.annotations,old.result.tools.find(q=>q.name===t.name).annotations);
 records.push({tool:t,response:b.result.structuredContent})
}
const p=fresh.result.tools[0].inputSchema.examples[0];
for(const a of [{...p,max_tokens:1},{...p,count_mode:'provider'},{...p,usd_per_million:undefined},{...p,extra:1}]){
 const b=await rpc(candidate,{name:'build_project_context',arguments:a}),c=await rpc(base,{name:'build_project_context',arguments:a});
 assert.deepEqual(b,c);records.push({tool:fresh.result.tools[0],response:b.result?.structuredContent??null,invalid:b.error?.code??null});
}
assert.deepEqual(await rpc(candidate,{},'tools/list','/mcp'),await rpc(base,{},'tools/list','/mcp'));
fs.writeFileSync('SCHEMA-PROOF.json',JSON.stringify({scope:'local HTTP Request adapter; actual pinned native context core, diagnostic recorded fixtures, no external provider',records,computes,inspect},null,2)+'\n');
console.log('5/5 tool examples, 4 failure parity, V1 discovery unchanged',computes,inspect);
