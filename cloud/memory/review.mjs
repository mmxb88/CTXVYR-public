// Only the authenticated first-party host may call this module.
import {fingerprint,live} from './confirmation.mjs';

const issue=`INSERT INTO memory_review(grant_digest,operation_digest,challenge,started,deadline)
 SELECT a.digest,?9,?10,?7,min(a.expires,m.valid_until,?7+300000,?11)`+live+
 ` ON CONFLICT(grant_digest,operation_digest) DO UPDATE SET challenge=excluded.challenge,
 started=excluded.started,deadline=excluded.deadline,decision=NULL,decided_at=NULL RETURNING deadline`;
const decide=`UPDATE memory_review SET decision=?11,decided_at=?7
 WHERE grant_digest=?1 AND operation_digest=?9 AND challenge=?10 AND decision IS NULL
 AND started<=?7 AND deadline>?7 AND EXISTS(SELECT 1`+live+`) RETURNING decision`;

function escape(value){
 return String(value).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
  .replace(/[\u061c\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g,c=>'[U+'+c.codePointAt(0).toString(16)+']')
}
function answer(status,body=''){
 return new Response(body,{status,headers:{
  'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store',
  'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
  'X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'
 }})
}
async function bind(session,origin,nonce){
 const bytes=new TextEncoder().encode(JSON.stringify([session,origin,nonce]));
 return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('')
}

export async function review(req,db,origin,context){
 try{
  const {identity:i,session,expiresAt,op,args}=structuredClone(context);
  if(!origin||!origin.startsWith('https://')||new URL(origin).origin!==origin||req.url!==origin+'/memory/confirm')return answer(404);
  if(!i||typeof session!=='string'||session.length<16||!Number.isSafeInteger(expiresAt)||expiresAt<=Date.now())return answer(403);
  const fp=await fingerprint(op,args,i);
  if(!fp)return answer(400);
  const en=context.language==='en';
  const t=(fr,english)=>en?english:fr;
  function query(sql,challenge,last){
   const now=Date.now();
   if(expiresAt<=now)return null;
   return db.prepare(sql).bind(i.digest,i.resource,i.tenant,i.principal,i.generation,i.client_id,now,op,fp,challenge,last).first()
  }
  if(req.method==='POST'){
   if(req.headers.get('Origin')!==origin||req.headers.get('Sec-Fetch-Site')!=='same-origin')return answer(403);
   if(req.headers.get('Content-Type')!=='application/x-www-form-urlencoded'||!req.body)return answer(415);
   const bytes=[];
   for await(const part of req.body){
    if(bytes.length+part.length>256)return answer(413);
    bytes.push(...part)
   }
   const form=new URLSearchParams(new TextDecoder().decode(new Uint8Array(bytes)));
   const nonce=form.get('nonce'),choice=form.get('decision');
   if(form.size!==2||!nonce||!/^[0-9a-f-]{36}$/.test(nonce)||!['allow','deny'].includes(choice))return answer(400);
   const result=await query(decide,await bind(session,origin,nonce),choice==='allow'?1:0);
   if(!result)return answer(409,t('Demande expirée ou déjà traitée.','Expired or already processed.'));
   return answer(200,result.decision===1?t('Autorisation unique accordée. La modification reste à exécuter.','Approved once. The change has not yet run.'):t('Demande refusée.','Request declined.'))
  }
  if(req.method!=='GET')return answer(405);
  if(req.headers.get('Sec-Fetch-Site')!=='same-origin'||req.headers.get('Sec-Fetch-Mode')!=='navigate'||req.headers.has('Sec-Purpose'))return answer(403);
  const nonce=crypto.randomUUID();
  const row=await query(issue,await bind(session,origin,nonce),expiresAt);
  if(!row)return answer(403);
  const label={create:t('Créer le projet','Create project'),update:t('Remplacer le projet','Replace project'),remove:t('Supprimer le projet','Delete project')}[op];
  const field=(name,v)=>'<dt>'+name+'</dt><dd><bdi>'+escape(v)+'</bdi></dd>';
  return answer(200,`<!doctype html><html lang="${en?'en':'fr'}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CTXVYR · ${label}</title><style>
body{background:#f1f6f3;color:#12382f;font:16px/1.5 system-ui;margin:0}main{max-width:640px;margin:4vh auto;padding:24px;overflow-wrap:anywhere}
section{background:white;border:1px solid #dbe7de;border-radius:18px;padding:20px}dt{font-weight:650}dd{margin:0 0 12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eff5f0;padding:14px;border-radius:10px}
form{display:flex;flex-wrap:wrap;gap:12px}button{font:inherit;min-height:48px;border:1px solid;border-radius:10px;padding:10px 16px;background:white;color:#134535;cursor:pointer}
button[value=allow]{background:${op==='remove'?'#9c2528':'#145744'};color:white}</style>
<main><strong>CTXVYR · ${t('Mémoire privée','Private memory')}</strong><h1>${label}</h1><section>
<dl>${field(t('Organisation','Organization'),i.tenant)}${field(t('Compte','Account'),i.principal)}${field('Client',i.client_id)}${field(t('Projet','Project'),args.slot)}
${args.revision?field(t('Révision','Revision'),args.revision):''}</dl>
${op==='remove'?'<strong>'+t('Cette action supprimera la révision indiquée.','This will delete the specified revision.')+'</strong>':'<h2>'+t('Contenu proposé','Proposed content')+'</h2><pre>'+escape(JSON.stringify(args.data,null,2))+'</pre>'}
<p>${t('Une seule utilisation avant le','Single use until')} ${new Date(row.deadline).toISOString()}.</p>
<form method="post" action="/memory/confirm"><input type="hidden" name="nonce" value="${nonce}"><button name="decision" value="deny">${t('Refuser','Decline')}</button><button name="decision" value="allow">${label}</button></form>
</section></main></html>`)
 }catch{return answer(503)}
}
