// Internal host only. Never register approval as a client-callable MCP tool.
const shape=(obj,keys)=>obj && typeof obj==='object' && !Array.isArray(obj)
 && Object.keys(obj).length===keys.length && keys.every(k=>Object.hasOwn(obj,k));
const id=v=>typeof v==='string' && /^[A-Za-z0-9_-]{1,96}$/.test(v);
const text=(v,n)=>typeof v==='string' && !!v.trim() && v.isWellFormed() && [...v].length<=n;
const list=v=>Array.isArray(v) && v.length<=12 && Array.from(v).every(x=>text(x,1024));

export async function fingerprint(op,args,identity){
 const keys=op==='create'?['slot','data']:op==='update'?['slot','revision','data']:op==='remove'?['slot','revision']:null;
 if(!keys||!shape(args,keys)||!id(args.slot)||(op!=='create'&&!id(args.revision)))return null;
 const values=['ctxvyr-memory-v1',identity.resource,identity.tenant,identity.principal,identity.generation,identity.client_id,op,args.slot,args.revision??null];
 if(op!=='remove'){
  const d=args.data;
  if(!shape(d,['project','objective','constraints','notes'])||!text(d.project,100)||!text(d.objective,1024)
     ||!list(d.constraints)||!list(d.notes)||new TextEncoder().encode(JSON.stringify(d)).length>16384)return null;
  values.push(d.project,d.objective,d.constraints,d.notes)
 }
 const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(values)));
 return Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')
}

export const live=` FROM memory_access a JOIN memory_membership m
 ON a.tenant=m.tenant AND a.principal=m.principal AND a.generation=m.generation
 WHERE a.digest=?1 AND a.audience=?2 AND a.tenant=?3 AND a.principal=?4
 AND a.generation=?5 AND a.client_id=?6 AND a.issued<=?7 AND a.expires>?7
 AND a.revoked=0 AND m.enabled=1 AND m.valid_until>?7
 AND CASE WHEN ?8='remove' THEN a.can_delete ELSE a.can_write END=1`;

// Host must authenticate the human and show the exact operation before calling once.
export async function approve(db,identity,op,args){
 const fp=await fingerprint(op,args,identity);
 if(!fp)return false;
 const sql=`INSERT INTO memory_confirmation(grant_digest,operation_digest,approved_at,deadline)
 SELECT a.digest,?9,?7,min(a.expires,m.valid_until,?7+300000)`+live+
 ` ON CONFLICT(grant_digest,operation_digest) DO UPDATE SET approved_at=excluded.approved_at,
 deadline=excluded.deadline RETURNING deadline`;
 return !!await query(db,identity,op,fp,sql)
}
function query(db,i,op,fp,sql){
 return db.prepare(sql).bind(i.digest,i.resource,i.tenant,i.principal,i.generation,i.client_id,Date.now(),op,fp).first()
}
export async function consume(db,identity,op,fp){
 const sql=`DELETE FROM memory_confirmation WHERE grant_digest=?1 AND operation_digest=?9
 AND approved_at<=?7 AND deadline>?7 AND EXISTS(SELECT 1`+live+`) RETURNING deadline`;
 const row=await query(db,identity,op,fp,sql);
 return !!row && row.deadline>Date.now()
}
