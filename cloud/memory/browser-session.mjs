import {ownerConsent} from './pilot-consent.mjs';
const name='__Host-ctxvyr-memory';
const hex=bytes=>Array.from(bytes,x=>x.toString(16).padStart(2,'0')).join('');
const digest=async s=>hex(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))));
const valid=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);

// Use inside the existing account Durable Object. Both methods are synchronous
// and must use the same SQL store and allowed() as the OAuth sessions.
export function browserStore(host){
 const sql=host.sql;
 sql.exec('CREATE TABLE IF NOT EXISTS memory_browser (digest TEXT PRIMARY KEY, session TEXT UNIQUE NOT NULL, client TEXT NOT NULL, resource TEXT NOT NULL, window_id TEXT NOT NULL, expires INTEGER NOT NULL)');
 return {
  issue(p,key,end){
   if(!valid(key)||!Number.isSafeInteger(end)||!host.allowed(p))return false;
   const now=Date.now();
   const [row]=sql.exec('SELECT expires FROM sessions WHERE session=? AND active=1',p.session).toArray();
   const expires=Math.min(end,row?.expires,now+900000);
   if(!Number.isSafeInteger(expires)||expires<=now)return false;
   sql.exec('DELETE FROM memory_browser WHERE expires<=?',now);
   sql.exec('INSERT INTO memory_browser VALUES(?,?,?,?,?,?) ON CONFLICT(session) DO UPDATE SET digest=excluded.digest,client=excluded.client,resource=excluded.resource,window_id=excluded.window_id,expires=excluded.expires',key,p.session,p.client,p.resource,p.windowId,expires);
   return expires;
  },
  resolve(key){
   if(!valid(key))return null;
   const rows=sql.exec(`SELECT s.session,s.client,s.resource,s.window_id,min(s.expires,b.expires) AS deadline
    FROM memory_browser b JOIN sessions s ON s.session=b.session
    WHERE b.client=s.client AND b.resource=s.resource AND b.window_id=s.window_id AND b.digest=? AND s.active=1 AND b.expires>? AND s.expires>?`,key,Date.now(),Date.now()).toArray();
   if(rows.length!==1)return null;
   const r=rows[0],props={account:host.ctx.id.name,session:r.session,client:r.client,resource:r.resource,windowId:r.window_id};
   return host.allowed(props)?{props,expiresAt:r.deadline}:null;
  }
 };
}

// Invoke only after successful completeAuthorization. Preserve OAuth cookies.
export async function attachBrowser(headers,authority,p,scope,window){
 if(window.mode!=='owner-endurance'||window.id!==p.windowId||
    !Array.isArray(scope)||!scope.includes('ctxvyr:read'))return false;
 const token=hex(crypto.getRandomValues(new Uint8Array(32)));
 const expires=await authority.issueBrowser(p,await digest(token),window.end);
 const ttl=Math.floor((expires-Date.now())/1000);
 if(!Number.isSafeInteger(expires)||expires>window.end||ttl<1||ttl>900)return false;
 headers.append('Set-Cookie',name+'='+token+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+ttl);
 headers.set('Cache-Control','no-store');
 return true;
}

// Account is the sole configured owner, never selected by request parameters.
export async function browserRoute(req,env,owner,activeWindow,seedFor){
 const base=env.PILOT_ISSUER;
 const headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer',
  'Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
  'Content-Type':'text/html; charset=utf-8'};
 const closed=()=>new Response(null,{status:403,headers});
 if(!valid(owner)||!base?.startsWith('https://'))return closed();
 // An external navigation cannot carry a Strict cookie. The next click can.
 if(req.url===base+'/memory'&&req.method==='GET')
  return new Response('<!doctype html><html lang="fr"><title>CTXVYR</title><h1>CTXVYR</h1><a href="/memory/read">Examiner les accès / Review access</a></html>',{headers});
 if(req.url!==base+'/memory/read')return closed();
 const resolve=async()=>{
  const pairs=(req.headers.get('Cookie')||'').split(';').map(x=>x.trim()).filter(x=>x.startsWith(name+'='));
  if(pairs.length!==1)return null;
  const token=pairs[0].slice(name.length+1);
  if(!valid(token))return null;
  const key=await digest(token);
  const row=await env.AUTH.getByName(owner).resolveBrowser(key);
  if(row?.props?.account!==owner)return null;
  return {props:row.props,expiresAt:row.expiresAt,entitledUntil:row.expiresAt,
   scope:['ctxvyr:read'],browserSession:key,allowPersonal:false,
   language:/^en/i.test(req.headers.get('Accept-Language')||'')?'en':'fr'};
 };
 return ownerConsent(req,env,resolve,activeWindow,seedFor);
}
