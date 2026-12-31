import assert from 'node:assert/strict';
import test from 'node:test';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
const fixtures=JSON.parse(readFileSync(new URL('inspection.fixture.json',import.meta.url),'utf8'));
import app from './public.mjs';
const base={project:'Atlas',objective:'Launch',tasks:[{id:'build',status:'pending',depends_on:[]},{id:'ship',status:'pending',depends_on:['build']}],attempts:[{task:'build',action:'test'}],claims:[{scope:'release',subject:'Atlas',predicate:'color',value:'blue',source:'notes'}]};
const select=name=>Object.fromEntries(Object.entries(structuredClone(base)).filter(([k])=>k==='project'||(k==='claims'?['compare_project_claims','audit_project_state'].includes(name):k==='attempts'?['detect_action_loops','audit_project_state'].includes(name):name!=='compare_project_claims')));
function setup(){
 const calls={compute:0,native:0};
 const env={RATE:{limit:async()=>({success:true})},COMPUTE_LIMIT:{limit:async()=>{calls.compute++;return {success:true}}},NATIVE_CONTEXT:{getByName:()=>({fetch:async(url,req)=>{
  calls.native++;
  if(!process.env.CTXVYR_INSPECTION_NATIVE){
   if(url.endsWith('/compute'))return Response.json({context_bytes:1});
   const q=JSON.parse(req.body),data=structuredClone(fixtures[q.name]);data.project=q.arguments.project;return Response.json(data);
  }
  const python=url.endsWith('/compute')?'from core import compute; q=json.load(sys.stdin); result=compute(q)':'from inspection import inspect_snapshot; q=json.load(sys.stdin); result=inspect_snapshot(q["name"],q["arguments"])';
  return new Response(execFileSync('python3',['-c','import sys,json; '+python+';print(json.dumps(result))'],{cwd:process.env.CTXVYR_INSPECTION_NATIVE,input:req.body}));
 }})}};
 const call=async(name,args,path='/v2/mcp')=>(await app.fetch(new Request('https://example.org'+path,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:17,method:'tools/call',params:{name,arguments:args}})}),env)).json();
 return {calls,call};
}
for(const name of ['compare_project_claims','review_project_tasks','detect_action_loops','audit_project_state']){
 test(`${name}: errors identify fields without exposing supplied values or spending compute`,async()=>{
  const {calls,call}=setup();
  const cases=[a=>{delete a.project;return ['/project','required']},a=>{a.project=' ';return ['/project','empty_text']},a=>{a.project='🎯'.repeat(101);return ['/project','text_too_long']},a=>{a.project='\ud800';return ['/project','invalid_unicode']},a=>{a['PRIVATE_VALUE_DO_NOT_ECHO']=true;return ['','unexpected_field']}];
  if(base.tasks&&name!=='compare_project_claims')cases.push(
   a=>{a.tasks=[];return ['/tasks','too_few_items']},a=>{a.tasks[0].status='done';return ['/tasks/0/status','invalid_choice']},a=>{a.tasks[0].id='build\n';return ['/tasks/0/id','invalid_format']},
   a=>{a.tasks[1].id='build';return ['/tasks/1/id','duplicate_task_id']},a=>{a.tasks[1].depends_on=['build','build'];return ['/tasks/1/depends_on','duplicate_item']},a=>{a.tasks[0].evidence=null;return ['/tasks/0/evidence','expected_string']});
  if(['detect_action_loops','audit_project_state'].includes(name))cases.push(a=>{a.attempts[0].task='missing';return ['/attempts/0/task','unknown_task']},a=>{a.attempts[0].action='x'.repeat(257);return ['/attempts/0/action','text_too_long']});
  if(['compare_project_claims','audit_project_state'].includes(name))cases.push(a=>{a.claims[0].value=42;return ['/claims/0/value','expected_string']},a=>{a.claims=Array(25).fill(a.claims[0]);return ['/claims','too_many_items']});
  for(const mutate of cases){const a=select(name);const [path,reason]=mutate(a);const r=await call(name,a);assert.equal(r.id,17);assert.equal(r.error.code,-32602);assert.deepEqual(r.error.data,{tool:name,path,reason});assert.ok(!JSON.stringify(r).includes('PRIVATE_VALUE_DO_NOT_ECHO'));}
  assert.deepEqual(calls,{compute:0,native:0});
 });
 test(`${name}: valid Unicode snapshot reaches native computation exactly once`,async()=>{
  const {calls,call}=setup();const a=select(name);a.project='🎯'.repeat(100);
  const r=await call(name,a);assert.equal(r.error,undefined);assert.equal(r.result.isError,false);assert.equal(r.result.structuredContent.action_authorized,false);assert.deepEqual(calls,{compute:1,native:1});
 });
}
for(const path of ['/mcp','/mcp/'])test(`${path}: invalid legacy inputs preserve compute quota; duplicates remain legal`,async()=>{
 const {call,calls}=setup();const a={project:'Atlas',objective:'Launch',constraints:[],notes:['same','same'],budget_bytes:1600};
 for(const patch of [{budget_bytes:255},{budget_bytes:16385},{budget_bytes:256.5},{budget_bytes:true},{notes:null},{constraints:[null]},{notes:Array(13).fill('note')},{project:' '}]){
  const r=await call('build_project_context',{...a,...patch},path);assert.equal(r.error.code,-32602);assert.ok(r.error.data.path);}
 assert.deepEqual(calls,{compute:0,native:0});
 const valid=await call('build_project_context',a,path);assert.equal(valid.result.isError,false);assert.deepEqual(calls,{compute:1,native:1});
});
test('semantic refusals and absent dependencies remain native decisions',{skip:!process.env.CTXVYR_INSPECTION_NATIVE},async()=>{
 const {call}=setup();let a=select('review_project_tasks');a.tasks[0].status='complete';
 let r=await call('review_project_tasks',a);assert.equal(r.result.isError,true);assert.equal(r.result.structuredContent.error,'completion_evidence_required');
 a=select('review_project_tasks');a.tasks[0].depends_on=['ship'];r=await call('review_project_tasks',a);assert.equal(r.result.structuredContent.error,'cyclic_dependencies');
 a=select('review_project_tasks');a.tasks[1].depends_on=['external'];r=await call('review_project_tasks',a);assert.equal(r.result.isError,false);assert.equal(r.result.structuredContent.progress.tasks.find(t=>t.key==='task:ship').effective,'blocked');
});

