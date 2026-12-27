import {pilotRead} from './pilot-host.mjs';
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
  reserveRead:(p,s)=>{counts[0]++;return s===body}};
 const binding={async read(r,i){
  counts[1]++;
  assert.equal(await r.text(),body);
  assert.equal(r.headers.has('Authorization'),false);
  assert.equal(i.until,end);
  return new Response('private');
 }};
 const req=new Request(resource,{method:'POST',headers:{Authorization:'Bearer fake'},body});
 return {window,auth,props,counts,policy,binding,run:async()=>pilotRead(req,{auth,props},window,await req.text(),policy,binding)};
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
 const f=fixture();f.policy.reserveRead=()=>false;assert.equal((await f.run()).status,429);assert.equal(f.counts[1],0);
});
test('session lost during reservation',async()=>{
 const f=fixture();f.policy.reserveRead=()=>{f.policy.allowed=()=>false;return true};
 assert.equal((await f.run()).status,403);assert.equal(f.counts[1],0);
});
test('revoked during upstream read',async()=>{
 const f=fixture();f.binding.read=()=>{f.policy.allowed=()=>false;return new Response('private')};
 const r=await f.run();assert.equal(r.status,403);assert.equal(await r.text(),'');
});
