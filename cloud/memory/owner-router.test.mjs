import {ownerRoute} from './owner-router.mjs';
import assert from 'node:assert/strict';
import test from 'node:test';
const issuer='https://test.invalid',resource=issuer+'/mcp/',account='a'.repeat(64);
const end=Date.now()+60000,id='endurance:'+account.slice(0,32)+':'+(end-120000)+':'+end;
const ctx={auth:{scope:['ctxvyr:read'],userId:account,clientId:'app',audience:resource},
 props:{session:crypto.randomUUID(),client:'app',account,resource,windowId:id}};
const rpc=tools=>({id:8,jsonrpc:'2.0',result:{tools}});
async function run({name,sse,denied,extra,disabled,quota}={}){
 const calls=[];
 const body=JSON.stringify({id:8,jsonrpc:'2.0',method:name?'tools/call':'tools/list',params:{name}});
 const req=new Request(resource,{method:'POST',headers:{Authorization:'Bearer fake'},body});
 await req.text();
 const env={PILOT_ISSUER:issuer,MEMORY_MODE:disabled?'off':'owner-read',AUTH:{getByName:()=>({allowed:()=>true})},
 MEMORY_READ:{async read(r){
  calls.push('memory');assert.equal(r.headers.has('Authorization'),false);assert.equal(await r.text(),body);
  if(denied)return new Response(null,{status:403});
  return Response.json(rpc((extra||['project_list','project_plan','project_read']).map(name=>({name,annotations:{readOnlyHint:true}}))));
 }}};
 const legacy=()=>{calls.push('base');const v=rpc([{name:'build_project_context'}]);
 return sse?new Response('event: message\r\ndata: '+JSON.stringify(v)+'\r\n\r\n',{headers:{'Content-Type':'text/event-stream'}}):Response.json(v)};
 const r=await ownerRoute(req,body,ctx,env,{mode:'owner-endurance',id,end},{state:quota||'ok'},()=>true,()=>true,legacy);
 const raw=await r.text();
 return {calls,status:r.status,names:raw?JSON.parse(sse?raw.split('data: ')[1]:raw).result.tools.map(t=>t.name):[]};
}
for(const sse of [true,false])test('merge discovery SSE='+sse,async()=>{
 const r=await run({sse});assert.deepEqual(r.names,['build_project_context','project_list','project_plan','project_read']);
 assert.deepEqual(r.calls,['base','memory']);
});
test('no consent or invalid catalog preserves existing tools',async()=>{
 for(const o of [{denied:true},{disabled:true},{extra:['project_create','project_list','project_read']}]){
  assert.deepEqual((await run(o)).names,['build_project_context']);
 }
});
test('private refusal never falls through',async()=>{
 const r=await run({name:'project_read',denied:true});assert.equal(r.status,403);assert.deepEqual(r.calls,['memory']);
});
test('legacy and quota isolation',async()=>{
 assert.deepEqual((await run({name:'build_project_context'})).calls,['base']);
 assert.deepEqual((await run({quota:'quota'})).calls,[]);
 assert.deepEqual((await run({name:'project_plan'})).calls,['memory']);
});
