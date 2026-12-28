import {DatabaseSync} from 'node:sqlite';
import assert from 'node:assert/strict';
import test from 'node:test';
import {browserStore,attachBrowser,browserRoute} from './browser-session.mjs';
const owner='a'.repeat(64),issuer='https://fixture.invalid',end=Date.now()+1800000;
const w={mode:'owner-endurance',end,id:'endurance:'+'b'.repeat(32)+':'+(end-2000000)+':'+end};
const p={account:owner,session:crypto.randomUUID(),resource:issuer+'/mcp/',client:'demo',windowId:w.id};
function setup(){
 const db=new DatabaseSync(':memory:');
 db.exec('CREATE TABLE sessions(session TEXT PRIMARY KEY,client TEXT,resource TEXT,window_id TEXT,expires INTEGER,active INTEGER)');
 db.prepare('INSERT INTO sessions VALUES(?,?,?,?,?,1)').run(p.session,p.client,p.resource,p.windowId,end);
 const host={sql:{exec:(s,...args)=>{const rows=db.prepare(s).all(...args);return {toArray:()=>rows}}},
  ctx:{id:{name:owner}},allowed:x=>x.account===owner&&x.session===p.session};
 const store=browserStore(host);
 const auth={allowed:host.allowed,issueBrowser:store.issue,resolveBrowser:store.resolve};
 const env={PILOT_ISSUER:issuer,AUTH:{getByName:()=>auth},MEMORY_CONSENT:{renderOrDecide(req,i){
  assert.equal(req.headers.has('Cookie'),false);assert.equal(i.session,p.session);
  assert.equal(i.allowPersonal,false);return new Response('review');
 }}};
 const issue=async(scope=['ctxvyr:read'])=>{
  const h=new Headers({'Set-Cookie':'oauth=retained'});
  const done=await attachBrowser(h,auth,p,scope,w);
  assert.equal(h.getSetCookie()[0],'oauth=retained');
  if(!done)return null;
  const cookie=h.getSetCookie()[1];assert.match(cookie,/Path=\/; Secure; HttpOnly; SameSite=Strict; Max-Age=/);
  return cookie.split(';')[0];
 };
 const read=cookie=>browserRoute(new Request(issuer+'/memory/read',{headers:{Cookie:cookie,'Sec-Fetch-Site':'same-origin','Sec-Fetch-Mode':'navigate'}}),env,owner,()=>w,()=>true);
 return {db,issue,read};
}
test('scope, opaque cookie, duplicate rejection and rotation',async()=>{
 const {db,issue,read}=setup();assert.equal(await issue([]),null);
 const c=await issue();assert.equal(await (await read(c)).text(),'review');
 assert.notEqual(db.prepare('SELECT digest FROM memory_browser').get().digest,c.split('=')[1]);
 assert.equal((await read(c+'; '+c)).status,403);
 const fresh=await issue();assert.equal((await read(c)).status,403);
 assert.equal((await read(fresh)).status,200);db.close();
});
for(const sql of ['UPDATE sessions SET active=0','UPDATE sessions SET expires=1','UPDATE memory_browser SET expires=1',"UPDATE sessions SET client='other'","UPDATE sessions SET resource='other'","UPDATE sessions SET window_id='other'"])
 test(sql,async()=>{const {db,issue,read}=setup();const c=await issue();db.exec(sql);assert.equal((await read(c)).status,403);db.close()});
