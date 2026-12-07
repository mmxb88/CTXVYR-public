import {visible,inspect,requestBody,receiptMatches} from "/review/core.js";
const $=id=>document.getElementById(id);
let reviewed=null,epoch=0,busy=false,csrf=null;
const controls=["project","file","review","confirm","checked","reset","login","logout"];
const options=()=>({credentials:"same-origin",cache:"no-store",redirect:"error",referrerPolicy:"no-referrer",mode:"same-origin",signal:AbortSignal.timeout(15000)});
function status(s){$("status").textContent=s;}
function update(){
    $("commit").disabled=busy||!csrf||!reviewed||$("project").value!==reviewed.project||$("confirm").value!=="APPROVE "+reviewed.sha||!$("checked").checked;
    $("logout").disabled=busy||!csrf;
    $("login").disabled=busy||!!csrf;
}
function invalidate(){epoch++;reviewed=null;$("preview").textContent="No proposal loaded.";$("digest").textContent="—";$("confirm").value="";$("checked").checked=false;update();}
async function session(){
    csrf=null;
    try{
        const response=await fetch("/review/session",options());
        if(!response.ok)throw Error("unavailable");
        const s=await response.json();
        if(s.signed_in===true&&typeof s.csrf==="string"&&/^[A-Za-z0-9_-]{43}$/.test(s.csrf))csrf=s.csrf;
        $("session").textContent=csrf?"Signed in to approval service.":"Sign in before approving.";
    }catch{$("session").textContent="Browser sign-in is not configured or unavailable.";}
    update();
}
$("login").addEventListener("click",async()=>{
    if(busy||csrf)return;
    busy=true;update();
    try{
        const r=await fetch("/review/login",{...options(),method:"POST"});
        if(!r.ok)throw Error("login refused");
        const d=await r.json(),url=new URL(d.authorization_url);
        if(url.protocol!=="https:"||url.username||url.password||url.hash)throw Error("invalid login");
        invalidate();window.location.assign(url.href);
    }catch{status("Sign-in could not start.");busy=false;update();}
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
window.addEventListener("pagehide",()=>{csrf=null;invalidate();});
window.addEventListener("pageshow",()=>{session();});
update();