test('V2 planner identifies invalid budget fields before native compute',async()=>{
 const {call,calls}=setup();
 const valid={project:'Atlas',objective:'Launch',constraints:[],notes:[],model:'custom',usd_per_million:1,max_tokens:500,max_usd:0.01};
 const cases=[
  [{max_tokens:0},'/max_tokens','out_of_range'],[{max_tokens:2.5},'/max_tokens','expected_integer'],
  [{max_usd:-1},'/max_usd','out_of_range'],[{max_usd:'0.01'},'/max_usd','expected_number'],
  [{max_usd:0.0000000001},'/max_usd','invalid_precision'],[{usd_per_million:0.0001},'/usd_per_million','out_of_range'],
  [{usd_per_million:1.0001},'/usd_per_million','invalid_precision'],[{reserve_tokens:-1},'/reserve_tokens','out_of_range'],
  [{model:'unknown'},'/model','invalid_choice'],[{language:'de'},'/language','invalid_choice'],
  [{count_mode:'unknown'},'/count_mode','invalid_choice'],[{notes:[' ']},'/notes/0','empty_text'],
  [{task:''},'/task','empty_text'],[{PRIVATE_VALUE_DO_NOT_ECHO:true},'','unexpected_field'],
  [{model:'claude-sonnet-4-6'},'/usd_per_million','custom_model_only']
 ];
 for(const endpoint of ['/v2/mcp','/v2/mcp/']){
  for(const [patch,path,reason] of cases){
   const result=await call('build_project_context',{...valid,...patch},endpoint);
   assert.equal(result.error.code,-32602);assert.deepEqual(result.error.data,{tool:'build_project_context',path,reason});
   assert.ok(!JSON.stringify(result).includes('PRIVATE_VALUE_DO_NOT_ECHO'));
  }
  const missing={...valid};delete missing.usd_per_million;
  const result=await call('build_project_context',missing,endpoint);
  assert.deepEqual(result.error.data,{tool:'build_project_context',path:'/usd_per_million',reason:'required_for_custom_model'});
 }
 assert.deepEqual(calls,{compute:0,native:0});
});
