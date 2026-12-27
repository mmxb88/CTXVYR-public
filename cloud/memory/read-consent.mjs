// Private host binding. Identity must come from a live, verified OAuth session.
const active=` AND NOT EXISTS(SELECT 1 FROM memory_logout WHERE issuer=?1 AND subject=?2 AND session_id=?4)`;
export const enrollSql=`INSERT INTO memory_enrollment
 (issuer,subject,client_id,session_id,window_id,challenge,workspace,opened,deadline,expires,entitled_until)
 SELECT ?1,?2,?3,?4,?5,?7,?9,?6,min(?6+300000,?8,?10),min(?6+3600000,?8,?10),?10
 WHERE ?10>?6 AND NOT EXISTS(SELECT 1 FROM memory_identity WHERE issuer=?1 AND subject=?2)`+active+
 ` ON CONFLICT(issuer,subject,client_id,session_id,window_id) DO UPDATE SET
 challenge=excluded.challenge,workspace=excluded.workspace,opened=excluded.opened,deadline=excluded.deadline,
 expires=excluded.expires,entitled_until=excluded.entitled_until,decision=NULL,decided=NULL
 RETURNING workspace AS tenant,workspace AS principal,expires,deadline`;
export const acceptSql=`UPDATE memory_enrollment SET decision=?9,decided=?6,expires=min(expires,?8),deadline=min(deadline,?8)
 WHERE issuer=?1 AND subject=?2 AND client_id=?3 AND session_id=?4 AND window_id=?5
 AND challenge=?7 AND decision IS NULL AND opened<=?6 AND deadline>?6 AND ?8>?6 AND entitled_until=?10
 AND NOT EXISTS(SELECT 1 FROM memory_identity WHERE issuer=?1 AND subject=?2)`+active+' RETURNING decision';
export async function closeSession(env,i){
 if(!env.MEMORY_OAUTH_ISSUER||i?.issuer!==env.MEMORY_OAUTH_ISSUER||!opaque(i.subject)||!opaque(i.session))return false;
 await env.AUTH.prepare('INSERT OR IGNORE INTO memory_logout VALUES(?1,?2,?3,?4) RETURNING ended').bind(i.issuer,i.subject,i.session,Date.now()).first();
 return true
}
const member=` FROM memory_identity i JOIN memory_membership m
 ON m.tenant=i.tenant AND m.principal=i.principal AND m.generation=i.generation
 WHERE i.issuer=?1 AND i.subject=?2 AND m.enabled=1 AND m.valid_until>?6`+active;
export const openSql=`INSERT INTO memory_read_request
 (issuer,subject,client_id,session_id,window_id,tenant,principal,generation,challenge,opened,deadline,expires)
 SELECT ?1,?2,?3,?4,?5,i.tenant,i.principal,i.generation,?7,?6,
 min(?6+300000,?8,m.valid_until),min(?6+3600000,?8,m.valid_until)`+member+
 ` ON CONFLICT(issuer,subject,client_id,session_id,window_id) DO UPDATE SET
 tenant=excluded.tenant,principal=excluded.principal,generation=excluded.generation,challenge=excluded.challenge,
 opened=excluded.opened,deadline=excluded.deadline,expires=excluded.expires,decision=NULL,decided=NULL
 RETURNING tenant,principal,expires,deadline`;
export const decisionSql=`UPDATE memory_read_request SET decision=?9,decided=?6,expires=min(expires,?8),deadline=min(deadline,?8)
 WHERE issuer=?1 AND subject=?2 AND client_id=?3 AND session_id=?4 AND window_id=?5
 AND challenge=?7 AND decision IS NULL AND opened<=?6 AND deadline>?6 AND ?8>?6
 AND EXISTS(SELECT 1`+member+` AND i.tenant=memory_read_request.tenant
 AND i.principal=memory_read_request.principal AND i.generation=memory_read_request.generation
 AND m.valid_until>=memory_read_request.expires) RETURNING decision`;
