import {pilotRead,ownerMemoryRead} from './pilot-host.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
const issuer='https://test.invalid',resource=issuer+'/mcp/',account='a'.repeat(64);
function fixture(){
 const end=Date.now()+30000,id='endurance:'+account.slice(0,32)+':'+(end-60000)+':'+end;
 const window={id,end,mode:'owner-endurance'};
 const props={account,resource,session:crypto.randomUUID(),client:'app',windowId:id};
 const auth={scope:['ctxvyr:read'],userId:account,clientId:'app',audience:resource};
 const counts=[0,0],body='{"method":"tools/list"}';
 const policy={issuer,sameWindow:x=>x===id,allowed:p=>p.session===props.session,ownerEligible:x=>x===account,
  reserveRead:(p,s)=>{counts[0]++;return {state:s===body?"ok":"invalid"}}};
 const binding={async read(r,i){
  counts[1]++;
  assert.equal(await r.text(),body);
  assert.equal(r.headers.has('Authorization'),false);
  assert.equal(i.until,end);
  return new Response('private');
 }};
 const req=new Request(resource,{method:'POST',headers:{Authorization:'Bearer fake'},body});
 return {req,window,auth,props,counts,policy,binding,run:async()=>pilotRead(req,{auth,props},window,await req.text(),policy,binding)};
}
test('consumed host request, quota once',async()=>{
 const f=fixture();assert.equal(await (await f.run()).text(),'private');assert.deepEqual(f.counts,[1,1]);
});
for(const [name,change] of Object.entries({
 end:f=>f.window.end++,mode:f=>f.window.mode='other',scope:f=>f.auth.scope=[],
 account:f=>f.auth.userId='other',session:f=>f.props.session='',owner:f=>f.policy.ownerEligible=()=>false,
 stale:f=>f.policy.sameWindow=()=>false,client:f=>f.props.client='other'
}))test(name,async()=>{
 const f=fixture();change(f);assert.ok([401,403].includes((await f.run()).status));assert.deepEqual(f.counts,[0,0]);
});
test('quota exhausted',async()=>{
 const f=fixture();f.policy.reserveRead=()=>({state:"quota",retryAfter:15});const r=await f.run();assert.equal(r.status,429);assert.equal(r.headers.get("Retry-After"),"15");assert.equal(f.counts[1],0);
});
test('session lost during reservation',async()=>{
 const f=fixture();f.policy.reserveRead=()=>{f.policy.allowed=()=>false;return {state:"ok"}};
 assert.equal((await f.run()).status,403);assert.equal(f.counts[1],0);
});
test('revoked during upstream read',async()=>{
 const f=fixture();f.binding.read=()=>{f.policy.allowed=()=>false;return new Response('private')};
 const r=await f.run();assert.equal(r.status,403);assert.equal(await r.text(),'');
});
for(const [receipt,status] of [[{state:'invalid'},400],[{state:'refused'},401],[true,503],[null,503],[{state:'other'},503]])
 test('reservation '+JSON.stringify(receipt),async()=>{
  const f=fixture();f.policy.reserveRead=()=>receipt;
  assert.equal((await f.run()).status,status);assert.equal(f.counts[1],0);
 });
for(const valid of [true,false])test('owner generation current '+valid,async()=>{
 const f=fixture();
 const authority={allowed:f.policy.allowed,reserveRead:f.policy.reserveRead,
  snapshot:()=>({generation:'1',digest:'fixture'}),
  current:(p,g,d)=>valid&&g==='1'&&d==='fixture'&&p.session===f.props.session};
 const env={PILOT_ISSUER:issuer,AUTH:{getByName:id=>id===account?authority:null},MEMORY_READ:f.binding};
 const r=await ownerMemoryRead(f.req,f,f.window,await f.req.text(),env,(_,w)=>w===f.window,(_,id)=>id===account);
 assert.equal(r.status,valid?200:401);
 assert.equal(await r.text(),valid?'private':'');
 assert.deepEqual(f.counts,[1,1]);
});
