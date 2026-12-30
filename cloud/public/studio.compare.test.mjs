import assert from 'node:assert/strict';import test from 'node:test';import {readFileSync} from 'node:fs';import{runInNewContext}from'node:vm';
const source=readFileSync(new URL('studio.js',import.meta.url),'utf8');
class El{value='';files=[];children=[];style={};hidden=false;append(el){this.children.push(el)}replaceChildren(){this.children=[]}setAttribute(){}focus(){}scrollIntoView(){}click(){this.clicked=true}}
function harness(search = "", browserLanguage = "en-CA"){
 const nodes={},downloads=[],calls=[];const el=id=>nodes[id]??=new El();
 for(const [id,value]of Object.entries({project:'Atlas',goal:'Ship a usable product',rules:'Budget free\nRead only',notes:'A\nA\nB',task:'Review blockers',model:'custom',tokens:'1000',cash:'1',rate:'2',reserve:'10',volume:'100'}))el(id).value=value;
 const document={documentElement:{},getElementById:el,querySelectorAll:()=>[],createElement:tag=>Object.assign(new El(),{tag})};
 const navigator={language:browserLanguage};const fetch=async(...a)=>{calls.push(a);throw Error('unexpected network')};const context={document,navigator,location:{search},URLSearchParams,fetch,TextEncoder,AbortController,innerWidth:400,Blob,URL:{createObjectURL:blob=>{downloads.push(blob);return'blob:x'},revokeObjectURL(){}},confirm:()=>true,setTimeout:()=>1,clearTimeout(){}};
 const helpers=runInNewContext(source+'\n({projectFromForm,strictProjectJSON,compareProjects,listChanges,getComparison:()=>comparison})',context);
 const model=()=>JSON.parse(JSON.stringify(helpers.projectFromForm()));
 async function compare(text,size=new TextEncoder().encode(text).length){el('compare-file').files=[{size,text:async()=>text}];await el('compare-file').onchange()}
 async function load(text){el('project-file').files=[{size:text.length,text:async()=>text}];await el('project-file').onchange()}
 return{el,helpers,model,compare,load,calls,downloads};
}
test('exact local diff preserves duplicate counts, mandatory field change and note order',async()=>{
 const h=harness(),old=h.model();old.inputs.notes=['B','A','D'];old.inputs.constraints=['Read only'];old.inputs.task='Old task';old.budget.max_tokens=500;
 const now=h.model();await h.compare(JSON.stringify(old));const d=JSON.parse(JSON.stringify(h.helpers.getComparison()));
 assert.deepEqual(d.fields,[{key:'task',before:'Old task',after:'Review blockers'},{key:'tokens',before:500,after:1000}]);
 assert.deepEqual(d.constraints.added,[{value:'Budget free',count:1}]);assert.deepEqual(d.notes.added,[{value:'A',count:1}]);assert.deepEqual(d.notes.removed,[{value:'D',count:1}]);assert.equal(d.notes.reordered,true);
 assert.deepEqual(d.notes.before,['B','A','D']);assert.deepEqual(d.notes.after,['A','A','B']);assert.equal(d.independent_evidence,false);assert.equal(d.action_authorized,false);assert.deepEqual(h.model(),now);assert.equal(h.calls.length,0);
 h.el('download-comparison').onclick();assert.deepEqual(JSON.parse(await h.downloads.at(-1).text()),d);
});
test('no change, pure reorder, insertion without reorder, different project refusal',async()=>{
 const h=harness(),p=h.model();await h.compare(JSON.stringify(p));assert.equal(h.helpers.getComparison().fields.length,0);assert.match(h.el('compare-output').children[0].textContent,/No change/);
 const reorder=structuredClone(p);reorder.inputs.notes=['B','A','A'];await h.compare(JSON.stringify(reorder));assert.equal(h.helpers.getComparison().notes.reordered,true);assert.equal(h.helpers.getComparison().notes.added.length,0);
 const insertion=structuredClone(p);insertion.inputs.notes=['A','B'];await h.compare(JSON.stringify(insertion));assert.equal(h.helpers.getComparison().notes.reordered,false);
 const foreign=structuredClone(p);foreign.inputs.project='Different';await h.compare(JSON.stringify(foreign));assert.equal(h.helpers.getComparison(),null);assert.match(h.el('file-status').textContent,/names differ/);assert.deepEqual(h.model(),p);assert.equal(h.calls.length,0);
});
test('strict import and comparison reject duplicate/escaped duplicate keys, nested/oversized/foreign without changing fields',async()=>{
 const h=harness(),p=h.model(),s=JSON.stringify(p);
 const invalid=[s.replace('"schema":','"schema":"foreign","schema":'),s.replace('"project":','"pro\\u006aect":"Fake","project":'),s.replace('"max_tokens":','"max_tokens":2,"max_tokens":'),s+'{}','{bad',s.replace('"notes":','"notes":null,"notes":'),JSON.stringify({...p,inputs:{...p.inputs,notes:['x\ny']}}),JSON.stringify({...p,budget:{...p.budget,model:'constructor'}})];
 for(const v of invalid){await h.compare(v);assert.equal(h.helpers.getComparison(),null);assert.match(h.el('file-status').textContent,/Invalid or oversized/);await h.load(v);assert.deepEqual(h.model(),p);}
 await h.compare(s,131073);assert.equal(h.helpers.getComparison(),null);
 const tricky=structuredClone(p);tricky.inputs.notes=['text "quoted" \\ slash 😃','<img src=x onerror=alert(1)>'];await h.compare(JSON.stringify(tricky));assert.ok(h.helpers.getComparison());assert.deepEqual(h.model(),p);assert.equal(h.calls.length,0);
});
test('file selection races, form changes, close and locale reset invalidate compare download',async()=>{
 const h=harness(),p=h.model(),text=JSON.stringify(p);let release;
 h.el('compare-file').files=[{size:text.length,text:()=>new Promise(r=>release=r)}];const pending=h.el('compare-file').onchange();h.el('goal').value='Edited';h.el('form').oninput();release(text);await pending;assert.equal(h.helpers.getComparison(),null);assert.equal(h.el('compare-panel').hidden,true);
 h.el('compare-file').files=[{size:text.length,text:()=>new Promise(r=>release=r)}];const older=h.el('compare-file').onchange();await h.compare(JSON.stringify({...p,inputs:{...p.inputs,objective:'Newest'}}));release(text);await older;assert.equal(h.helpers.getComparison().fields[0].before,'Newest');
 h.el('close-comparison').onclick();assert.equal(h.helpers.getComparison(),null);h.el('download-comparison').onclick();assert.equal(h.downloads.length,0);
 await h.compare(text);h.el('lang').onclick();assert.equal(h.helpers.getComparison(),null);assert.equal(h.calls.length,0);
});
test('exact JSON scanner handles valid escaped string and surrogate pairs',()=>{
 const h=harness(),p=h.model();p.inputs.objective='é 🌎 \u0000 "quoted" \\';const text=JSON.stringify(p);assert.deepEqual(JSON.parse(JSON.stringify(h.helpers.strictProjectJSON(text))),p);
 const duplicate=text.replace('"objective":','"obje\\u0063tive":"other","objective":');assert.throws(()=>h.helpers.strictProjectJSON(duplicate));
});

test('explicit locale follows landing page; unsupported locale falls back to browser',()=>{
 for(const [search,browser,expected] of [['?lang=en','fr-CA','en'],['?lang=fr','en-CA','fr'],['','fr-CA','fr'],['','en-CA','en'],['?lang=xx','fr-CA','fr'],['?lang=xx','en-CA','en']]){
  const h=harness(search,browser);assert.equal(h.model().language,expected);assert.equal(h.calls.length,0);
 }
});
