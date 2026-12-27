import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {run} from './memory.mjs';
import planner from '../public/public.mjs';
const db=new DatabaseSync(':memory:');
db.exec(readFileSync(new URL('schema.sql',import.meta.url),'utf8'));
const limit=async()=>({success:true});
const bindings={RATE:{limit},COMPUTE_LIMIT:{limit},NATIVE_CONTEXT:{getByName:()=>({fetch:async(_,req)=>new Response(execFileSync('python3',['-c','import sys,json; from core import compute;print(json.dumps(compute(json.load(sys.stdin))))'],{cwd:new URL('../native/',import.meta.url),input:req.body}))})}};
const env={MEMORY:{prepare(sql){
 const st=db.prepare(sql);
 return {bind(...args){
  const p=Object.fromEntries(args.map((x,i)=>['?'+(i+1),x]));
  return {first:()=>st.get(p),all:()=>({results:st.all(p)})}
 }}
}},PLANNER:{fetch:(url,init)=>planner.fetch(new Request(url,init),bindings)}};
const session={tenant:'A',principal:'person',memoryEnabled:true,expiresAt:Date.now()+60000};
const request=(op,arg,claims={})=>run(env,{...session,...claims},op,arg);
const data={"project":"Atlas","objective":"Launch a website","constraints":["No ads"],"notes":["Try blue"]},slot='atlas';
for(const claims of [{memoryEnabled:false},{tenant:''},{expiresAt:0},{principal:null}])
 assert.equal((await request('read',{slot},claims)).error,'forbidden');
assert.equal((await request('create',{slot,data,tenant:'B'})).error,'invalid');
assert.equal((await request('create',{slot,data:{...data,extra:true}})).error,'invalid');
const {revision}=await request('create',{slot,data});
assert.ok(revision);
assert.equal((await request('create',{slot,data})).error,'exists_or_limit');
assert.deepEqual((await request('read',{slot})).data,data);
for(const claims of [{tenant:'B'},{principal:'other'}]){
 assert.equal((await request('read',{slot},claims)).error,'not_found');
 assert.equal((await request('list',{},claims)).items.length,0);
 assert.equal((await request('remove',{slot,revision},claims)).error,'conflict');
 assert.equal((await request('update',{slot,revision,data},claims)).error,'conflict');
}
const budget={model:'claude-sonnet-4-6',max_tokens:84,max_usd:1,reserve_tokens:14};
const planned=await request('plan',{slot,revision,budget});
assert.equal(planned.result.input_tokens,70);
assert.ok(!planned.result.prompt.includes('Try blue'));
assert.equal((await request('plan',{slot,revision,budget:{...budget,count_mode:'provider'}})).error,'invalid');
const writes=await Promise.all([1,2].map(n=>request('update',{slot,revision,data:{...data,project:'Atlas'+n}})));
assert.equal(writes.filter(w=>w.error==='conflict').length,1);
assert.equal((await request('plan',{slot,revision,budget})).error,'conflict');
assert.equal((await request('remove',{slot,revision})).error,'conflict');
assert.ok((await request('remove',{slot,revision:writes.find(w=>w.revision).revision})).removed);
for(let i=0;i<25;i++)assert.ok((await request('create',{slot:'p'+i,data})).revision);
assert.equal((await request('create',{slot,data})).error,'exists_or_limit');
assert.equal((await request('list',{})).items.length,25);
assert.ok((await request('create',{slot,data},{tenant:'B'})).revision);
db.close();
console.log('Scoped memory, stale revisions, limits and native planning passed');
