import {visible,inspect,requestBody,receiptMatches} from "/review/core.js";
const $=id=>document.getElementById(id);
let reviewed=null,epoch=0,busy=false;
const controls=["project","file","review","token","confirm","checked","reset"];
function status(s){$("status").textContent=s;}
function update(){
    $("commit").disabled=busy||!reviewed||$("project").value!==reviewed.project||$("confirm").value!=="APPROVE "+reviewed.sha||!$("checked").checked||!$("token").value;
}
function invalidate(){
    epoch++;reviewed=null;$("preview").textContent="No proposal loaded.";$("digest").textContent="—";$("confirm").value="";$("checked").checked=false;update();
}
function clear(){
    invalidate();$("token").value="";$("project").value="";$("file").value="";status("Cleared. No new change submitted.");
}
$("project").addEventListener("input",invalidate);$("file").addEventListener("change",invalidate);
for(const id of ["token","confirm","checked"])$(id).addEventListener("input",update);
$("reset").addEventListener("click",clear);
$("review").addEventListener("click",async()=>{
    invalidate();const turn=epoch;
    try{
        const file=$("file").files[0],project=$("project").value;
        if(!file||file.size<1||file.size>8192)throw Error("invalid file");
        const r=await inspect(await file.arrayBuffer(),project);
        if(turn!==epoch)return;
        reviewed=r;$("preview").textContent=visible(r.raw);$("digest").textContent=r.sha;
        status("Inspect the full content before approving. Server validation occurs on submission.");
    }catch{if(turn===epoch)status("Proposal could not be inspected.");}
    update();
});
$("commit").addEventListener("click",async()=>{
    if(busy)return;
    let body,token,review=reviewed;
    try{
        body=requestBody(review,$("project").value,$("confirm").value,$("checked").checked);
        token=$("token").value;
        if(!/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token)||token.length>8192)throw Error("token");
    }catch{status("Approval not submitted. Check confirmation and token.");return;}
    busy=true;$("token").value="";for(const id of controls)$(id).disabled=true;update();
    try{
        const response=await fetch("/approval/",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},body,credentials:"omit",cache:"no-store",redirect:"error",referrerPolicy:"no-referrer",mode:"same-origin",signal:AbortSignal.timeout(15000)});
        if(!response.ok)throw Error("refused");
        const r=await response.json();
        if(!receiptMatches(r,review))throw Error("receipt mismatch");
        status("Saved. Checkpoint: "+visible(r.checkpoint)+" · Cursor: "+r.cursor);
    }catch{status("Approval not confirmed. Inspect current project state before retrying; a transport failure may follow a commit.");}
    finally{token="";body="";invalidate();$("file").value="";busy=false;for(const id of controls)$(id).disabled=false;update();}
});
window.addEventListener("pagehide",()=>{$("token").value="";invalidate();});
update();
