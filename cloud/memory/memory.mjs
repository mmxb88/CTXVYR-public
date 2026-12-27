// Private service binding only. The caller must derive identity from a verified session.
const sql={
  "create": "INSERT INTO project_memory (tenant,principal,slot,revision,modified,payload)\nSELECT ?1,?2,?3,?4,?5,?6\nWHERE (SELECT count(*) FROM project_memory WHERE tenant=?1 AND principal=?2)<25\nON CONFLICT(tenant,principal,slot) DO NOTHING RETURNING revision,modified",
  "update": "UPDATE project_memory SET revision=?4,modified=?5,payload=?6\nWHERE tenant=?1 AND principal=?2 AND slot=?3 AND revision=?7 RETURNING revision,modified",
  "read": "SELECT revision,modified,payload FROM project_memory WHERE tenant=?1 AND principal=?2 AND slot=?3",
  "list": "SELECT slot,revision,modified FROM project_memory WHERE tenant=?1 AND principal=?2 ORDER BY modified DESC,slot LIMIT 25",
  "remove": "DELETE FROM project_memory WHERE tenant=?1 AND principal=?2 AND slot=?3 AND revision=?4 RETURNING revision"
};
const ident=s=>typeof s==='string'&&/^[A-Za-z0-9_-]{1,96}$/.test(s);
const valid=(s,n=1024)=>typeof s==='string'&&s.trim()&&[...s].length<=n&&!/[\uD800-\uDFFF]/u.test(s);
function encode(p){
 if(!p||Object.keys(p).sort().join(',')!=='constraints,notes,objective,project'||!valid(p.project,100)||!valid(p.objective))return;
 if(![p.constraints,p.notes].every(a=>Array.isArray(a)&&a.length<=12&&Array.from(a).every(v=>valid(v))))return;
 const data=JSON.stringify(p);
 if(new TextEncoder().encode(data).length<=16384)return data
}
export async function run(env,session,op,arg={}){
 if(!session||session.memoryEnabled!==true||!ident(session.tenant)||!ident(session.principal)||
 !Number.isSafeInteger(session.expiresAt)||session.expiresAt<=Date.now())return {error:'forbidden'};
 const fields={list:[],read:['slot'],create:['slot','data'],update:['slot','data','revision'],remove:['slot','revision'],plan:['slot','revision','budget']};
 if(typeof op!=='string'||!Object.hasOwn(fields,op)||!arg||typeof arg!=='object'||Array.isArray(arg)||
 Object.keys(arg).sort().join(',')!==[...fields[op]].sort().join(',')||
 (op!=='list'&&!ident(arg.slot))||(fields[op].includes('revision')&&!ident(arg.revision)))return {error:'invalid'};
 const keys=[session.tenant,session.principal];
 try{
  const db=env.MEMORY;
  if(op==='list')return {items:(await db.prepare(sql.list).bind(...keys).all()).results};
  keys.push(arg.slot);
  if(op==='read'||op==='plan'){
   const row=await db.prepare(sql.read).bind(...keys).first();
   if(!row)return {error:'not_found'};
   const {revision,modified,payload}=row,data=JSON.parse(payload);
   if(op==='read')return {revision,modified,data};
   if(revision!==arg.revision)return {error:'conflict'};
   const budget=arg.budget;
   if(!budget||typeof budget!=='object'||Array.isArray(budget)||Object.keys(budget).some(k=>!['model','max_tokens','max_usd','language','usd_per_million','reserve_tokens'].includes(k)))return {error:'invalid'};
   const body=JSON.stringify({jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'build_project_context',arguments:{...data,...budget,count_mode:'local'}}});
   const res=await env.PLANNER.fetch('https://ctxvyr-mcp.internal/v2/mcp',{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json, text/event-stream'},body});
   if(!res.ok)return {error:res.status===429?'rate_limit':'unavailable'};
   const rpc=await res.json();
   if(rpc.error?.code===-32602)return {error:'invalid'};
   if(!rpc.result?.structuredContent)return {error:'unavailable'};
   return {revision,result:rpc.result.structuredContent}
  }
  if(op==='remove')return await db.prepare(sql.remove).bind(...keys,arg.revision).first()?{removed:true}:{error:'conflict'};
  const payload=encode(arg.data);
  if(!payload)return {error:'invalid'};
  keys.push(crypto.randomUUID(),Date.now(),payload);
  if(op==='update')keys.push(arg.revision);
  return await db.prepare(sql[op]).bind(...keys).first()||{error:op==='create'?'exists_or_limit':'conflict'}
 }catch{return {error:'unavailable'}}
}
