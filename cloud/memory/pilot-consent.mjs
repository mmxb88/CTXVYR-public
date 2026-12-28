// Interactive host only. resolveBrowser authenticates the current browser
// against server-side state on each call. Never derive its result from a form.
const deny=status=>new Response(null,{status,headers:{'Cache-Control':'no-store'}});
export async function ownerConsent(req,env,resolveBrowser,activePilotWindow,seedFor){
 try{
  const issuer=env.PILOT_ISSUER;
  if(!issuer?.startsWith('https://')||new URL(issuer).origin!==issuer||
     req.url!==issuer+'/memory/read')return deny(404);
  if(!['GET','POST'].includes(req.method)||req.headers.has('Authorization')||
     req.headers.get('Sec-Fetch-Site')!=='same-origin'||
     (req.method==='POST'&&req.headers.get('Origin')!==issuer))return deny(403);
  // Finish bounded input before checking session lifetime and authorization.
  const headers=new Headers();
  for(const k of ['Content-Type','Origin','Sec-Fetch-Site','Sec-Fetch-Mode','Sec-Purpose'])
   if(req.headers.has(k))headers.set(k,req.headers.get(k));
  const bytes=[];
  if(req.method==='POST'){
   if(!req.body)return deny(400);
   for await(const chunk of req.body){
    if(bytes.length+chunk.length>256)return deny(413);
    bytes.push(...chunk);
   }
  }
  const clean=new Request(req.url,{headers,method:req.method,body:req.method==='POST'?new Uint8Array(bytes):undefined});
  async function resolve(){
   const session=structuredClone(await resolveBrowser(req));
   const p=session?.props,w=activePilotWindow(env);
   if(!p||!w||w.mode!=='owner-endurance'||p.windowId!==w.id||
      !/^endurance:[a-f0-9]{32}:[0-9]{13}:[0-9]{13}$/.test(w.id)||
      Number(w.id.split(':')[3])!==w.end||Number(w.id.split(':')[2])>Date.now()||
      p.resource!==issuer+'/mcp/'||typeof p.account!=='string'||!/^[a-f0-9]{64}$/.test(p.account)||
      typeof p.session!=='string'||!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(p.session)||
      !Array.isArray(session.scope)||!session.scope.includes('ctxvyr:read')||
      !Number.isSafeInteger(session.expiresAt)||!Number.isSafeInteger(session.entitledUntil)||
      !await seedFor(env,p.account)||await env.AUTH.getByName(p.account).allowed(p)!==true)return null;
   const until=Math.min(w.end,session.expiresAt,session.entitledUntil);
   if(until<=Date.now())return null;
   return {issuer,audience:p.resource,subject:p.account,client:p.client,session:p.session,window:w.id,
    browserSession:session.browserSession,language:session.language,until,
    entitledUntil:session.entitledUntil,allowPersonal:session.allowPersonal===true};
  }
  const identity=await resolve();
  if(!identity)return deny(403);
  let response,body;
  try{
   response=await env.MEMORY_CONSENT.renderOrDecide(clean,identity);
   body=await response.arrayBuffer();
  }catch{
   // An interrupted decision may have committed. Close this session on ambiguity.
   if(req.method==='POST')await env.MEMORY_CONSENT.logout(identity);
   return deny(503);
  }
  if(JSON.stringify(await resolve().catch(()=>null))!==JSON.stringify(identity)){
   if(req.method==='POST'&&response.ok){
    if(await env.MEMORY_CONSENT.logout(identity)!==true)return deny(503);
   }
   return deny(403);
  }
  return new Response(body.byteLength?body:null,{status:response.status,headers:response.headers});
 }catch{return deny(503)}
}
