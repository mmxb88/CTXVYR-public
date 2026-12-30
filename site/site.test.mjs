import assert from 'node:assert/strict';
import test from 'node:test';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import site from './worker.mjs';
import mcp from '../cloud/public/public.mjs';
const get=(path,method='GET')=>site.fetch(new Request('https://example.org'+path,{method}));
test('both locales serve exact assets, V2 onboarding and all advertised tools',async()=>{
 const res=await mcp.fetch(new Request('https://example.org/v2/mcp',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/list'})}),{RATE:{limit:async()=>({success:true})}});
 const tools=(await res.json()).result.tools;
 for(const [path,file,lang] of [['/','index.html','fr'],['/en/','en/index.html','en']]){
  const r=get(path);const html=await r.text();assert.equal(html,readFileSync(new URL(file,import.meta.url),'utf8'));assert.match(html,new RegExp(`<html lang="${lang}"`));
  assert.equal((html.match(/<h1>/g)||[]).length,1);assert.match(html,/id="mcp-endpoint">https:\/\/ctxvyr-mcp.maherdaoudbricki.workers.dev\/v2\/mcp<\/code>/);
  for(const tool of tools)assert.ok(html.includes(`<code>${tool.name}</code>`),tool.name);
  for(const route of [`/studio?lang=${lang}`,'/v2'])assert.ok(html.includes(`href="https://ctxvyr-mcp.maherdaoudbricki.workers.dev${route}"`));
  const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);assert.equal(new Set(ids).size,ids.length);
  for(const [,id] of html.matchAll(/href="#([^"\s]+)"/g))assert.ok(ids.includes(id),id);
  assert.match(html,/<script src="\/site.js\?v=20261230-mcp1" defer>/);assert.equal(get(path,'HEAD').body,null);
  assert.ok(r.headers.get('Content-Security-Policy').includes("script-src 'self'"));
 }
});
test('copy confirms only success and handles permission denial in both languages',async()=>{
 for(const lang of ['fr','en'])for(const success of [true,false]){
  let click,copied;const status={textContent:''};const value={textContent:'https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp'};
  const button={dataset:{copy:'mcp-endpoint'},addEventListener:(_,f)=>{click=f}};
  const document={documentElement:{lang},querySelectorAll:()=>[button],getElementById:id=>id==='copy-status'?status:value};
  runInNewContext(readFileSync(new URL('site.js',import.meta.url),'utf8'),{document,navigator:{clipboard:{writeText:async text=>{if(!success)throw Error('denied');copied=text}}}});
  await click();assert.ok(status.textContent);assert.equal(copied,success?value.textContent:undefined);
  assert.ok(success?/copiée|copied/.test(status.textContent):/indisponible|unavailable/.test(status.textContent));
 }
});
test('routes and source assets remain available',async()=>{
 for(const path of ['/style.css','/site.js','/brand.svg','/favicon.svg','/robots.txt','/sitemap.xml','/llms.txt'])assert.equal(get(path).status,200,path);
 assert.equal(get('/en').headers.get('Location'),'https://example.org/en/');assert.equal(get('/missing').status,404);assert.equal(get('/','POST').status,405);
});
