'use strict';
const $=id=>document.getElementById(id);
let language=new URLSearchParams(location.search).get('lang')==='en'?'en':'fr',generation=0,active=null,result=null,rpcId=0;
const words={
 title:['Où en est votre projet ?','Where does your project stand?'],intro:['Repérez les contradictions, les tâches bloquées et les tentatives répétées dans les informations fournies.','Find disagreements, blocked tasks and repeated attempts in the information you provide.'],scope:['Données fictives ou non sensibles uniquement. Traitement temporaire, sans mémoire persistante. Les preuves fournies ne sont pas vérifiées.','Fictional or non-sensitive data only. Temporary processing, no persistent memory. Supplied evidence is unverified.'],input:['Votre état de projet','Your project snapshot'],help:['Chargez l’exemple Atlas puis adaptez le JSON : affirmations, tâches et tentatives, de la plus ancienne à la plus récente.','Load Atlas and edit the JSON: claims, tasks and attempts, oldest first.'],example:['Charger Atlas','Load Atlas'],label:['Données du projet (JSON)','Project data (JSON)'],run:['Examiner le projet','Review project'],result:['Points à examiner','Review items'],limits:['Ces indications ne constituent ni une autorisation d’agir, ni une preuve de complétion.','These findings do not authorize actions or prove completion.'],download:['Exporter le résultat JSON','Export result JSON'],details:['Résultat complet du moteur','Complete engine result'],docs:['Format des données et limites du moteur','Input format and engine limits'],loading:['Analyse en cours…','Reviewing…'],done:['Analyse terminée. Résultat fondé uniquement sur les données fournies.','Review complete. Results reflect only the supplied data.'],invalid:['JSON invalide : corrigez le document avant de réessayer.','Invalid JSON: correct the document before trying again.'],large:['Document trop volumineux (limite de requête : 24 576 octets).','Document too large (request limit: 24,576 bytes).'],network:['Connexion interrompue ou délai dépassé. Réessayez manuellement.','Connection interrupted or timed out. Retry manually.'],quota:['Limite temporaire atteinte. Attendez avant de réessayer.','Temporary rate limit reached. Wait before retrying.'],unexpected:['Réponse du moteur inattendue. Aucun résultat affiché.','Unexpected engine response. No result displayed.'],replace:['Remplacer le document actuel par Atlas ?','Replace the current document with Atlas?'],empty:['Aucun point à examiner signalé. Cela ne prouve pas que le projet est terminé.','No review items reported. This does not prove the project is complete.'],omitted:['Autres points dans le résultat complet : ','More items in the complete result: '],claim_disagreement:['Affirmations contradictoires','Conflicting claims'],repeated_attempts:['Tentatives répétées','Repeated attempts'],blocked_task:['Tâche bloquée','Blocked task'],task_review:['Tâche à examiner','Task ready for review']};
