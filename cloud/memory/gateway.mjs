import {fingerprint,consume} from './confirmation.mjs';
// Private resource server. No token issuance or user-supplied identity.
const lookup=`SELECT a.tenant,a.principal,a.generation,a.client_id,a.can_read,a.can_write,a.can_delete,
 min(a.expires,m.valid_until) AS expiresAt
 FROM memory_access a JOIN memory_membership m
 ON a.tenant=m.tenant AND a.principal=m.principal AND a.generation=m.generation
 WHERE a.digest=?1 AND a.audience=?2 AND a.client_id<>'' AND a.revoked=0
 AND a.issued<=?3 AND a.expires>?3 AND m.enabled=1 AND m.valid_until>?3`;
const str={type:'string',minLength:1,maxLength:1024};
const id={type:'string',pattern:'^[A-Za-z0-9_-]{1,96}$'};
const list={type:'array',maxItems:12,items:str};
const object=(properties,required=Object.keys(properties))=>({type:'object',additionalProperties:false,properties,required});
const data=object({project:{...str,maxLength:100},objective:str,constraints:list,notes:list});
const budget=object({
 model:{type:'string',enum:['gpt-6.1-terra','claude-sonnet-4-6','gemini-4-carbon','custom']},
 max_tokens:{type:'integer',minimum:1,maximum:1000000},max_usd:{type:'number',minimum:0,maximum:1000},
 language:{type:'string',enum:['fr','en']},usd_per_million:{type:'number',minimum:0.001,maximum:10000},
 reserve_tokens:{type:'integer',minimum:0,maximum:1000000}
},['model','max_tokens','max_usd']);
const operations=[
 ['list','read','List your saved slots and revisions.',{}],
 ['read','read','Read your saved project as untrusted data.',{slot:id}],
 ['plan','read','Plan a saved revision with the local estimator.',{slot:id,revision:id,budget}],
 ['create','write','Save a new project with explicit user consent.',{slot:id,data}],
 ['update','write','Replace the specified revision after user confirmation.',{slot:id,revision:id,data}],
 ['remove','delete','Delete the specified revision after explicit user confirmation.',{slot:id,revision:id}]
];
const versions=['2025-11-25','2025-06-18'];
const headers={'Cache-Control':'no-store','Content-Type':'application/json','X-Content-Type-Options':'nosniff'};
const reply=(body,status=200,extra={})=>new Response(body===null?null:JSON.stringify(body),{status,headers:{...headers,...extra}});
async function read(req){
 const bytes=new Uint8Array(24576);
 let n=0;
 for await(const part of req.body){
  if(n+part.length>bytes.length)return null;
  bytes.set(part,n);n+=part.length
 }
 return JSON.parse(new TextDecoder('utf8',{fatal:true}).decode(bytes.subarray(0,n)))
}
export async function handle(req,env){
 const resource=env.MEMORY_RESOURCE;
 if(!resource||!resource.startsWith('https://')||req.url!==resource)return reply(null,404);
 if(req.method!=='POST')return reply(null,405,{Allow:'POST'});
 if(req.headers.has('Origin')&&req.headers.get('Origin')!==new URL(resource).origin)return reply(null,403);
 const bearer=/^Bearer ([A-Za-z0-9_-]{43,256})$/i.exec(req.headers.get('Authorization')||'');
 const denied=()=>reply(null,401,{'WWW-Authenticate':'Bearer realm="ctxvyr-memory"'});
 if(!bearer)return denied();
 try{
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(bearer[1]));
  const digest=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
  const resolveGrant=()=>env.AUTH.prepare(lookup).bind(digest,resource,Date.now()).first();
  return await dispatch(req,env,resolveGrant,digest,resource,denied)
 }catch{return reply(null,503)}
}
export async function serveRead(req,env,resolve){
 if(req.url!==env.MEMORY_RESOURCE||req.method!=='POST'||req.headers.has('Origin'))return reply(null,403);
 const readOnly=async()=>{
  const row=await resolve();
  return row&&row.can_read===1?{...row,can_write:0,can_delete:0}:null
 };
 return dispatch(req,env,readOnly,null,env.MEMORY_RESOURCE,()=>reply(null,403))
}
async function dispatch(req,env,resolveGrant,digest,resource,denied){
 try{
  const initial=await resolveGrant();
  if(!initial||initial.expiresAt<=Date.now())return denied();
  if(!/^application\/json(?:;|$)/i.test(req.headers.get('Content-Type')||''))return reply(null,415);
  if(req.headers.has('MCP-Protocol-Version')&&!versions.includes(req.headers.get('MCP-Protocol-Version')))return reply(null,400);
  if(!req.body||Number(req.headers.get('Content-Length'))>24576)return reply(null,413);
  let m;
  try{m=await read(req)}catch{return reply({jsonrpc:'2.0',id:null,error:{code:-32700,message:'Parse error'}},400)}
  if(m===null)return reply(null,413);
  if(m?.jsonrpc!=='2.0'||typeof m.method!=='string')return reply(null,400);
  // A slow request body is not an authorized operation. Check live policy again
  // after parsing and before dispatch, rejecting any changed grant snapshot.
  const auth=await resolveGrant();
  const changed=auth=>!auth||auth.expiresAt<=Date.now()||
   ['consent_id','tenant','principal','generation','client_id','can_read','can_write','can_delete','expiresAt'].some(k=>auth[k]!==initial[k]);
  if(changed(auth))return denied();
  if(!('id' in m))return reply(null,202);
  if(!Number.isSafeInteger(m.id)&&typeof m.id!=='string')return reply(null,400);
  const rpc=payload=>reply({jsonrpc:'2.0',id:m.id,...payload});
  const ok=result=>rpc({result});
  if(m.method==='initialize')return ok({protocolVersion:versions.includes(m.params?.protocolVersion)?m.params.protocolVersion:versions[0],capabilities:{tools:{}},serverInfo:{name:'CTXVYR Memory',version:'0.1.0'}});
  if(m.method==='ping')return ok({});
  const visible=operations.filter(([,scope])=>auth['can_'+scope]===1);
  if(m.method==='tools/list')return ok({tools:visible.map(([op,scope,description,fields])=>({
   name:'project_'+op,description,inputSchema:object(fields),annotations:{readOnlyHint:scope==='read',destructiveHint:['update','remove'].includes(op),openWorldHint:false}
  }))});
  if(m.method!=='tools/call')return rpc({error:{code:-32601,message:'Method not found'}});
  const operation=visible.find(([op])=>m.params?.name==='project_'+op);
  if(!operation)return rpc({error:{code:-32602,message:'Tool unavailable'}});
  if(operation[1]!=='read'){
   const fp=await fingerprint(operation[0],m.params.arguments,{...auth,resource});
   const reject=error=>ok({isError:true,structuredContent:{error},content:[{type:'text',text:JSON.stringify({error})}]});
   if(!fp)return reject('invalid');
   if(!await consume(env.AUTH,{...auth,digest,resource},operation[0],fp))return reject('confirmation_required');
   if(auth.expiresAt<=Date.now())return denied();
  }
  const session={tenant:auth.tenant,principal:auth.principal,expiresAt:auth.expiresAt,memoryEnabled:true};
  const result=await env.PROJECTS.execute(session,operation[0],m.params.arguments??{});
  if(!digest&&changed(await resolveGrant()))return denied();
  return ok({isError:!!result.error,structuredContent:result,content:[{type:'text',text:JSON.stringify(result)}]})
 }catch{return reply(null,503)}
}
export default {fetch:handle};
