import assert from 'node:assert/strict';
import test from 'node:test';
import app from './public.mjs';
const paths=['/mcp','/mcp/','/v2/mcp','/v2/mcp/'];
function harness(){
 const calls={compute:0,native:0};
 const env={RATE:{limit:async()=>({success:true})},COMPUTE_LIMIT:{limit:async()=>{calls.compute++;return {success:true}}},NATIVE_CONTEXT:{getByName(){calls.native++;return {fetch:async()=>Response.json({context_bytes:1})}}}};
 const send=(path,message,extra={})=>app.fetch(new Request('https://example.org'+path,{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json, text/event-stream',...extra.headers},body:JSON.stringify(message),...extra}),env);
 return {env,calls,send};
}
for(const path of paths){
 test(`${path}: discovery, versions and IDs`,async()=>{
  const {send,calls}=harness();
  for(const protocolVersion of ['2025-03-26','2025-06-18','2025-11-25','future']){
   const r=await send(path,{jsonrpc:'2.0',id:0,method:'initialize',params:{protocolVersion,capabilities:{},clientInfo:{name:'test',version:'1'}}});const j=await r.json();
   assert.equal(j.id,0);assert.equal(j.result.protocolVersion,protocolVersion==='future'?'2025-11-25':protocolVersion);
  }
  const r=await send(path,{jsonrpc:'2.0',id:'',method:'tools/list'});const j=await r.json();assert.equal(j.id,'');assert.equal(j.result.tools.length,path.includes('v2')?5:1);assert.deepEqual(calls,{compute:0,native:0});
 });
 test(`${path}: malformed parameters never execute tools`,async()=>{
  const {send,calls}=harness();
  for(const params of [null,[],true,7,'invalid'])for(const method of ['ping','initialize','tools/list','tools/call']){
   const j=await (await send(path,{jsonrpc:'2.0',id:9,method,params})).json();assert.equal(j.error.code,-32602);assert.equal(j.id,9);
  }
  for(const args of [null,[],true,7,'invalid']){
   const j=await (await send(path,{jsonrpc:'2.0',id:9,method:'tools/call',params:{name:'build_project_context',arguments:args}})).json();assert.equal(j.error.code,-32602);
  }
  assert.deepEqual(calls,{compute:0,native:0});
 });
 test(`${path}: malformed envelopes and cursors`,async()=>{
  const {send,calls}=harness();
  for(const message of [null,[],[{}],1,'x',{}, {jsonrpc:'2.0',method:3},{jsonrpc:'2.0',id:null,method:'ping'}, {jsonrpc:'2.0',id:1,method:'ping',result:{}}]){
   const j=await (await send(path,message)).json();assert.equal(j.error.code,-32600);assert.equal(j.id,null);
  }
  for(const cursor of ['',null,1,'next'])assert.equal((await (await send(path,{jsonrpc:'2.0',id:1,method:'tools/list',params:{cursor}})).json()).error.code,-32602);
  assert.deepEqual(calls,{compute:0,native:0});
 });
 test(`${path}: notifications and unsolicited responses`,async()=>{
  const {send,calls}=harness();
  for(const method of ['notifications/initialized','notifications/cancelled','unknown/notification']){
   const r=await send(path,{jsonrpc:'2.0',method,params:{}});assert.equal(r.status,202);assert.equal(await r.text(),'');
  }
  for(const message of [{jsonrpc:'2.0',method:'notifications/initialized',params:[]},{jsonrpc:'2.0',id:1,result:{}},{jsonrpc:'2.0',id:1,error:{code:-32600,message:'error'}}]){
   const r=await send(path,message);assert.equal(r.status,400);assert.equal(await r.text(),'');
  }
  assert.deepEqual(calls,{compute:0,native:0});
 });
 test(`${path}: GET and Origin on all methods`,async()=>{
  const {env,calls}=harness();
  for(const method of ['GET','HEAD','DELETE','PUT']){
   const r=await app.fetch(new Request('https://example.org'+path,{method}),env);assert.equal(r.status,405);assert.equal(r.headers.get('Allow'),'POST');assert.equal(r.headers.get('Cache-Control'),'no-store');
   const denied=await app.fetch(new Request('https://example.org'+path,{method,headers:{Origin:'https://other.invalid'}}),env);assert.equal(denied.status,403);
  }
  assert.deepEqual(calls,{compute:0,native:0});
 });
 test(`${path}: limit service failure is contained and closed`,async()=>{
  for(const binding of ['RATE','COMPUTE_LIMIT'])for(const result of ['throw',null,{}, {success:false}, {success:true}]){
   const {env,send,calls}=harness();env[binding].limit=async()=>{if(result==='throw')throw Error('private diagnostic');return result};
   const args=path.includes('v2')?{project:'Demo',objective:'Test',constraints:[],notes:[],max_tokens:200,max_usd:1,model:'custom',usd_per_million:1}:{project:'Demo',objective:'Test',constraints:[],notes:[],budget_bytes:1600};
   const r=await send(path,{jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'build_project_context',arguments:args}});
   if(result?.success===true)continue;
   assert.equal(r.status,result?.success===false?429:503);assert.equal(await r.text(),'');assert.equal(calls.native,0);
  }
 });
}
test('bad JSON, UTF-8 and streamed body bounds',async()=>{
 const {env}=harness();
 for(const body of ['{',new Uint8Array([0xff])]){
  const r=await app.fetch(new Request('https://example.org/v2/mcp',{method:'POST',headers:{'Content-Type':'application/json'},body}),env);assert.equal((await r.json()).error.code,-32700);
 }
 const stream=new ReadableStream({start(c){c.enqueue(new Uint8Array(16000));c.enqueue(new Uint8Array(9000));c.close()}});
 const r=await app.fetch(new Request('https://example.org/v2/mcp',{method:'POST',headers:{'Content-Type':'application/json'},body:stream,duplex:'half'}),env);assert.equal(r.status,413);
});
