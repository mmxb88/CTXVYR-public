import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {runInNewContext} from 'node:vm';
import app from './public.mjs';
const limit=async()=>({success:true});
let runs=0;
const env={RATE:{limit},COMPUTE_LIMIT:{limit},NATIVE_CONTEXT:{getByName:()=>({fetch:async(_,req)=>{
 runs++;
 return new Response(execFileSync('python3',['-c','import sys,json; from core import compute;print(json.dumps(compute(json.load(sys.stdin))))'],{cwd:process.env.CTXVYR_NATIVE||new URL('../native/',import.meta.url),input:req.body}))
}})}};
const fetch=(p,opts)=>app.fetch(new Request('https://example.org'+p,opts),env);
const button={},status={};
runInNewContext(await (await fetch('/v2/check.js')).text(),{fetch,AbortSignal,document:{querySelector:s=>s==='button'?button:status}});
await button.onclick();
assert.equal(status.textContent.split('✓').length,7,status.textContent);
const base={project:'Test',objective:'Évaluer 🎯',constraints:['Budget fixe'],notes:['test','test'],max_tokens:999,max_usd:1,model:'gpt-6.1-terra'};
async function call(extra,path='/v2/mcp'){
 const params={name:'build_project_context',arguments:{...base,...extra}};
 return (await fetch(path,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:'q',method:'tools/call',params})})).json()
}
const before=runs;
for(const a of [{max_usd:-1},{max_usd:1e-10},{max_tokens:1.5},{model:'custom'},{model:'constructor'},{usd_per_million:1},{notes:Array(13).fill('a')},{language:'es'},{max_tokens:'50'},{extra:1}]){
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