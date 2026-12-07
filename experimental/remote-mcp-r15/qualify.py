"""Explicit synthetic staging-account checks over verified HTTPS.
Never prints tokens, identities, projects, response bodies or raw exceptions.
"""
import argparse
import json
from pathlib import Path
import ssl
import sys
import httpx
from jsonschema import Draft202012Validator
from external_oauth import Settings
from tool_contract import definitions,output_schema
from vault import read_private

PROTOCOL="2025-11-25"
def require(value):
    if not value:raise ValueError("qualification check refused")
def check(client,settings,token_a,token_b):
    # Caller must supply two independently obtained test-account tokens.
    require(token_a!=token_b)
    headers={"Accept":"application/json, text/event-stream","MCP-Protocol-Version":PROTOCOL}
    def request(method,path,*,token=None,payload=None):
        h=dict(headers)
        if token is not None:h["Authorization"]="Bearer "+token
        with client.stream(method,path,headers=h,json=payload) as r:
            require(r.headers.get("cache-control","").lower()=="no-store")
            hsts=r.headers.get("strict-transport-security","").lower()
            require("max-age=" in hsts and int(hsts.split("max-age=",1)[1].split(";",1)[0])>=31536000)
            data=bytearray()
            for chunk in r.iter_bytes():
                require(len(data)+len(chunk)<=262144)
                data.extend(chunk)
            return r.status_code,r.headers,bytes(data)
    def rpc(token,method,params=None):
        msg={"jsonrpc":"2.0","id":1,"method":method}
        if params is not None:msg["params"]=params
        status,_,body=request("POST","/mcp/",token=token,payload=msg)
        require(status==200)
        value=json.loads(body)
        require(value.get("id")==1 and "result" in value and "error" not in value)
        return value["result"]
    status,h,_=request("POST","/mcp/",payload={"jsonrpc":"2.0","id":1,"method":"tools/list"})
    require(status==401 and settings.metadata in h.get("www-authenticate",""))
    status,_,body=request("GET","/.well-known/oauth-protected-resource/mcp/")
    meta=json.loads(body);require(status==200 and meta["resource"]==settings.resource and settings.issuer in meta["authorization_servers"] and meta["scopes_supported"]==["ctxvyr:read"])
    expected={x.name:x for x in definitions()}
    for token in (token_a,token_b):
        result=rpc(token,"initialize",{"protocolVersion":PROTOCOL,"capabilities":{},"clientInfo":{"name":"ctxvyr-qualification","version":"1"}})
        require(result["protocolVersion"]==PROTOCOL)
        status,_,_=request("POST","/mcp/",token=token,payload={"jsonrpc":"2.0","method":"notifications/initialized"})
        require(status in (200,202,204))
        tools=rpc(token,"tools/list")["tools"]
        require(len(tools)==5 and {t["name"] for t in tools}==set(expected))
        for t in tools:
            require(t["inputSchema"]==expected[t["name"]].inputSchema and t["outputSchema"]==output_schema(t["name"]))
            require(t["annotations"]["readOnlyHint"] is True and t["annotations"]["destructiveHint"] is False)
    def call(token,name,args):
        result=rpc(token,"tools/call",{"name":name,"arguments":args})
        require(result.get("isError") is False)
        value=result["structuredContent"]
        Draft202012Validator(output_schema(name)).validate(value)
        require(json.loads(result["content"][0]["text"])==value)
        return value
    for token,region in ((token_a,"Quebec"),(token_b,"Tokyo")):
        projects=call(token,"list_projects",{})["projects"]
        require(set(projects)==({"work","private"} if token==token_a else {"work"}))
        for name in ("describe","audit","inspect"):call(token,name,{"project":"work"})
        value=call(token,"lookup",{"project":"work","keys":["region"]})
        require(len(value["entries"])==1 and value["entries"][0]["value"]==region)
    result=rpc(token_b,"tools/call",{"name":"describe","arguments":{"project":"private"}})
    require(result.get("isError") is True and "structuredContent" not in result)
    return {"protocol":PROTOCOL,"checks_passed":True,"tools_per_account":5,"accounts":2,"cross_account_refusal":True,"oauth_login_verified":False,"external_certification":False}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--issuer",required=True)
    p.add_argument("--resource",required=True)
    p.add_argument("--token-a",required=True,type=Path)
    p.add_argument("--token-b",required=True,type=Path)
    p.add_argument("--confirm-synthetic-accounts",action="store_true",required=True)
    a=p.parse_args()
    s=Settings(a.issuer,a.resource)
    tokens=[read_private(p,8192).decode("ascii").strip() for p in (a.token_a,a.token_b)]
    ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    # Direct canonical HTTPS only, no proxy, custom trust, redirect or URL token.
    with httpx.Client(base_url=s.resource.removesuffix("/mcp/"),verify=ctx,trust_env=False,follow_redirects=False,timeout=12) as client:
        result=check(client,s,*tokens)
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":
    try:main()
    except Exception:
        print("Qualification failed; inspect private staging environment. No response contents logged.",file=sys.stderr)
        raise SystemExit(1)
