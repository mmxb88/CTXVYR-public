import {relay} from './oauth-read.mjs';
const names=['project_list','project_read','project_plan'];
const deny=status=>new Response(null,{status,headers:{'Cache-Control':'no-store'}});

// Internal only, after the host reservation and inside its snapshot/current checks.
export async function ownerRoute(req,body,ctx,env,w,reservation,sameWindow,seedFor,legacy){
 if(w.mode!=='owner-endurance'||env.MEMORY_MODE!=='owner-read')return legacy();
 if(reservation?.state!=='ok')return deny(403);
 let m;
 try{m=JSON.parse(body)}catch{return deny(400)}
 const list=m?.method==='tools/list';
 const call=m?.method==='tools/call'&&names.includes(m.params?.name);
 if(!list&&!call)return legacy();
 const base=list?await legacy():null;
 if(list&&base.status!==200)return base;
 try{
  const parts=/^endurance:[a-f0-9]{32}:([0-9]{13}):([0-9]{13})$/.exec(w.id);
  if(!parts||Number(parts[2])!==w.end)return deny(403);
  const window={before:Number(parts[1]),after:w.end,id:w.id,resource:env.PILOT_ISSUER+'/mcp/'};
  const authority={
   sessionAllowed:async p=>sameWindow(env,w)===true&&await env.AUTH.getByName(p.account).allowed(p)===true,
   eligible:async account=>!!await seedFor(env,account)
  };
  const clean=new Request(req.url,{method:req.method,headers:req.headers,body});
  const r=await relay(clean,ctx,window,authority,env.MEMORY_READ);
  if(!list)return r;
  if(r.status!==200)return base;
  const extra=await r.json(),tools=extra?.result?.tools;
  if(extra.jsonrpc!=='2.0'||extra.id!==m.id||extra.error||!Array.isArray(tools)||
    tools.length!==names.length||!names.every(n=>tools.some(t=>t?.name===n&&t.annotations?.readOnlyHint===true)))return base;
  const text=await base.clone().text();
  const sse=base.headers.get('Content-Type')?.startsWith('text/event-stream');
  const frames=sse?[...text.matchAll(/^data: *(.+)$/gm)]:[];
  if(sse&&frames.length!==1)return base;
  const v=JSON.parse(sse?frames[0][1]:text);
  if(v.jsonrpc!=='2.0'||v.id!==m.id||v.error||!Array.isArray(v.result?.tools)||
     v.result.nextCursor||v.result.tools.some(t=>names.includes(t.name)))return base;
  v.result.tools.push(...tools);
  const updated=JSON.stringify(v);
  return new Response(sse?text.replace(/^data: *(.+)$/m,()=> 'data: '+updated):updated,
   {headers:{'Content-Type':base.headers.get('Content-Type')||'application/json','Cache-Control':'no-store'}});
 }catch{return list?base:deny(503)}
}
