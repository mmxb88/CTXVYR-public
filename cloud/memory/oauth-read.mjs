import {serveRead} from './gateway.mjs';
const lookup=`SELECT a.tenant,a.principal,a.generation,a.client_id,a.consent_id,
 min(a.expires,m.valid_until) AS expiresAt,1 AS can_read,0 AS can_write,0 AS can_delete
 FROM memory_oauth_read a JOIN memory_membership m
 ON a.tenant=m.tenant AND a.principal=m.principal AND a.generation=m.generation
 WHERE a.issuer=?1 AND a.audience=?2 AND a.client_id=?3 AND a.subject=?4
 AND a.session_id=?5 AND a.window_id=?6 AND a.granted<=?7 AND a.expires>?7
 AND a.revoked=0 AND m.enabled=1 AND m.valid_until>?7`;
const reject=status=>new Response(null,{status,headers:{'Cache-Control':'no-store'}});
const opaque=v=>typeof v==='string'&&/^[a-zA-Z0-9._:-]{1,256}$/.test(v);

// Call only from the OAuth provider's verified apiHandler after its own checks.
export async function relay(request,ctx,window,authority,binding){
 try{
  const a=ctx.auth,p=ctx.props;
  if(!a||!p||!Number.isSafeInteger(window.before)||Date.now()<window.before||!Array.isArray(a.scope)||!a.scope.includes('ctxvyr:read')||
     a.userId!==p.account||a.clientId!==p.client||a.audience!==p.resource||
     p.resource!==window.resource||p.windowId!==window.id||request.url!==window.resource||
     request.method!=='POST'||!Number.isSafeInteger(window.after)||window.after<=Date.now())return reject(401);
  const issuer=new URL(window.resource).origin;
  if(request.headers.has('Origin')&&request.headers.get('Origin')!==issuer)return reject(403);
  const identity={issuer,audience:p.resource,subject:p.account,client:p.client,session:p.session,window:p.windowId,until:window.after};
  const allowed=async()=>await authority.sessionAllowed(p)===true&&await authority.eligible(p.account)===true&&Date.now()>=window.before&&Date.now()<window.after;
  if(!await allowed())return reject(403);
  const headers=new Headers();
  for(const key of ['Content-Type','Accept','MCP-Protocol-Version'])if(request.headers.has(key))headers.set(key,request.headers.get(key));
  const clean=new Request('https://memory.internal/mcp',{method:'POST',headers,body:request.body,duplex:'half'});
  const res=await binding.read(clean,identity);
  return await allowed()?res:reject(403)
 }catch{return reject(503)}
}

// Only accessible through a dedicated service binding. No issuer fallback.
export async function receive(req,identity,env){
 try{
  const issuer=env.MEMORY_OAUTH_ISSUER;
  if(!issuer||!issuer.startsWith('https://')||new URL(issuer).origin!==issuer)return reject(404);
  const i=structuredClone(identity);
  if(!i||i.issuer!==issuer||i.audience!==issuer+'/mcp/'||
     ![i.subject,i.session,i.client,i.window].every(opaque)||
     !Number.isSafeInteger(i.until)||i.until<=Date.now()||
     req.headers.has('Authorization')||req.headers.has('Cookie'))return reject(401);
  const resolve=async()=>{
   const row=await env.AUTH.prepare(lookup).bind(issuer,i.audience,i.client,i.subject,i.session,i.window,Date.now()).first();
   if(row)row.expiresAt=Math.min(row.expiresAt,i.until);
   return row
  };
  return await serveRead(req,env,resolve)
 }catch{return reject(503)}
}
