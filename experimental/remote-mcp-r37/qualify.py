"""Read-only external qualification of the pinned 12-tool cloud candidate.
Only use dedicated synthetic accounts. Never prints tokens or response bodies.
"""
import argparse
import asyncio
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import ssl
import sys
import uuid
import httpx
from prepare import manifest,verify

PROTOCOL="2025-11-25"
def require(v):
    if not v:raise ValueError("qualification check refused")

def check(client,settings,token_a,token_b):
    from tool_contract import definitions,output_schema
    from jsonschema import Draft202012Validator
    require(token_a!=token_b)
    h0={"Accept":"application/json, text/event-stream","Accept-Encoding":"identity","MCP-Protocol-Version":PROTOCOL}
    def request(method,path,token=None,payload=None):
        h=dict(h0)
        if token is not None:h["Authorization"]="Bearer "+token
        with client.stream(method,path,headers=h,json=payload) as r:
            require(r.headers.get("cache-control","").lower()=="no-store")
            require(r.headers.get("content-encoding","identity")=="identity")
            require("max-age=31536000" in r.headers.get("strict-transport-security","").lower().split(";")[0])
            data=bytearray()
            for part in r.iter_bytes():
                require(len(data)+len(part)<=262144);data.extend(part)
            return r.status_code,r.headers,bytes(data)
    def rpc(token,method,params=None):
        msg={"jsonrpc":"2.0","id":1,"method":method}
        if params is not None:msg["params"]=params
        status,_,raw=request("POST","/mcp/",token,msg)
        require(status==200)
        d=json.loads(raw);require(d.get("id")==1 and "error" not in d and "result" in d)
        return d["result"]
    def call(token,name,args,denied=False):
        r=rpc(token,"tools/call",{"name":name,"arguments":args})
        if denied:
            require(r.get("isError") is True and "structuredContent" not in r)
            return
        require(r.get("isError") is False)
        v=r["structuredContent"]
        Draft202012Validator(output_schema(name)).validate(v)
        require(len(r["content"])==1 and r["content"][0]["type"]=="text" and json.loads(r["content"][0]["text"])==v)
        return v
    code,h,_=request("POST","/mcp/",payload={"jsonrpc":"2.0","id":1,"method":"tools/list"})
    require(code==401 and settings.metadata in h.get("www-authenticate",""))
    code,_,raw=request("GET","/.well-known/oauth-protected-resource/mcp/")
    require(code==200 and json.loads(raw)==settings.document())
    expected={t.name:t for t in definitions()}
    require(len(expected)==12)
    ids=[];resumes=[]
    for i,(token,region) in enumerate(((token_a,"Quebec"),(token_b,"Tokyo"))):
        r=rpc(token,"initialize",{"protocolVersion":PROTOCOL,"capabilities":{},"clientInfo":{"name":"ctxvyr-external-qualification","version":"37"}})
        require(r["protocolVersion"]==PROTOCOL)
        code,_,_=request("POST","/mcp/",token,{"jsonrpc":"2.0","method":"notifications/initialized"})
        require(code in (200,202,204))
        tools=rpc(token,"tools/list")["tools"]
        require(len(tools)==12 and {t["name"] for t in tools}==set(expected))
        for t in tools:
            e=expected[t["name"]]
            require(t["inputSchema"]==e.inputSchema and t["outputSchema"]==e.outputSchema and t["annotations"]["readOnlyHint"] is True and t["annotations"]["destructiveHint"] is False)
        projects=call(token,"list_projects",{})["projects"]
        require(set(projects)==({"work","private"} if i==0 else {"work"}))
        args={"project":"work"}
        values=[call(token,n,args) for n in ("describe","audit","inspect","project_progress","diagnose_loops")]
        lookup=call(token,"lookup",args|{"keys":["region"]})
        require(len(lookup["entries"])==1 and lookup["entries"][0]["value"]==region)
        context=call(token,"build_context",args|{"budget_bytes":8192})
        resume=call(token,"resume_project",args|{"budget_bytes":8192})
        require(resume["context"]["project"]==resume["progress"]["project"]==resume["loops"]["project"]==resume["project"])
        require(resume["progress"]["cursor"]==resume["loops"]["cursor"]==resume["cursor"])
        require(context["payload_bytes"]==len(context["context_json"].encode("utf-8"))<=8192)
        candidate=json.dumps({"results":[{"key":"region","status":"available","value":region}],"action_authorized":False})
        checked=call(token,"verify_answer",args|{"keys":["region"],"candidate_json":candidate})
        require(checked["accepted"] is True)
        plan=call(token,"plan_resources",args|{"keys":["region"],"budget":{"context":128,"total_tokens":128,"max_calls":1,"max_group":1,"margin":1},"costs":[{"start":0,"stop":1,"prompt_tokens":8,"output_reserve":4}]})
        require(plan["feasible"] is True and plan["calls"]==1)
        ids.append(lookup["project"]);resumes.append(resume)
        require(all(v["project"]==ids[-1] for v in values+[context,resume,checked,plan]))
    require(ids[0]!=ids[1])
    call(token_b,"describe",{"project":"private"},denied=True)
    nonce=uuid.uuid4().hex
    at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    r=resumes[0]
    raw=json.dumps({"schema":"ctxvyr-ingest-v1","project_id":ids[0],"expected_checkpoint":r["checkpoint"],"expected_cursor":r["cursor"],"checkpoint":"qualification-"+nonce,"events":[{"id":"q-"+nonce,"key":"qualification:"+nonce,"kind":"hypothesis","version":1,"at":at,"source":"qualification","value":"synthetic nonpersistent proposal","supersedes":None,"expires":None,"evidence":[]}]})
    args={"project":"work","manifest_json":raw}
    v=call(token_a,"propose_ingest",args)
    require(v["persisted"] is False and v["review_required"] is True and v["manifest_json"]==raw and v["proposal_sha256"]==hashlib.sha256(raw.encode()).hexdigest())
    call(token_b,"propose_ingest",args,denied=True)
    after=call(token_a,"resume_project",{"project":"work","budget_bytes":8192})
    require(after["checkpoint"]==r["checkpoint"] and after["cursor"]==r["cursor"])
    return {"protocol":PROTOCOL,"tools_discovered_per_account":12,"distinct_tools_exercised":12,"successful_tools_account_a":12,"successful_tools_account_b":11,"cross_account_refusal":True,"proposal_nonpersistent_observed":True,"authorization_code_login_observed":False,"external_certification":False,"production_ready":False}

