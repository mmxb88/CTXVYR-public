import {approve} from './confirmation.mjs';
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
import {handle} from './gateway.mjs';
import {createHash,randomBytes} from 'node:crypto';
const acl=new DatabaseSync(':memory:');
acl.exec(readFileSync(new URL('access.sql',import.meta.url),'utf8'));
const resource='https://memory.internal/mcp';
const gateway={MEMORY_RESOURCE:resource,AUTH:{prepare(sql){
 const st=acl.prepare(sql);
 return {bind:(...params)=>({first:()=>st.get(Object.fromEntries(params.map((v,i)=>['?'+(i+1),v])))})}
}},PROJECTS:{execute:(...args)=>run(env,...args)}};
const hash=t=>createHash('sha256').update(t).digest('hex');
function issue(tenant,principal,permissions=[1,1,1],aud=resource,time=Date.now()){
 const token=randomBytes(32).toString('base64url');
 acl.prepare("INSERT OR IGNORE INTO memory_membership VALUES(?,?,'v1',1,?)").run(tenant,principal,time+90000);
 acl.prepare("INSERT INTO memory_access VALUES(?,?,?,'v1','test',?,?,?,?,?,?,0)").run(hash(token),tenant,principal,aud,...permissions,time,time+60000);
 return token
}
const a=issue('org1','p1'),b=issue('org2','p1'),c=issue('org1','p2'),ro=issue('org1','p1',[1,0,0]);
async function send(token,method,params={},headers={}){
 const res=await handle(new Request(resource,{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json',...headers},body:JSON.stringify({jsonrpc:'2.0',id:5,method,params})}),gateway);
 assert.equal(res.headers.get('cache-control'),'no-store');
 return res.ok?await res.json():res.status
}
const call=async(t,name,args)=>(await send(t,'tools/call',{name:'project_'+name,arguments:args})).result?.structuredContent;
for(const token of ['bad',issue('org1','p1',[1,1,1],'https://other.invalid/mcp'),issue('org1','p1',[1,1,1],resource,Date.now()-70000)])assert.equal(await send(token,'initialize'),401);
assert.equal(await send(a,'ping',{},{Origin:'https://other.invalid'}),403);
assert.equal((await send(a,'initialize')).result.serverInfo.name,'CTXVYR Memory');
assert.equal((await send(a,'tools/list')).result.tools.length,6);
assert.equal((await send(ro,'tools/list')).result.tools.length,3);
const slot='atlas',data={"project":"Atlas","objective":"Launch a website","constraints":["No ads"],"notes":["Try blue"]};
assert.equal((await send(ro,'tools/call',{name:'project_create',arguments:{slot,data}})).error.code,-32602);
assert.equal((await call(a,'create',{slot,data,principal:'p2'})).error,'invalid');
const confirm=(token,op,args,tenant='org1',principal='p1')=>approve(gateway.AUTH,{digest:hash(token),resource,tenant,principal,generation:'v1',client_id:'test'},op,args);
assert.equal(await confirm(ro,'create',{slot,data}),false);
assert.equal((await call(a,'create',{slot,data})).error,'confirmation_required');
assert.ok(await confirm(a,'create',{slot,data}));
assert.equal((await call(a,'create',{slot,data:{...data,objective:'Different'}})).error,'confirmation_required');
assert.equal((await call(b,'create',{slot,data})).error,'confirmation_required');
const pair=await Promise.all([1,2].map(()=>call(a,'create',{slot,data})));
assert.equal(pair.filter(r=>r.error==='confirmation_required').length,1);
const {revision}=pair.find(r=>r.revision);
assert.ok(revision);
assert.deepEqual((await call(ro,'read',{slot})).data,data);
for(const t of [b,c]){
 assert.equal((await call(t,'read',{slot})).error,'not_found');
 assert.ok(await confirm(t,'remove',{slot,revision},t===b?'org2':'org1',t===c?'p2':'p1'));
 assert.equal((await call(t,'remove',{slot,revision})).error,'conflict');
}
const budget={model:'claude-sonnet-4-6',max_tokens:84,max_usd:1,reserve_tokens:14};
assert.equal((await call(ro,'plan',{slot,revision,budget})).result.input_tokens,70);
assert.ok(await confirm(a,'update',{slot,revision,data}));
assert.equal((await call(a,'update',{slot,revision:'other',data})).error,'confirmation_required');
assert.equal((await call(a,'remove',{slot,revision})).error,'confirmation_required');
const updated=await call(a,'update',{slot,revision,data});
assert.ok(updated.revision!==revision);
assert.ok(await confirm(a,'remove',{slot,revision}));
assert.equal((await call(a,'remove',{slot,revision})).error,'conflict');
assert.equal((await call(a,'remove',{slot,revision})).error,'confirmation_required');
assert.ok(await confirm(a,'remove',{slot,revision:updated.revision}));
acl.exec('UPDATE memory_confirmation SET approved_at=1,deadline=2');
assert.equal((await call(a,'remove',{slot,revision:updated.revision})).error,'confirmation_required');
assert.ok(await confirm(a,'remove',{slot,revision:updated.revision}));
assert.ok((await call(a,'remove',{slot,revision:updated.revision})).removed);
acl.prepare('UPDATE memory_access SET revoked=1 WHERE digest=?').run(hash(a));
assert.equal(await send(a,'tools/list'),401);
acl.exec("UPDATE memory_membership SET enabled=0 WHERE tenant='org1'");
assert.equal(await send(ro,'tools/list'),401);
acl.exec("UPDATE memory_membership SET enabled=1,generation='v2' WHERE tenant='org1'");
assert.equal(await send(ro,'tools/list'),401);
assert.equal((await send(b,'tools/list')).result.tools.length,6);
acl.close();
assert.equal(await send(b,'tools/list'),503);
db.close();
console.log('Gateway: six tools, isolation, revisions, native plan, revocation, expiry and ACL outage passed');
