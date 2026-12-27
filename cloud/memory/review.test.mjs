import {review} from './review.mjs';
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

const origin='https://app.example.test',url=origin+'/memory/confirm';
const slot='example',data={project:'<script>alert(1)</script>',objective:'Ship',constraints:['No ads'],notes:['test']};
const ctx={session:randomBytes(32).toString('hex'),expiresAt:Date.now()+60000,op:'create',args:{slot,data},
 identity:{digest:hash(a),tenant:'org1',principal:'p1',generation:'v1',resource,client_id:'test'}};
const show=async(context=ctx)=>{
 const r=await review(new Request(url,{headers:{'Sec-Fetch-Site':'same-origin','Sec-Fetch-Mode':'navigate'}}),gateway.AUTH,origin,context);
 assert.equal(r.status,200);
 assert.equal(r.headers.get('cache-control'),'no-store');
 const html=await r.text();
 assert.ok(!html.includes('<script>')&&!html.includes(context.session)&&!html.includes(context.identity.digest));
 return {html,nonce:html.match(/name="nonce" value="([^"]+)"/)[1]}
};
const sendDecision=async(nonce,choice='allow',context=ctx,source=origin,extra='')=>review(new Request(url,{method:'POST',
 headers:{'Origin':source,'Sec-Fetch-Site':'same-origin','Content-Type':'application/x-www-form-urlencoded'},
 body:'nonce='+nonce+'&decision='+choice+extra}),gateway.AUTH,origin,context);
const first=await show();
assert.match(first.html,/Créer le projet/);
assert.ok(first.html.includes('&#60;script&#62;'));
assert.equal((await call(a,'create',ctx.args)).error,'confirmation_required');
assert.equal((await sendDecision(first.nonce,'allow',ctx,'https://elsewhere.invalid')).status,403);
assert.equal((await sendDecision(first.nonce,'allow',ctx,origin,'&decision=deny')).status,400);
assert.equal((await sendDecision(first.nonce,'allow',{...ctx,session:'x'.repeat(32)})).status,409);
assert.equal((await sendDecision(first.nonce,'allow',{...ctx,args:{slot:'alternate',data}})).status,409);
assert.equal((await sendDecision(first.nonce,'deny')).status,200);
assert.equal((await sendDecision(first.nonce)).status,409);
assert.equal((await call(a,'create',ctx.args)).error,'confirmation_required');
const second=await show({...ctx,language:'en'});
assert.match(second.html,/Create project/);
const race=await Promise.all([sendDecision(second.nonce),sendDecision(second.nonce)]);
assert.deepEqual(race.map(r=>r.status).sort(),[200,409]);
const {revision}=await call(a,'create',ctx.args);
assert.ok(revision);
assert.equal((await call(a,'create',ctx.args)).error,'confirmation_required');
const update={...ctx,op:'update',args:{slot,revision,data:{...data,project:'Revised'}}};
const old=await show(update),current=await show(update);
assert.equal((await sendDecision(old.nonce,'allow',update)).status,409);
assert.equal((await sendDecision(current.nonce,'allow',update)).status,200);
const next=await call(a,'update',update.args);
assert.ok(next.revision);
const remove={...ctx,op:'remove',args:{slot,revision:next.revision}};
const removePage=await show(remove);
assert.match(removePage.html,/Supprimer le projet/);
assert.equal((await sendDecision(removePage.nonce,'allow',remove)).status,200);
const again=await show(remove);
assert.equal((await call(a,'remove',remove.args)).error,'confirmation_required');
acl.exec('UPDATE memory_access SET revoked=1');
assert.equal((await sendDecision(again.nonce,'allow',remove)).status,409);
assert.equal(db.prepare('SELECT count(*) AS n FROM project_memory').get().n,1);
db.close();acl.close();
console.log('Consent UI: FR/EN, escaping, origin, session, payload, denial, replay, concurrent approval, refresh, revocation and gateway integration passed');
