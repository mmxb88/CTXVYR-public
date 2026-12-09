"""R71 isolated CI-only systemd fixture. Never run against an existing installation."""
import json
import os
from pathlib import Path
import secrets
import shutil
import ssl
import sys
from urllib.parse import urlsplit, urljoin, parse_qs
import hashlib
import base64
import httpx
from html.parser import HTMLParser
from r54_keycloak_audience_probe import ISS,RESOURCE,BROWSER,REDIRECT,SCOPE,MCP_RESOURCE,MCP_CLIENT,MCP_REDIRECT
AUTH=ISS+"/protocol/openid-connect/auth"
TOKEN=ISS+"/protocol/openid-connect/token"
INTRO=TOKEN+"/introspect"
JWKS=ISS+"/protocol/openid-connect/certs"
CONFIG=Path("/etc/ctxvyr")
STATE=Path("/var/lib/ctxvyr")

def require(ok,label):
    if not ok:raise ValueError(label)
    print(label+": PASS",flush=True)

def prepare(root):
    # Only write an isolated fixture directory; the workflow checks all target paths.
    out=root/"private"
    out.mkdir(mode=0o700)
    values=json.loads((root/"credentials.json").read_text())
    configs={"mcp.json":{"issuer":ISS,"resource":MCP_RESOURCE,"vault":str(STATE/"vault"),
        "runtime":"/run/ctxvyr","key_dir":str(STATE/"keys"),"anchor_dir":str(STATE/"anchor"),
        "initial_key_id":"first","approved_clients":[MCP_CLIENT],
        "oauth_provider":{"approved_jwks":JWKS,"discovery":"oidc","introspection":INTRO,
            "introspection_client":MCP_RESOURCE,"introspection_secret_file":str(CONFIG/"mcp.secret"),
            "provider_ca_file":str(CONFIG/"provider.pem")}},
        "approval.json":{"resource":RESOURCE,"approved_clients":[BROWSER],"introspection_client":RESOURCE,
            "introspection_secret_file":str(CONFIG/"approval.secret")},
        "browser.json":{"client_id":BROWSER,"authorization_endpoint":AUTH,"token_endpoint":TOKEN,"resource_parameter":"resource"}}
    for name,d in configs.items():(out/name).write_text(json.dumps(d))
    (out/"mcp.secret").write_text(values["mcp"])
    (out/"approval.secret").write_text(values["resource"])
    for name in ("mcp-cert.pem","mcp-key.pem","approval-cert.pem","approval-key.pem"):
        shutil.copyfile(root/name,out/name)
    shutil.copyfile(root/"cert.pem",out/"provider.pem")
    (out/"first.key").write_bytes(secrets.token_bytes(32))
    for p in out.iterdir():p.chmod(0o600)

class Form(HTMLParser):
    def __init__(self):
        super().__init__();self.action=None
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="form" and d.get("id")=="kc-form-login":self.action=d.get("action")

def provider_login(root,url,user,redirect):
    values=json.loads((root/"credentials.json").read_text())
    with httpx.Client(verify=ssl.create_default_context(cafile=str(root/"cert.pem")),
            trust_env=False,follow_redirects=False,timeout=10) as p:
        r=p.get(url);require(r.status_code==200,"R71 provider login form")
        form=Form();form.feed(r.text)
        action=urljoin(str(r.url),form.action or "")
        require(urlsplit(action).scheme=="https" and urlsplit(action).netloc=="issuer.example.invalid"
            and "/login-actions/authenticate" in urlsplit(action).path,"R71 pinned provider action")
        r=p.post(action,data={"username":user,"password":values[user]})
        require(r.status_code in (302,303),"R71 real provider authentication")
        dest=urlsplit(r.headers["location"])
        require(dest.scheme+"://"+dest.netloc+dest.path==redirect,"R71 exact callback")
        return dest

