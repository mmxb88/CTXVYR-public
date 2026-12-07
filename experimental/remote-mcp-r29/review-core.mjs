// Pure browser-compatible helpers. Exact bytes remain the authority.
export function visible(raw){
    return raw.replace(/[^\x20-\x7e]/gu,c=>Array.from(c).map(x=>[...x.split("")].map(u=>"\\u"+u.charCodeAt(0).toString(16).padStart(4,"0")).join("")).join(""));
}
export async function inspect(bytes,project){
    if(!/^[a-z][a-z0-9-]{0,31}$/.test(project)||bytes.byteLength<1||bytes.byteLength>8192)throw Error("invalid input");
    const raw=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes);
    const m=JSON.parse(raw);
    if(!m||m.schema!=="ctxvyr-ingest-v1"||!/^[a-f0-9]{32}$/.test(m.project_id)||typeof m.checkpoint!=="string"||!Number.isSafeInteger(m.expected_cursor)||m.expected_cursor<0||!Array.isArray(m.events)||m.events.length<1||m.events.length>16)throw Error("invalid manifest");
    const h=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
    return Object.freeze({project,raw,sha:h,projectId:m.project_id,checkpoint:m.checkpoint,cursor:m.expected_cursor+m.events.length});
}
export function requestBody(review,project,confirm,checked){
    if(!review||project!==review.project||checked!==true||confirm!=="APPROVE "+review.sha)throw Error("review not confirmed");
    const body=JSON.stringify({project,manifest_json:review.raw,sha256:review.sha,confirm});
    if(new TextEncoder().encode(body).byteLength>16384)throw Error("request cap");
    return body;
}
export function receiptMatches(r,review){
    return r&&r.project===review.projectId&&r.checkpoint===review.checkpoint&&r.cursor===review.cursor&&r.approved_sha256===review.sha&&r.persisted===true&&r.action_authorized===false;
}