async def verify_identities(settings,a,b):
    from external_oauth import Verifier
    v=Verifier(settings,strict_audience=True)
    x,y=await v.verify(a),await v.verify(b)
    require(x.account!=y.account and "ctxvyr:propose" in x.scopes and y.scopes=={"ctxvyr:read"})
    require(not {"ctxvyr:approve","ctxvyr:ingest","ctxvyr:manage"}&x.scopes)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("--issuer",required=True);p.add_argument("--resource",required=True)
    p.add_argument("--token-a",required=True,type=Path);p.add_argument("--token-b",required=True,type=Path)
    p.add_argument("--confirm-synthetic-accounts",action="store_true",required=True)
    a=p.parse_args()
    source=a.source.resolve(strict=True)
    verify(source,manifest(Path(__file__).with_name("manifest.json")))
    sys.path.insert(0,str(source))
    from external_oauth import Settings
    from provider_probe import probe
    from vault import read_private
    s=Settings(a.issuer,a.resource)
    tokens=[read_private(path,8192).decode("ascii").strip() for path in (a.token_a,a.token_b)]
    provider=asyncio.run(probe(s))
    require(provider["issuer_verified"] and provider["pkce_s256_advertised"] and provider["authorization_code_advertised"] and provider["usable_rs256_keys"]>0)
    asyncio.run(verify_identities(s,*tokens))
    ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    with httpx.Client(base_url=s.resource.removesuffix("/mcp/"),verify=ctx,trust_env=False,follow_redirects=False,timeout=12) as c:
        report=check(c,s,*tokens)
    report.update({"public_ca_https_verified":True,"provider_metadata_verified":True,"two_signed_distinct_identities_verified":True,"stripe_sandbox_verified":False})
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":
    try:main()
    except Exception:
        print("Qualification refused; inspect private staging fixtures and endpoints.",file=sys.stderr);raise SystemExit(1)