function reply(status,body=''){
 return new Response(body,{status,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store',
 'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff',
 'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"}})
}
const safe=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const opaque=s=>typeof s==='string'&&/^[a-zA-Z0-9._:-]{1,256}$/.test(s);
export async function readConsent(req,env,context){
 try{
  const issuer=env.MEMORY_OAUTH_ISSUER,origin=env.CONSENT_HOST_ORIGIN;
  if(!issuer||!origin||![issuer,origin].every(v=>v.startsWith('https://')&&new URL(v).origin===v)
     ||req.url!==origin+'/memory/read')return reply(404);
  const i=structuredClone(context);
  if(!i||i.issuer!==issuer||i.audience!==issuer+'/mcp/'||![i.subject,i.client,i.session,i.window].every(opaque)
     ||!Number.isSafeInteger(i.until)||i.until<=Date.now()||!opaque(i.browserSession)||i.browserSession.length<32
     ||req.headers.get('Sec-Fetch-Site')!=='same-origin')return reply(403);
  const personal=env.PERSONAL_ENROLLMENT==='enabled'&&i.allowPersonal===true&&Number.isSafeInteger(i.entitledUntil)&&i.entitledUntil>Date.now();
  const t=(fr,en)=>i.language==='en'?en:fr;
  async function query(sql,nonce,extra=[]){
   const input=new TextEncoder().encode(JSON.stringify([origin,i.browserSession,nonce]));
   const sha=await crypto.subtle.digest('SHA-256',input);
   const challenge=Array.from(new Uint8Array(sha),b=>b.toString(16).padStart(2,'0')).join('');
   const now=Date.now();
   if(i.until<=now)return null;
   return env.AUTH.prepare(sql).bind(issuer,i.subject,i.client,i.session,i.window,now,challenge,i.until,...extra).first()
  }
  if(req.method==='POST'){
   if(req.headers.get('Origin')!==origin)return reply(403);
   if(req.headers.get('Content-Type')!=='application/x-www-form-urlencoded'||!req.body)return reply(415);
   const bytes=[];
   for await(const part of req.body){
    if(bytes.length+part.length>256)return reply(413);
    bytes.push(...part)
   }
   const form=new URLSearchParams(new TextDecoder().decode(new Uint8Array(bytes)));
   const choice=form.get('decision'),nonce=form.get('nonce');
   if(form.size!==2||!nonce||!/^[a-f0-9-]{36}$/.test(nonce)||!['allow','deny'].includes(choice))return reply(400);
   const decision=choice==='allow'?1:0;
   let row=await query(decisionSql,nonce,[decision]);
   if(!row&&personal)row=await query(acceptSql,nonce,[decision,i.entitledUntil]);
   if(!row)return reply(409,t('Demande expirée ou déjà traitée.','Expired or already handled.'));
   return reply(200,row.decision?t('Lecture autorisée pour cette session.','Read access granted for this session.'):t('Lecture refusée pour cette session.','Read access denied for this session.'))
  }
  if(req.method!=='GET')return reply(405);
  if(req.headers.get('Sec-Fetch-Mode')!=='navigate'||req.headers.has('Sec-Purpose'))return reply(403);
  const nonce=crypto.randomUUID();
  let row=await query(openSql,nonce);
  const enrolling=!row&&personal;
  if(enrolling)row=await query(enrollSql,nonce,['personal_'+crypto.randomUUID(),i.entitledUntil]);
  if(!row)return reply(403,t('Aucun espace actif associé.','No active workspace linked.'));
  const title=enrolling?t('Créer un espace personnel et autoriser la lecture ?','Create a personal workspace and allow read access?'):t('Autoriser la lecture de mes projets ?','Allow access to read my projects?');
  return reply(200,`<!doctype html><html lang="${t('fr','en')}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CTXVYR · ${title}</title><style>
body{background:#f1f6f3;color:#12382f;font:16px/1.5 system-ui;margin:0}main{max-width:620px;margin:5vh auto;padding:20px;overflow-wrap:anywhere}
section{background:white;border:1px solid #dbe7de;border-radius:18px;padding:20px}dt{font-weight:650}dd{margin:0 0 10px}
form{display:flex;gap:12px;flex-wrap:wrap}button{padding:12px 16px;border:1px solid;border-radius:10px;background:white;font:inherit;color:#134535}button[value=allow]{background:#145744;color:white}</style>
<main><strong>CTXVYR · ${t('Mémoire privée','Private memory')}</strong><h1>${title}</h1><section>
<dl><dt>Client</dt><dd>${safe(i.client)}</dd><dt>${t('Organisation','Organization')}</dt><dd>${safe(row.tenant)}</dd><dt>${t('Compte','Account')}</dt><dd>${safe(row.principal)}</dd></dl>
<p>${t('Ce client pourra lister et lire tous vos projets de cet espace et préparer leur contexte. Il ne pourra ni modifier ni supprimer vos données. Refuser retire aussi son accès en lecture pour cette session.','This client can list and read all your projects in this workspace and prepare their context. It cannot change or delete your data. Declining also revokes its read access for this session.')}</p>
<p>${t('Accès au plus tard jusqu’au','Access ends no later than')} ${new Date(row.expires).toISOString()}</p>
<p>${t('Répondez avant le','Respond before')} ${new Date(row.deadline).toISOString()}</p>
<form method="post" action="/memory/read"><input type="hidden" name="nonce" value="${nonce}"><button name="decision" value="deny">${t('Refuser','Decline')}</button><button name="decision" value="allow">${enrolling?t('Créer et autoriser','Create and allow'):t('Autoriser la lecture','Allow read access')}</button></form></section></main></html>`)
 }catch{return reply(503)}
}
