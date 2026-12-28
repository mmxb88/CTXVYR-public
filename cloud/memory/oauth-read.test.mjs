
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


const acl=new DatabaseSync(':memory:');
acl.exec(readFileSync(new URL('access.sql',import.meta.url),'utf8'));
const resource='https://memory.internal/mcp';
const gateway={MEMORY_RESOURCE:resource,AUTH:{prepare(sql){
 const st=acl.prepare(sql);
 return {bind:(...params)=>({first:()=>st.get(Object.fromEntries(params.map((v,i)=>['?'+(i+1),v])))})}
}},PROJECTS:{execute:(...args)=>run(env,...args)}};
import {relay,receive} from './oauth-read.mjs';
const issuer='https://identity.example.test',audience=issuer+'/mcp/';
gateway.MEMORY_OAUTH_ISSUER=issuer;
const until=Date.now()+60000;
const window={before:Date.now()-5000,id:'endurance:'+'c'.repeat(32)+':'+(until-65000)+':'+until,resource:audience,after:until};
const host={sessionAllowed:async()=>true,eligible:async()=>true};
const binding={read(req,i){
 assert.equal(req.headers.has('Authorization'),false);
 assert.equal(req.headers.has('Cookie'),false);
 return receive(req,i,gateway)
}};
async function setup(person,tenant){
 const subject=(person==='first'?'a':'b').repeat(64),session=crypto.randomUUID();
 acl.prepare("INSERT INTO memory_membership VALUES(?,?,'v1',1,?)").run(tenant,person,until);
 acl.prepare("INSERT INTO memory_identity VALUES(?,?,?,?,'v1')").run(issuer,subject,tenant,person);
 const ctx={auth:{scope:['ctxvyr:read'],userId:subject,clientId:'app',audience},props:{account:subject,session,resource:audience,client:'app',windowId:window.id}};
 const {revision}=await run(env,{tenant,principal:person,memoryEnabled:true,expiresAt:until},'create',{slot:'atlas',data:{project:person,objective:'Ship',constraints:[],notes:[]}});
 assert.ok(revision);
 return {ctx,revision,i:{issuer,audience,subject,session,until,client:'app',window:window.id,browserSession:crypto.randomUUID(),language:person==='first'?'fr':'en'}}
}
const a=await setup('first','company1'),b=await setup('second','company2');
const send=async(ctx,name,args={},authority=host,link=binding)=>{
 const req=new Request(audience,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer synthetic',Cookie:'test=fixture'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:name?'tools/call':'tools/list',params:name?{name:'project_'+name,arguments:args}:{}})});
 const res=await relay(req,ctx,window,authority,link);
 return res.ok?await res.json():res.status
};
const slot='atlas';
import {readConsent,closeSession} from './read-consent.mjs';
const origin='https://app.example.test',url=origin+'/memory/read';
gateway.CONSENT_HOST_ORIGIN=origin;
async function open(i){
 const res=await readConsent(new Request(url,{headers:{'Sec-Fetch-Site':'same-origin','Sec-Fetch-Mode':'navigate'}}),gateway,i);
 if(!res.ok)return res.status;
 const html=await res.text();
 assert.ok(!html.includes(i.browserSession)&&!html.includes(i.session));
 assert.match(html,i.language==='en'?/Allow read access/:/Autoriser la lecture|Créer et autoriser/);
 return html.match(/name="nonce" value="([^"]+)"/)[1]
}
async function decide(i,nonce,choice='allow',site=origin,extra=''){
 const res=await readConsent(new Request(url,{method:'POST',headers:{Origin:site,'Sec-Fetch-Site':'same-origin','Content-Type':'application/x-www-form-urlencoded'},body:'nonce='+nonce+'&decision='+choice+extra}),gateway,i);
 return res.status
}
assert.equal(await open({...a.i,subject:'unknown'}),403);
assert.equal(await send(a.ctx),403);
const fresh={...a.i,subject:'personal-demo',session:crypto.randomUUID(),allowPersonal:true,entitledUntil:until};
const ctxFor=i=>({auth:{...a.ctx.auth,userId:i.subject},props:{...a.ctx.props,account:i.subject,session:i.session}});
assert.equal(await open(fresh),403);
gateway.PERSONAL_ENROLLMENT='enabled';
const count=()=>acl.prepare("SELECT count(*) AS n FROM memory_identity WHERE subject='personal-demo'").get().n;
assert.equal(await decide(fresh,await open(fresh),'deny'),200);
assert.equal(count(),0);
const next={...fresh,session:crypto.randomUUID()};
const n1=await open(fresh),n2=await open(next);
assert.equal(count(),0);
assert.equal(await decide(fresh,n1),200);
assert.equal(await decide(next,n2),409);
assert.equal(count(),1);
assert.deepEqual((await send(ctxFor(fresh),'list',{})).result.structuredContent.items,[]);
const pendingLogout=await open(fresh);
assert.ok(await closeSession(gateway,fresh));
assert.ok(await closeSession(gateway,fresh));
assert.equal(await decide(fresh,pendingLogout),409);
assert.equal(await open(fresh),403);
assert.equal(await send(ctxFor(fresh)),403);
assert.equal(await decide(next,await open(next)),200);
assert.equal(count(),1);
assert.equal((await send(ctxFor(next))).result.tools.length,3);
const waiting={...fresh,subject:'aborted',session:crypto.randomUUID()};
const pendingFirst=await open(waiting);
await closeSession(gateway,waiting);
assert.equal(await decide(waiting,pendingFirst),409);
assert.equal(await open(waiting),403);
delete gateway.PERSONAL_ENROLLMENT;
const old=await open(a.i),n=await open(a.i);
assert.equal(await decide(a.i,old),409);
assert.equal(await decide(b.i,n),409);
assert.equal(await decide({...a.i,browserSession:crypto.randomUUID()},n),409);
assert.equal(await decide(a.i,n,'allow','https://wrong.invalid'),403);
assert.equal(await decide(a.i,n,'allow',origin,'&subject=bob'),400);
assert.deepEqual((await Promise.all([decide(a.i,n),decide(a.i,n)])).sort(),[200,409]);
assert.equal(await send(b.ctx),403);
assert.equal(await decide(b.i,await open(b.i)),200);
assert.equal(await decide(a.i,await open(a.i),'deny'),200);
import {pilotRead} from './pilot-host.mjs';
async function readPilot(user){
 const body=JSON.stringify({jsonrpc:'2.0',id:7,method:'tools/call',params:{name:'project_read',arguments:{slot}}});
 const req=new Request(audience,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer synthetic'},body});
 let reservations=0;
 const policy={issuer,sameWindow:id=>id===window.id,ownerEligible:x=>x===user.i.subject,
  allowed:p=>p.session===user.i.session,reserveRead:(p,raw)=>{
   reservations++;assert.equal(raw,body);return {state:'ok'}
  }};
 const res=await pilotRead(req,user.ctx,{mode:'owner-endurance',id:window.id,end:until},await req.text(),policy,binding);
 assert.equal(reservations,1);
 return res.ok?(await res.json()).result.structuredContent.data.project:res.status;
}
assert.equal(await readPilot(a),403);
assert.equal(await readPilot(b),'second');
assert.equal(await send(a.ctx),403);
assert.equal(await decide(a.i,await open(a.i)),200);
assert.deepEqual((await send(a.ctx)).result.tools.map(x=>x.name),['project_list','project_read','project_plan']);
assert.equal(await readPilot(a),'first');
for(const user of [a,b]){
 const project=(await send(user.ctx,'read',{slot})).result.structuredContent.data.project;
 assert.equal((project==='first'?'a':'b').repeat(64),user.ctx.auth.userId);
 for(const op of ['update','create','remove'])assert.equal((await send(user.ctx,op,{slot})).error.code,-32602)
}
const budget={model:'gpt-6.1-terra',max_tokens:1000,max_usd:1};
assert.ok((await send(a.ctx,'plan',{slot,revision:a.revision,budget})).result.structuredContent.result.prompt.includes('first'));
assert.equal((await send(b.ctx,'plan',{slot,revision:a.revision,budget})).result.structuredContent.error,'conflict');
for(const props of [{session:'different'},{client:'fake'},{resource:issuer},{account:'other'},{windowId:'other'}]){
 assert.ok([401,403].includes(await send({...a.ctx,props:{...a.ctx.props,...props}})))
}
window.before=Date.now()+30000;
assert.equal(await send(a.ctx),401);
window.before=Date.now()-5000;
assert.equal(await send({...a.ctx,auth:{...a.ctx.auth,scope:[]}}),401);
assert.equal(await send(a.ctx,'read',{slot},{...host,eligible:async()=>false}),403);
let checks=0;
assert.equal(await send(a.ctx,'read',{slot},{...host,sessionAllowed:async()=>++checks===1}),403);
const execute=gateway.PROJECTS.execute;
gateway.PROJECTS.execute=async(...args)=>{
 const result=await execute(...args);
 acl.prepare("UPDATE memory_oauth_read SET revoked=1 WHERE principal='first'").run();
 return result
};
assert.equal(await send(a.ctx,'read',{slot}),403);
assert.equal(await send(a.ctx),403);
assert.equal((await send(b.ctx)).result.tools.length,3);
import {ownerConsent} from './pilot-consent.mjs';
const interactive={...gateway,CONSENT_HOST_ORIGIN:issuer};
const authWindow={id:window.id,end:until,mode:'owner-endurance'};
let browser={props:b.ctx.props,scope:b.ctx.auth.scope,expiresAt:until,entitledUntil:until,browserSession:b.i.browserSession};
let lost=false;
const service={PILOT_ISSUER:issuer,AUTH:{getByName:id=>({allowed:p=>id===p.account})},
 MEMORY_CONSENT:{async renderOrDecide(req,i){
  assert.equal(req.headers.has('Cookie'),false);
  const res=await readConsent(req,interactive,i);
  if(lost)browser=null;
  return res
 },logout:i=>closeSession(interactive,i)}};
async function screen(nonce){
 const headers={Cookie:'session=synthetic','Sec-Fetch-Site':'same-origin','Sec-Fetch-Mode':'navigate'};
 if(nonce)Object.assign(headers,{Origin:issuer,'Content-Type':'application/x-www-form-urlencoded'});
 return ownerConsent(new Request(issuer+'/memory/read',{headers,method:nonce?'POST':'GET',
  body:nonce?'decision=allow&nonce='+nonce:undefined}),service,()=>browser,()=>authWindow,()=>true);
}
const challenge=async()=> (await (await screen()).text()).match(/name="nonce" value="([^"]+)"/)[1];
const firstNonce=await challenge();
browser.expiresAt=Date.now()-1;
assert.equal((await screen(firstNonce)).status,403);
browser.expiresAt=until;
assert.equal((await screen(firstNonce)).status,200);
assert.equal((await screen(firstNonce)).status,409);
assert.equal(await readPilot(b),'second');
browser.props={...b.ctx.props,session:crypto.randomUUID()};
const alternate={...b,ctx:{...b.ctx,props:browser.props},i:{...b.i,session:browser.props.session}};
const secondNonce=await challenge();
lost=true;
assert.equal((await screen(secondNonce)).status,403);
assert.equal(await readPilot(alternate),403);
assert.equal(await readPilot(b),'second');
const pending=await open(b.i);
acl.prepare('DELETE FROM memory_identity WHERE subject=?').run(b.i.subject);
assert.equal(await decide(b.i,pending),409);
assert.equal(await send(b.ctx),403);
const changed=await open(a.i);
acl.exec("UPDATE memory_membership SET generation='new'");
assert.equal(await decide(a.i,changed),409);
delete gateway.MEMORY_OAUTH_ISSUER;
assert.equal(await send(b.ctx),404);
db.close();acl.close();
console.log('OAuth host contract: two synthetic identities, local Python plan, scoped reads, session loss and in-flight revocation passed');