def check(root,phase):
    # The actual services bind loopback; hostnames resolve there via the CI fixture.
    origin="https://approve.example.invalid"
    with httpx.Client(base_url=origin+":8766",verify=ssl.create_default_context(cafile=str(root/"approval-cert.pem")),
            headers={"Host":"approve.example.invalid"},trust_env=False,timeout=10,follow_redirects=False) as review:
        r=review.get("/.well-known/oauth-protected-resource")
        require(r.status_code==200 and r.json()["resource"]==RESOURCE,"R71 approval HTTPS metadata")
        r=review.post("/review/login",headers={"Origin":origin})
        require(r.status_code==200,"R71 systemd approval login")
        url=r.json()["authorization_url"]
        require(urlsplit(url).scheme=="https" and urlsplit(url).netloc=="issuer.example.invalid"
            and urlsplit(url).path==urlsplit(AUTH).path,"R71 pinned authorization")
        dest=provider_login(root,url,"alice",REDIRECT)
        require(review.get(dest.path+"?"+dest.query).status_code==303,"R71 approval callback")
        r=review.get("/review/session")
        require(r.status_code==200 and r.json()["signed_in"] is True,"R71 verified approval session")
        headers={"Origin":origin,"X-CTXVYR-CSRF":r.json()["csrf"]}
        if phase=="first":
            r=review.post("/review/projects",json={"project":"work","confirm":"CREATE work"},headers=headers)
            require(r.status_code==200,"R71 dedicated account project creation")
            # Discover the immutable project ID from owner-only listing.
            r=review.post("/review/projects",json={},headers=headers)
            require(r.status_code==200 and len(r.json()["projects"])==1,"R71 owner listing")
            project=r.json()["projects"][0]["id"]
            manifest={"schema":"ctxvyr-ingest-v1","project_id":project,"expected_checkpoint":None,
                "expected_cursor":0,"checkpoint":"r71-systemd","events":[{"id":"r71-first","key":"fixture",
                "kind":"hypothesis","version":1,"at":"2026-01-02T00:00:00.000000Z","source":"r71-ci",
                "value":"persisted under systemd","supersedes":None,"expires":None,"evidence":[]}]}
            raw=json.dumps(manifest);digest=hashlib.sha256(raw.encode()).hexdigest()
            r=review.post("/review/commit",json={"project":"work","manifest_json":raw,"sha256":digest,
                "confirm":"APPROVE "+digest},headers=headers)
            require(r.status_code==200 and r.json().get("persisted") is True,"R71 durable approval")
    from urllib.parse import urlencode
    verifier=secrets.token_urlsafe(48);state=secrets.token_urlsafe(32)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    url=AUTH+"?"+urlencode({"client_id":MCP_CLIENT,"redirect_uri":MCP_REDIRECT,"response_type":"code",
        "scope":"ctxvyr:read","state":state,"resource":MCP_RESOURCE,"code_challenge":challenge,"code_challenge_method":"S256"})
    dest=provider_login(root,url,"alice",MCP_REDIRECT);q=parse_qs(dest.query)
    require(q.get("state")==[state] and q.get("iss")==[ISS] and len(q.get("code",[]))==1,"R71 PKCE state and issuer")
    with httpx.Client(verify=ssl.create_default_context(cafile=str(root/"cert.pem")),trust_env=False,timeout=10) as p:
        r=p.post(TOKEN,data={"grant_type":"authorization_code","client_id":MCP_CLIENT,"redirect_uri":MCP_REDIRECT,
            "code":q["code"][0],"code_verifier":verifier,"resource":MCP_RESOURCE})
        require(r.status_code==200 and "refresh_token" not in r.json(),"R71 real token exchange")
        token=r.json()["access_token"]
    with httpx.Client(base_url="https://127.0.0.1:8765",verify=ssl.create_default_context(cafile=str(root/"mcp-cert.pem")),
            trust_env=False,timeout=10,headers={"Host":"mcp.example.invalid"}) as mcp:
        r=mcp.post("/mcp/",headers={"Authorization":"Bearer "+token,"Accept":"application/json, text/event-stream",
            "MCP-Protocol-Version":"2025-11-25"},json={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
            "name":"build_context","arguments":{"project":"work","budget_bytes":4096}}})
        require(r.status_code==200 and r.json()["result"].get("isError") is False,"R71 systemd MCP context")
        report=r.json()["result"]["structuredContent"];payload=json.loads(report["context_json"])
        require(payload["checkpoint"]=="r71-systemd" and payload["cursor"]==1 and report["action_authorized"] is False,
            "R71 exact persistent checkpoint "+phase)

if __name__=="__main__":
    os.umask(0o077)
    try:
        root=Path(sys.argv[2])
        if sys.argv[1]=="prepare":prepare(root)
        elif sys.argv[1] in ("first","restart"):check(root,sys.argv[1])
        else:raise ValueError("unknown fixture action")
    except Exception as exc:
        if type(exc) is ValueError and len(exc.args)==1 and str(exc.args[0]).startswith("R71 "):
            print("Failed: "+str(exc.args[0]),file=sys.stderr)
        sys.exit("R71 fixture refused: "+type(exc).__name__)
