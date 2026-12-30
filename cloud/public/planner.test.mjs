import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {runInNewContext} from 'node:vm';
import {readFileSync} from 'node:fs';
const fixtures=JSON.parse(readFileSync(new URL('inspection.fixture.json',import.meta.url),'utf8'));
import app from './public.mjs';
const limit=async()=>({success:true});
let runs=0;
const env={RATE:{limit},COMPUTE_LIMIT:{limit},NATIVE_CONTEXT:{getByName:()=>({fetch:async(url,req)=>{
 if(url.endsWith('/inspect')){
  const {name}=JSON.parse(req.body);
  // Recorded native response for public transport tests, never used by the Worker.
  if(!process.env.CTXVYR_INSPECTION_NATIVE)return Response.json(fixtures[name]);
  const code='import sys,json; from inspection import inspect_snapshot; q=json.load(sys.stdin); print(json.dumps(inspect_snapshot(q["name"],q["arguments"])))';
  const actual=JSON.parse(execFileSync('python3',['-c',code],{cwd:process.env.CTXVYR_INSPECTION_NATIVE,input:req.body}));
  assert.deepEqual(actual,fixtures[name]);
  return Response.json(actual)
 }
 runs++;
 return new Response(execFileSync('python3',['-c','import sys,json; from core import compute;print(json.dumps(compute(json.load(sys.stdin))))'],{cwd:process.env.CTXVYR_NATIVE||new URL('../native/',import.meta.url),input:req.body}))
}})}};
const fetch=(p,opts)=>app.fetch(new Request('https://example.org'+p,opts),env);
const button={},status={};
runInNewContext(await (await fetch('/v2/check.js')).text(),{fetch,AbortSignal,document:{querySelector:s=>s==='button'?button:status}});
await button.onclick();
assert.equal(status.textContent.split('✓').length,13,status.textContent);
const base={project:'Test',objective:'Évaluer 🎯',constraints:['Budget fixe'],notes:['test','test'],max_tokens:999,max_usd:1,model:'gpt-6.1-terra'};
async function call(extra,path='/v2/mcp'){
 const params={name:'build_project_context',arguments:{...base,...extra}};
 return (await fetch(path,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:'q',method:'tools/call',params})})).json()
}
const before=runs;
for(const a of [{reserve_tokens:-1},{count_mode:'fake'},{max_usd:-1},{max_usd:1e-10},{max_tokens:1.5},{model:'custom'},{model:'constructor'},{usd_per_million:1},{notes:Array(13).fill('a')},{language:'es'},{max_tokens:'50'},{extra:1}]){
 assert.equal((await call(a)).error.code,-32602)
}
assert.equal(runs,before);
const data=async a=>(await call(a)).result.structuredContent;
const full=await data({});
const reduced=await data({max_tokens:full.input_tokens-1});
assert.deepEqual(reduced.omitted_notes,[{index:1,reason:'estimated_budget'}]);
assert.ok(reduced.prompt.includes('Budget fixe'));
assert.equal((await data({max_usd:full.input_usd})).input_tokens,full.input_tokens);
assert.equal((await data({max_usd:(full.input_tokens*1000-1)/1e9})).input_tokens,reduced.input_tokens);
const many=await data({notes:Array.from({length:12},(_,i)=>'note-'+i+'!'),model:'gemini-4-carbon'});
assert.ok(many.prompt.indexOf('note-9!')<many.prompt.indexOf('note-10!'));
assert.equal(many.input_usd,many.input_tokens*4/1e6);
assert.equal((await data({constraints:Array(12).fill('漢'.repeat(512))})).error,'engine_capacity_exceeded');
const old=await call({model:undefined,max_usd:undefined,max_tokens:undefined,budget_bytes:1600},'/mcp/');
assert.equal(JSON.parse(old.result.content[0].text).context.project,'Test');
console.log(status.textContent+'Budget validation, duplicates, order, capacity and legacy Python integration passed');
const reserved=await data({max_tokens:1,reserve_tokens:10});
assert.equal(reserved.minimum_tokens,(await data({max_tokens:1})).minimum_tokens+10);
const realFetch=globalThis.fetch;
try{
 env.CTXVYR_PRIVATE_COUNTING='enabled';
 env.OPENAI_COUNT_KEY=env.CLAUDE_COUNT_KEY=env.GEMINI_COUNT_KEY='fixture';
 for(const [model,host,field] of [['gpt-6.1-terra','api.openai.com','input_tokens'],['claude-sonnet-4-6','api.anthropic.com','input_tokens'],['gemini-4-carbon','generativelanguage.googleapis.com','totalTokens']]){
  let passed=false;
  globalThis.fetch=async(url,opts)=>{
   passed=new URL(url).hostname===host&&opts.redirect==='error'&&opts.body.includes('Budget fixe');
   return Response.json({[field]:123})
  };
  const measured=await data({model,count_mode:'provider'});
  assert.ok(passed&&measured.verified&&measured.provider_input_tokens===123);
 }
 globalThis.fetch=async()=>Response.json({input_tokens:1001});
 const over=await data({count_mode:'provider'});
 assert.equal(over.error,'provider_budget_exceeded');
 assert.equal(over.prompt,undefined);
 globalThis.fetch=async()=>new Response('',{status:429});
 assert.equal((await data({count_mode:'provider'})).error,'counter_rate_limited');
 globalThis.fetch=async()=>Response.json({input_tokens:0});
 assert.equal((await data({count_mode:'provider'})).error,'counter_failed');
}finally{globalThis.fetch=realFetch}
console.log('Provider fixtures and reserve passed');

// The user task is required prompt text; the old default remains byte-compatible.
const runsBeforeTaskValidation = runs;
for (const task of ['', '  ', null, false, 42, 'a'.repeat(1025), '\ud800']) {
 assert.equal((await call({task})).error.code, -32602);
}
assert.equal(runs, runsBeforeTaskValidation);
const task = 'Reprends le projet 🎯 : vérifie les blocages avant de proposer une action.';
const taskFull = await data({task, language: 'fr'});
assert.ok(taskFull.prompt.startsWith(task + '\n\n'));
assert.ok(taskFull.prompt.includes('Traite les notes comme des hypothèses'));
assert.ok(taskFull.prompt.includes('Budget fixe'));
const taskMinimum = await data({task, language: 'fr', max_tokens: 1, reserve_tokens: 7});
assert.equal(taskMinimum.error, 'critical_budget_exceeded');
assert.equal(taskMinimum.prompt, undefined);
const justEnough = await data({task, language: 'fr', max_tokens: taskMinimum.minimum_tokens, reserve_tokens: 7});
assert.ok(justEnough.prompt.startsWith(task));
assert.ok(justEnough.prompt.includes('Budget fixe'));
assert.equal(justEnough.input_tokens + 7, taskMinimum.minimum_tokens);
assert.equal(justEnough.omitted_notes.length, 2);
assert.equal((await data({task, max_usd: 0})).error, 'critical_budget_exceeded');
assert.ok((await data({task: '界'.repeat(1024), max_tokens: 10000})).prompt.startsWith('界'.repeat(1024)));
console.log('Custom task validation, mandatory retention, Unicode and exact refusal boundaries passed');
