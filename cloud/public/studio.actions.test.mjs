// Run with node studio.actions.test.mjs. No browser, network or clipboard access.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

class Element {
 style={};
 children=[];
 isConnected=true;
 append(el){this.children.push(el)}
 replaceChildren(){this.children=[]}
 setAttribute(){}
 focus(){this.focused=true}
 scrollIntoView(){}
 select(){this.selected=true}
 querySelector(tag){return this.children.find(el=>el.tag===tag)}
}
const nodes={};
const el=id=>nodes[id]??=new Element();
const document={documentElement:{},getElementById:el,querySelectorAll:()=>[],
 createElement:tag=>Object.assign(new Element(),{tag})};
let copied;
const navigator={language:'fr-CA',clipboard:{writeText:text=>{copied=text}}};
const x={budget_bytes:700,constraints:['No ads'],notes:['Try blue']};
const y={context_bytes:575,omitted:1,context:{project:'Atlas',entries:[
 {id:'0',kind:'objective',value:'Launch a website'},
 {id:'1',kind:'constraint',value:'No ads'}
]}};
const source=readFileSync(new URL('studio.js',import.meta.url),'utf8');
const render=runInNewContext(source+'\n(x,y)=>{state={x,y};render()}',{document,navigator});
const button=label=>el('tools').children.find(v=>v.textContent===label);
render(x,y);
await button('Copier pour une IA').onclick();
assert.equal(el('result').children.at(-1).querySelector('pre').textContent,copied);
assert.match(copied,/trois étapes/);
assert.match(copied,/No ads/);
assert.doesNotMatch(copied,/Try blue/);
let submitted=false;
el('form').requestSubmit=()=>{submitted=true};
button('Réessayer avec 16 384 octets').onclick();
assert.equal(el('budget').value,16384);
assert.ok(submitted);
button('Modifier le projet').onclick();
assert.ok(el('form').focused);
el('lang').onclick();
y.context.entries.push({id:'2',kind:'hypothesis',value:'Try blue'});
render({...x,budget_bytes:16384},{...y,context_bytes:747,omitted:0});
assert.equal(button('Retry with 16,384 bytes'),undefined);
await button('Copy for AI').onclick();
assert.match(copied,/three-step plan/);
assert.match(copied,/Try blue/);
navigator.clipboard=undefined;
await button('Copy summary').onclick();
const field=el('result').querySelector('textarea');
assert.ok(field.selected&&field.readOnly);
assert.doesNotMatch(field.value,/three-step plan/);
assert.match(field.value,/Try blue/);
el('form').oninput();
assert.equal(el('tools').children.length,0);
console.log('Studio actions passed');
