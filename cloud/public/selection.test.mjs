import test from 'node:test';import assert from 'node:assert/strict';import app from './public.mjs';
const base={project:'Atlas',objective:'Validate mobile checkout',constraints:['No paid services'],notes:['Garden flowers are green','Mobile checkout payment fails'],model:'custom',usd_per_million:1,max_tokens:1000,max_usd:1};
async function call(extra){const a={...base,...extra};const env={RATE:{limit:async()=>({success:true})},COMPUTE_LIMIT:{limit:async()=>({success:true})},NATIVE_CONTEXT:{getByName:()=>({fetch:async()=>Response.json({context:{project:a.project,checkpoint:'fixture',entries:[a.objective,...a.constraints,...a.notes].map((value,i)=>({id:String(i),value,kind:i===0?'objective':i<=a.constraints.length?'constraint':'hypothesis'}))},omitted:0})})}};return (await (await app.fetch(new Request('https://example.org/v2/mcp',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'build_project_context',arguments:a}})}),env)).json()).result.structuredContent;}
test('opt-in selection recovers a late matching note under the same budget',async()=>{
 let compared=false;
 for(let budget=50;budget<150;budget++){
  const old=await call({max_tokens:budget});const ranked=await call({max_tokens:budget,note_selection:'lexical_relevance'});
  if(!old.error&&!ranked.error&&old.selected_note_indices.length===1&&ranked.selected_note_indices.length===1&&ranked.selected_note_indices[0]===1){
   assert.deepEqual(old.selected_note_indices,[0]);assert.deepEqual(ranked.selected_note_indices,[1]);assert.ok(ranked.input_tokens<=budget);assert.ok(ranked.prompt.includes('No paid services'));compared=true;break;
  }
 }
 assert.ok(compared);
});
test('equal scores preserve order, duplicate notes remain distinct and Unicode works',async()=>{
 const r=await call({objective:'Vérifier paiement',notes:['PAIEMENT accepté','paiement accepté'],note_selection:'lexical_relevance'});
 assert.deepEqual(r.selected_note_indices,[0,1]);assert.equal(r.note_selection,'lexical_relevance');
});
