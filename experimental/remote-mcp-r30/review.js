import {visible,inspect,requestBody,receiptMatches} from "/review/core.js";
const $=id=>document.getElementById(id);
let reviewed=null,epoch=0,busy=false,csrf=null,enrollment=false;
const controls=["project","file","review","confirm","checked","reset","login","logout","newproject","createcheck","create"];
const options=()=>({credentials:"same-origin",cache:"no-store",redirect:"error",referrerPolicy:"no-referrer",mode:"same-origin",signal:AbortSignal.timeout(15000)});
function status(s){$("status").textContent=s;}
function update(){
    $("commit").disabled=busy||!csrf||!reviewed||$("project").value!==reviewed.project||$("confirm").value!=="APPROVE "+reviewed.sha||!$("checked").checked;
    $("logout").disabled=busy||!csrf;
    $("login").disabled=busy;
    $("login").textContent=csrf?"Renew sign-in":"Sign in";
    $("create").disabled=busy||!csrf||!enrollment||!$("createcheck").checked||!/^[a-z][a-z0-9-]{0,31}$/.test($("newproject").value);
}
function invalidate(){epoch++;reviewed=null;$("preview").textContent="No proposal loaded.";$("digest").textContent="—";$("confirm").value="";$("checked").checked=false;update();}
async function session(){
    csrf=null;enrollment=false;
    $("projects").textContent="Sign in to view projects.";
    try{
        const response=await fetch("/review/session",options());
        if(!response.ok)throw Error("unavailable");
        const s=await response.json();
        if(s.signed_in===true&&typeof s.csrf==="string"&&/^[A-Za-z0-9_-]{43}$/.test(s.csrf))csrf=s.csrf;
        $("session").textContent=csrf?"Signed in to approval service.":"Sign in before approving.";
    }catch{$("session").textContent="Browser sign-in is not configured or unavailable.";}
    if(csrf)await loadProjects();
    update();
}
async function projectRequest(body){
    return fetch("/review/projects",{...options(),method:"POST",headers:{"Content-Type":"application/json","X-CTXVYR-CSRF":csrf},body:JSON.stringify(body)});
}
async function loadProjects(){
    enrollment=false;
    try{
        const r=await projectRequest({});
        if(!r.ok)throw Error("unavailable");
        const d=await r.json();
        if(!Array.isArray(d.projects)||typeof d.registered!=="boolean")throw Error("invalid response");
        enrollment=true;
        $("projects").replaceChildren();
        if(!d.projects.length)$("projects").textContent="No projects yet. Create your first project.";
        for(const p of d.projects){
            const b=document.createElement("button");b.type="button";b.className="secondary";b.textContent=p.slug;
            b.addEventListener("click",()=>{if(!busy){$("project").value=p.slug;invalidate();}});
            $("projects").append(b,document.createTextNode(" "));
        }
    }catch{$("projects").textContent="Self-service unavailable or account disabled.";}
    update();
}
$("newproject").addEventListener("input",()=>{$("createcheck").checked=false;update();});
$("createcheck").addEventListener("change",update);
$("create").addEventListener("click",async()=>{
    const p=$("newproject").value;
    if(busy||!csrf||!enrollment||!$("createcheck").checked||!/^[a-z][a-z0-9-]{0,31}$/.test(p))return;
    busy=true;update();
    $("newproject").disabled=true;$("createcheck").disabled=true;
    try{
        const r=await projectRequest({project:p,confirm:"CREATE "+p});
        if(!r.ok)throw Error("refused");
        const d=await r.json();
        if(d.project?.slug!==p||typeof d.created!=="boolean"||d.action_authorized!==false)throw Error("receipt mismatch");
        $("project").value=p;invalidate();$("newproject").value="";status(d.created?"Project created.":"Project already exists.");
    }catch{status("Creation not confirmed. Check your workspace before retrying.");}
    finally{$("createcheck").checked=false;$("newproject").disabled=false;$("createcheck").disabled=false;busy=false;await loadProjects();update();}
});
$("login").addEventListener("click",async()=>{
    if(busy)return;
    busy=true;update();
    try{
        const r=await fetch("/review/login",{...options(),method:"POST",headers:csrf?{"X-CTXVYR-CSRF":csrf}:{}});
        if(!r.ok)throw Error("login refused");
        const d=await r.json(),url=new URL(d.authorization_url);
        if(url.protocol!=="https:"||url.username||url.password||url.hash)throw Error("invalid login");
        invalidate();window.location.assign(url.href);
    }catch{status("Sign-in could not start.");busy=false;await session();}
});
$("logout").addEventListener("click",async()=>{
    if(busy||!csrf)return;
    busy=true;update();
    try{
        const r=await fetch("/review/logout",{...options(),method:"POST",headers:{"X-CTXVYR-CSRF":csrf}});
        if(!r.ok)throw Error("logout refused");
        csrf=null;invalidate();$("file").value="";status("Signed out.");
    }catch{status("Sign-out not confirmed; close the browser session if necessary.");}
    finally{busy=false;await session();}
});
$("project").addEventListener("input",invalidate);$("file").addEventListener("change",invalidate);
for(const id of ["confirm","checked"])$(id).addEventListener("input",update);
$("reset").addEventListener("click",()=>{invalidate();$("project").value="";$("file").value="";status("Cleared. No new change submitted.");});
$("review").addEventListener("click",async()=>{
    invalidate();const turn=epoch;
    try{
        const file=$("file").files[0],project=$("project").value;
        if(!file||file.size<1||file.size>8192)throw Error("invalid file");
        const r=await inspect(await file.arrayBuffer(),project);
        if(turn!==epoch)return;
        reviewed=r;$("preview").textContent=visible(r.raw);$("digest").textContent=r.sha;status("Inspect the exact proposal before approval.");
    }catch{if(turn===epoch)status("Proposal could not be inspected.");}
    update();
});
$("commit").addEventListener("click",async()=>{
    if(busy||!csrf)return;
    let body,review=reviewed;
    try{body=requestBody(review,$("project").value,$("confirm").value,$("checked").checked);}catch{status("Approval not submitted.");return;}
    busy=true;for(const id of controls)$(id).disabled=true;update();
    try{
        const r=await fetch("/review/commit",{...options(),method:"POST",headers:{"Content-Type":"application/json","X-CTXVYR-CSRF":csrf},body});
        if(!r.ok)throw Error("refused");
        const d=await r.json();if(!receiptMatches(d,review))throw Error("receipt mismatch");
        status("Saved. Checkpoint: "+visible(d.checkpoint)+" · Cursor: "+d.cursor);
    }catch{status("Approval not confirmed. Inspect project state before retrying.");}
    finally{body="";invalidate();$("file").value="";busy=false;for(const id of controls)$(id).disabled=false;await session();}
});
window.addEventListener("pagehide",()=>{csrf=null;enrollment=false;$("projects").textContent="Sign in to view projects.";$("newproject").value="";$("createcheck").checked=false;invalidate();});
window.addEventListener("pageshow",()=>{session();});
update();