const t=key=>words[key][language==='fr'?0:1];
function translate(){document.documentElement.lang=language;$('language').textContent=language==='fr'?'English':'Français';document.querySelectorAll('[data-t]').forEach(el=>el.textContent=t(el.dataset.t));}
function clear(){generation++;active?.abort();active=null;result=null;$('run').disabled=false;$('cards').replaceChildren();$('raw').textContent='';$('omissions').textContent='';$('details').hidden=true;$('download').hidden=true;$('status').textContent='';}
function add(parent,tag,text){const el=document.createElement(tag);el.textContent=text;parent.append(el);return el;}
function view(data){
 if(!data||data.error||data.action_authorized!==false||data.evidence_verified!==false||data.snapshot_only!==true)throw Error('unexpected');
 const s=data.summary;if(!s||s.scope!=='caller_snapshot'||s.action_authorized!==false||s.evidence_verified!==false||!Array.isArray(s.review_items)||s.review_items.length>8||!Number.isSafeInteger(s.omitted_review_items)||s.omitted_review_items<0)throw Error('unexpected');
 // Validate every pointer before rendering any result.
 const rows=s.review_items.map(item=>{
  if(!['claim_disagreement','repeated_attempts','blocked_task','task_review'].includes(item.kind)||typeof item.path!=='string'||!/^\/(claims\/disagreements|loops\/items|progress\/tasks)\/\d+$/.test(item.path))throw Error('unexpected');
  const row=item.path.split('/').slice(1).reduce((v,k)=>v?.[k],data);
  if(!row||typeof row!=='object')throw Error('unexpected');return {item,row};
 });
 return {s,rows};
}
function render(data){
 const {s,rows}=view(data);$('cards').replaceChildren();
 if(!rows.length)add($('cards'),'p',t('empty'));
 for(const {item,row} of rows){const card=add($('cards'),'article','');add(card,'h3',t(item.kind));if(item.task)add(card,'p',item.task.replace(/^task:/,''));
  if(item.kind==='claim_disagreement'){add(card,'p',[row.scope,row.subject,row.predicate].join(' · '));for(const alt of row.alternatives||[])add(card,'p',String(alt.value));}
  else if(item.kind==='repeated_attempts')add(card,'p',String(row.attempts_recorded)+(language==='fr'?' tentatives enregistrées. Examinez ce qui empêche de progresser.':' recorded attempts. Review what is preventing progress.'));
  else if(item.kind==='task_review')add(card,'p',language==='fr'?'Cette tâche peut être examinée selon les dépendances déclarées.':'This task can be reviewed based on the declared dependencies.');
  else for(const reason of row.reasons||[]){
   const dependency=String(reason).match(/^dependency_incomplete:task:(.+)$/);
   add(card,'p',dependency?(language==='fr'?'Dépend de la tâche inachevée : ':'Depends on unfinished task: ')+dependency[1]:(language==='fr'?'Blocage déclaré. Consultez les détails du moteur.':'Reported blocker. See the complete engine result.'));
  }
 }
 $('omissions').textContent=s.omitted_review_items?t('omitted')+s.omitted_review_items:'';
 $('raw').textContent=JSON.stringify(data,null,2);$('details').hidden=false;$('download').hidden=false;
}
$('snapshot').oninput=clear;
$('language').onclick=()=>{const saved=result;clear();language=language==='fr'?'en':'fr';translate();if(saved){result=saved;render(saved);$('status').textContent=t('done');}};
$('example').onclick=()=>{if($('snapshot').value.trim()&&!confirm(t('replace')))return;clear();$('snapshot').value=JSON.stringify({project:'Atlas',objective:language==='fr'?'Préparer un site à faire valider':'Prepare a website for review',claims:['passed','pending'].map((value,i)=>({scope:'release',subject:'mobile tests',predicate:'status',value,source:'note '+(i+1)})),tasks:[{id:'tests',status:'pending',depends_on:[]},{id:'release',status:'pending',depends_on:['tests']}],attempts:Array.from({length:4},()=>({task:'tests',action:'repeat unchanged test'}))},null,2);};
$('form').onsubmit=async event=>{
 event.preventDefault();clear();let args;try{args=JSON.parse($('snapshot').value);}catch{$('status').textContent=t('invalid');return;}
 const id=generation,controller=new AbortController();active=controller;const timer=setTimeout(()=>controller.abort(),20000);$('run').disabled=true;$('status').textContent=t('loading');
 try{
  async function rpc(method,params){const n=method.startsWith('notifications/')?undefined:++rpcId;const body=JSON.stringify({jsonrpc:'2.0',id:n,method,params});if(new TextEncoder().encode(body).length>24576)throw Error('large');
   const response=await fetch('/v2/mcp',{method:'POST',credentials:'omit',headers:{'Content-Type':'application/json',Accept:'application/json, text/event-stream'},body,signal:controller.signal});
   if(!response.ok)throw Error(response.status===429?'quota':response.status===413?'large':'network');if(n===undefined)return;
   const v=await response.json();if(v.id!==n)throw Error('unexpected');if(v.error){const field=v.error.data;throw Object.assign(Error('rpc'),{feedback:field?String(field.path||'/')+' · '+String(field.reason):String(v.error.message)});}if(!v.result)throw Error('unexpected');return v.result;
  }
  // Reject oversized snapshots before sending even an initialization request.
  if(new TextEncoder().encode(JSON.stringify({jsonrpc:'2.0',id:rpcId+3,method:'tools/call',params:{name:'audit_project_state',arguments:args}})).length>24576)throw Error('large');
  await rpc('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'CTXVYR Audit',version:'1'}});await rpc('notifications/initialized',{});
  const response=await rpc('tools/call',{name:'audit_project_state',arguments:args});
  if(response.isError)throw Object.assign(Error('rpc'),{feedback:String(response.structuredContent?.error||'Diagnostic unavailable')});
  const data=response.structuredContent;if(data?.project!==args?.project)throw Error('unexpected');
  if(generation===id){render(data);result=data;$('status').textContent=t('done');}
 }catch(error){if(generation===id){result=null;$('cards').replaceChildren();$('details').hidden=true;$('download').hidden=true;$('status').textContent=error.feedback||t(Object.hasOwn(words,error.message)?error.message:'network');}}
 finally{clearTimeout(timer);if(generation===id){active=null;$('run').disabled=false;}}
};
$('download').onclick=()=>{if(!result)return;const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='ctxvyr-audit.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
translate();
