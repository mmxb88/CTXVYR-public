import {relay} from './oauth-read.mjs';
const deny=status=>new Response(null,{status,headers:{'Cache-Control':'no-store'}});

// Inside the verified OAuth apiHandler only. Pass the exact body already read
// by the host. This route owns the one quota reservation for that body.
// Use the native reservation receipt. Other checks require literal booleans. Never mount as public fetch.
export async function pilotRead(request,ctx,window,body,policy,binding){
 try{
  const {id,end,mode}=window;
  const parts=typeof id==='string'&&/^endurance:[a-f0-9]{32}:([0-9]{13}):([0-9]{13})$/.exec(id);
  if(mode!=='owner-endurance'||!parts||Number(parts[2])!==end||Number(parts[1])>=end||
     typeof body!=='string'||request.method!=='POST')return deny(403);
  const issuer=policy.issuer;
  if(typeof issuer!=='string'||!issuer.startsWith('https://')||new URL(issuer).origin!==issuer)return deny(403);
  const {auth:a,props:p}=ctx;
  if(typeof p?.account!=='string'||!/^[a-f0-9]{64}$/.test(p.account)||
     typeof p.session!=='string'||!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(p.session)||
     typeof p.client!=='string'||!/^[a-zA-Z0-9._:-]{1,256}$/.test(p.client))return deny(401);
  const verified=structuredClone({auth:{userId:a.userId,scope:a.scope,clientId:a.clientId,audience:a.audience},props:p});
  const bounds={id,before:Number(parts[1]),after:end,resource:issuer+'/mcp/'};
  const authority={
   sessionAllowed:async props=>await policy.sameWindow(id)===true&&await policy.allowed(props)===true,
   eligible:account=>policy.ownerEligible(account)
  };
  const clean=new Request(request.url,{method:'POST',headers:request.headers,body});
  return await relay(clean,verified,bounds,authority,{async read(req,identity){
   const reservation=await policy.reserveRead(verified.props,body);
   if(reservation?.state==='invalid')return deny(400);
   if(reservation?.state==='refused')return deny(401);
   if(reservation?.state==='quota'){
    const response=deny(429);
    if(Number.isSafeInteger(reservation.retryAfter)&&reservation.retryAfter>0)
     response.headers.set('Retry-After',String(reservation.retryAfter));
    return response;
   }
   if(reservation?.state!=='ok')return deny(503);
   if(Date.now()>=end||await authority.sessionAllowed(verified.props)!==true||
      await authority.eligible(identity.subject)!==true||Date.now()>=end)return deny(403);
   return binding.read(req,identity);
  }});
 }catch{return deny(503)}
}

// Call inside apiHandler for the dedicated memory route before its normal
// reservation. The host supplies its existing window and owner checks.
export async function ownerMemoryRead(request,ctx,window,body,env,samePilotWindow,seedFor){
 try{
  const account=ctx.auth.userId;
  if(typeof account!=='string'||!/^[a-f0-9]{64}$/.test(account)||ctx.props.account!==account)return deny(401);
  const authority=env.AUTH.getByName(account);
  const policy={
   issuer:env.PILOT_ISSUER,
   sameWindow:id=>id===window.id&&samePilotWindow(env,window)===true,
   ownerEligible:async id=>id===account&&!!(await seedFor(env,id)),
   allowed:p=>authority.allowed(p),
   reserveRead:(p,raw)=>authority.reserveRead(p,raw)
  };
  const props=structuredClone(ctx.props);
  return await pilotRead(request,ctx,window,body,policy,{async read(req,identity){
   const snap=await authority.snapshot(props);
   if(!snap?.generation||!snap.digest)return deny(401);
   const response=await env.MEMORY_READ.read(req,identity);
   const bytes=await response.arrayBuffer();
   if(await authority.current(props,snap.generation,snap.digest)!==true)return deny(401);
   return new Response(bytes.byteLength?bytes:null,{status:response.status,headers:response.headers});
  }});
 }catch{return deny(503)}
}
