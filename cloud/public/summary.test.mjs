import assert from 'node:assert/strict';
import test from 'node:test';
import {readFileSync} from 'node:fs';
import app from './public.mjs';
const fixtures=JSON.parse(readFileSync(new URL('inspection.fixture.json',import.meta.url),'utf8'));
const input={project:'Atlas',objective:'Launch',claims:[{scope:'release',subject:'Atlas',predicate:'color',value:'blue',source:'caller'}],tasks:[{id:'build',status:'pending',depends_on:[]}],attempts:[{task:'build',action:'test'}]};
async function call(name,data){
 const keys=name==='compare_project_claims'?['project','claims']:name==='review_project_tasks'?['project','objective','tasks']:name==='detect_action_loops'?['project','objective','tasks','attempts']:Object.keys(input);
 const env={RATE:{limit:async()=>({success:true})},COMPUTE_LIMIT:{limit:async()=>({success:true})},NATIVE_CONTEXT:{getByName:()=>({fetch:async()=>Response.json(data)})}};
 const args=Object.fromEntries(keys.map(k=>[k,input[k]]));
 return (await app.fetch(new Request('https://example.org/v2/mcp',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:7,method:'tools/call',params:{name,arguments:args}})}),env)).json();
}
const pointer=(object,path)=>path.split('/').slice(1).reduce((value,key)=>value[key],object);
for(const [name,fixture] of Object.entries(fixtures))test(`${name}: additive summary, native payload unchanged, resolvable pointers`,async()=>{
 const result=(await call(name,fixture)).result;assert.equal(result.isError,false);
 const {summary,...native}=result.structuredContent;assert.deepEqual(native,fixture);
 assert.deepEqual(JSON.parse(result.content[0].text),result.structuredContent);
 assert.equal(summary.scope,'caller_snapshot');assert.equal(summary.evidence_verified,false);assert.equal(summary.action_authorized,false);
 for(const item of summary.review_items)assert.ok(pointer(native,item.path));
 assert.ok(summary.review_items.length<=8);
 if(name==='compare_project_claims'){
  assert.deepEqual(summary.counts,{unresolved_claim_groups:1});
  assert.equal(summary.review_items[0].kind,'claim_disagreement');
 }else{
  assert.deepEqual(summary.counts.task_states,{blocked:1,pending:1});assert.equal(summary.counts.ready_for_review_tasks,1);
 }
 if(name.includes('loops')||name==='audit_project_state'){
  assert.equal(summary.counts.tasks_needing_loop_review,1);
  assert.ok(summary.review_items.some(x=>x.kind==='repeated_attempts'));
  assert.ok(!summary.review_items.some(x=>x.kind==='task_review'&&x.task==='task:build'));
 }
});
test('bounded queue keeps full counts and reports omitted review items',async()=>{
 const data=structuredClone(fixtures.audit_project_state);
 data.claims.disagreements=Array.from({length:24},()=>structuredClone(data.claims.disagreements[0]));
 const result=(await call('audit_project_state',data)).result.structuredContent;
 assert.equal(result.summary.counts.unresolved_claim_groups,24);assert.equal(result.summary.review_items.length,8);
 assert.equal(result.summary.omitted_review_items,18); // 24 claims + one loop + one blocked task.
 assert.deepEqual(result.summary.review_items.slice(0,3).map(i=>i.kind),['claim_disagreement','repeated_attempts','blocked_task']);
 assert.equal(result.summary.review_items.filter(i=>i.kind==='claim_disagreement').length,6);
 assert.deepEqual(result.summary.omitted_by_kind,{claim_disagreement:18});
 assert.equal(result.claims.disagreements.length,24);
});
test('completed tasks are counted without a suggestion to repeat them',async()=>{
 const data=structuredClone(fixtures.review_project_tasks);data.progress.tasks[0].effective='complete';data.progress.tasks[0].ready_for_review=true;
 const result=(await call('review_project_tasks',data)).result.structuredContent;
 assert.deepEqual(result.summary.counts.task_states,{blocked:1,complete:1});
 assert.equal(result.summary.review_items.some(i=>i.task==='task:build'),false);
 assert.equal(result.evidence_verified,false);
});
test('no issues produces an empty queue, not an authorization',async()=>{
 const data=structuredClone(fixtures.compare_project_claims);data.claims.disagreements=[];
 const result=(await call('compare_project_claims',data)).result.structuredContent;
 assert.deepEqual(result.summary.review_items,[]);assert.equal(result.summary.omitted_review_items,0);
 assert.equal(result.summary.action_authorized,false);
});
test('native semantic refusals are preserved without a fabricated summary',async()=>{
 for(const error of ['completion_evidence_required','cyclic_dependencies']){
  const data={error,action_authorized:false};const result=(await call('review_project_tasks',data)).result;
  assert.equal(result.isError,true);assert.deepEqual(result.structuredContent,data);
 }
});
test('inconsistent native scope or missing sections fail closed',async()=>{
 for(const patch of [{action_authorized:true},{evidence_verified:true},{snapshot_only:false},{project:'Other'},{progress:{}},{progress:{tasks:[{key:'task:a',effective:'pending'}]}}]){
  const result=await call('review_project_tasks',{...fixtures.review_project_tasks,...patch});
  assert.equal(result.error.code,-32603);assert.equal(result.result,undefined);
 }
});

test('every present category remains visible and omissions reconcile',async()=>{
 const data=structuredClone(fixtures.audit_project_state);
 data.claims.disagreements=Array.from({length:12},()=>structuredClone(data.claims.disagreements[0]));
 data.progress.tasks.push({key:'task:extra',effective:'pending',ready_for_review:true});
 const first=(await call('audit_project_state',data)).result.structuredContent.summary;
 const second=(await call('audit_project_state',data)).result.structuredContent.summary;
 assert.deepEqual(first,second);
 assert.deepEqual(first.review_items.slice(0,4).map(x=>x.kind),['claim_disagreement','repeated_attempts','blocked_task','task_review']);
 assert.equal(new Set(first.review_items.map(x=>x.path)).size,8);
 assert.equal(Object.values(first.omitted_by_kind).reduce((a,b)=>a+b,0),first.omitted_review_items);
 assert.equal(first.omitted_review_items,7);
});
test('single category preserves native order without unnecessary omission',async()=>{
 const data=structuredClone(fixtures.compare_project_claims);
 data.claims.disagreements=Array.from({length:9},()=>structuredClone(data.claims.disagreements[0]));
 const s=(await call('compare_project_claims',data)).result.structuredContent.summary;
 assert.deepEqual(s.review_items.map(x=>x.path),Array.from({length:8},(_,i)=>'/claims/disagreements/'+i));
 assert.deepEqual(s.omitted_by_kind,{claim_disagreement:1});
 data.claims.disagreements.length=2;
 const small=(await call('compare_project_claims',data)).result.structuredContent.summary;
 assert.deepEqual(small.omitted_by_kind,{});assert.equal(small.omitted_review_items,0);
});
