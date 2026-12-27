import {approve} from './confirmation.mjs';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import {createHash,randomBytes} from 'node:crypto';
import {handle} from './gateway.mjs';
import {run} from './memory.mjs';

const resource='https://memory.internal/mcp';
const db=new DatabaseSync(':memory:'), acl=new DatabaseSync(':memory:');
db.exec(readFileSync(new URL('schema.sql',import.meta.url),'utf8'));
acl.exec(readFileSync(new URL('access.sql',import.meta.url),'utf8'));
const adapter=db=>({prepare(sql){const st=db.prepare(sql);return {bind(...args){const p=Object.fromEntries(args.map((x,i)=>['?'+(i+1),x]));return {first:()=>st.get(p),all:()=>({results:st.all(p)})}}}}});
const memory={MEMORY:adapter(db)};
const data={project:'Synthetic',objective:'Verify revoked access',constraints:[],notes:[]};
const hash=t=>createHash('sha256').update(t).digest('hex');
const scenarios=[
 ['unchanged',()=>{},200,1],
 ['grant revoked',d=>acl.prepare('UPDATE memory_access SET revoked=1 WHERE digest=?').run(d),401,0],
 ['membership disabled',()=>acl.exec('UPDATE memory_membership SET enabled=0'),401,0],
 ['generation rotated',()=>acl.exec("UPDATE memory_membership SET generation='v2'"),401,0],
 ['grant expired',d=>acl.prepare('UPDATE memory_access SET expires=? WHERE digest=?').run(Date.now()-1,d),401,0],
 ['write removed',d=>acl.prepare('UPDATE memory_access SET can_write=0 WHERE digest=?').run(d),401,0],
];
let failures=0;
for(const [label,change,expected,expectedCalls] of scenarios){
 acl.exec('DELETE FROM memory_access; DELETE FROM memory_membership');db.exec('DELETE FROM project_memory');
 const token=randomBytes(32).toString('base64url'),digest=hash(token),now=Date.now();
 acl.prepare("INSERT INTO memory_membership VALUES('org','user','v1',1,?)").run(now+90000);
 acl.prepare("INSERT INTO memory_access VALUES(?,'org','user','v1','client',?,1,1,1,?,?,0)").run(digest,resource,now-5000,now+60000);
 let firstLookup,bodyController,lookups=0,calls=0;
 const ready=new Promise(resolve=>firstLookup=resolve);
 const env={MEMORY_RESOURCE:resource,AUTH:{prepare(sql){const st=acl.prepare(sql);return {bind(...args){return {first(){const row=st.get(Object.fromEntries(args.map((v,i)=>['?'+(i+1),v])));if(++lookups===1)firstLookup();return row}}}}}},PROJECTS:{execute(...args){calls++;return run(memory,...args)}}};
 assert.ok(await approve(adapter(acl),{digest,resource,tenant:'org',principal:'user',generation:'v1',client_id:'client'},'create',{slot:'case',data}));
 const stream=new ReadableStream({start(c){bodyController=c}});
 const request=new Request(resource,{method:'POST',duplex:'half',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:stream});
 const pending=handle(request,env);
 await ready;
 change(digest);
 bodyController.enqueue(new TextEncoder().encode(JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'project_create',arguments:{slot:'case',data}}})));bodyController.close();
 const result=await pending;
 const saved=db.prepare('SELECT count(*) AS n FROM project_memory').get().n;
 try{assert.equal(result.status,expected);assert.equal(calls,expectedCalls);assert.equal(saved,expectedCalls);console.log(label+': PASS');}
 catch(e){failures++;console.log(label+': FAIL '+JSON.stringify({status:result.status,calls,saved,expected,expectedCalls}));}
}
db.close();acl.close();
assert.equal(failures,0);
