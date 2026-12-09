"""Real provider + actual CTXVYR ASGI approval service, private fixture only."""
import asyncio
import socket
from contextlib import asynccontextmanager
import uvicorn
import hashlib
import json
import os
import secrets
import re
import hmac
import ssl
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit,parse_qs
import httpx
from approval import ApprovalSettings,build_approval
from external_oauth import Settings,Verifier
from browser_oauth import BrowserConfig,SESSION,STATE,get_cookie,challenge
from anchored_vault import AnchoredVault
from r54_keycloak_audience_probe import ISS,RESOURCE,BROWSER,REDIRECT,SCOPE,UNRELATED,MCP_RESOURCE,MCP_CLIENT,MCP_REDIRECT
from bridge import build_app

ORIGIN="https://approve.example.invalid"
TOKEN=ISS+"/protocol/openid-connect/token"
AUTH=ISS+"/protocol/openid-connect/auth"
INTRO=TOKEN+"/introspect"
JWKS=ISS+"/protocol/openid-connect/certs"
REVOKE=ISS+"/protocol/openid-connect/revoke"

def require(ok,name):
    if not ok:raise ValueError(name)
    print(name+": PASS",flush=True)

class LoginForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self.action=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="form" and a.get("id")=="kc-form-login":self.action=a.get("action")

@asynccontextmanager
async def mcp_https(app,root,provider_ca):
    # Actual TLS on an ephemeral loopback socket, with independent trust.
    sock=socket.socket()
    sock.bind(("127.0.0.1",0))
    sock.listen(128)
    port=sock.getsockname()[1]
    config=uvicorn.Config(app,host="127.0.0.1",port=port,workers=1,
        ssl_certfile=str(root/"mcp-cert.pem"),ssl_keyfile=str(root/"mcp-key.pem"),
        proxy_headers=False,access_log=False,log_level="warning")
    server=uvicorn.Server(config)
    task=asyncio.create_task(server.serve(sockets=[sock]))
    try:
        for _ in range(100):
            if server.started:break
            if task.done():await task;raise RuntimeError("R59 listener exited")
            await asyncio.sleep(.05)
        require(server.started,"R59 HTTPS listener")
        url=f"https://127.0.0.1:{port}"
        tls=ssl.create_default_context(cafile=str(root/"mcp-cert.pem"))
        async with httpx.AsyncClient(verify=provider_ca,trust_env=False,timeout=5) as wrong:
            try:await wrong.get(url+"/.well-known/oauth-protected-resource",headers={"Host":"mcp.example.invalid"})
            except httpx.ConnectError:print("R59 unrelated trust anchor refused: PASS",flush=True)
            else:raise ValueError("R59 unrelated trust anchor accepted")
        async with httpx.AsyncClient(base_url=url,verify=tls,trust_env=False,timeout=10,
                headers={"Host":"mcp.example.invalid"},follow_redirects=False) as client:
            r=await client.get("/.well-known/oauth-protected-resource")
            require(r.status_code==200 and r.json().get("resource")==MCP_RESOURCE,"R59 verified TLS metadata")
            require((await client.get("/.well-known/oauth-protected-resource",headers={"Host":"wrong.example.invalid"})).status_code==421,
                "R59 foreign host denied")
            yield client
    finally:
        server.should_exit=True
        try:await asyncio.wait_for(task,10)
        finally:sock.close()

@asynccontextmanager
async def staging_process(root,config,*,approval_config=None,browser_config=None):
    # Separate OS process using the actual staging launcher and persistent roots.
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        port=probe.getsockname()[1]
    require(port>=1024,"R60 unprivileged port")
    approval_plane=approval_config is not None
    prefix="approval" if approval_plane else "mcp"
    command=["serve-approval",str(approval_config),"--browser-config",str(browser_config),"--enable-self-service"] if approval_plane else ["serve"]
    host="approve.example.invalid" if approval_plane else "mcp.example.invalid"
    resource=RESOURCE if approval_plane else MCP_RESOURCE
    proc=await asyncio.create_subprocess_exec(sys.executable,str(root/"staging.py"),
        str(config),*command,"--port",str(port),"--tls-cert",str(root/(prefix+"-cert.pem")),
        "--tls-key",str(root/(prefix+"-key.pem")),stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL)
    try:
        tls=ssl.create_default_context(cafile=str(root/(prefix+"-cert.pem")))
        async with httpx.AsyncClient(base_url=f"https://{host if approval_plane else '127.0.0.1'}:{port}",verify=tls,
                trust_env=False,timeout=5,headers={"Host":host}) as client:
            for _ in range(100):
                if proc.returncode is not None:raise ValueError("R60 launcher exited")
                try:
                    r=await client.get("/.well-known/oauth-protected-resource")
                    if r.status_code==200 and r.json().get("resource")==resource:break
                except httpx.ConnectError:pass
                await asyncio.sleep(.05)
            else:raise ValueError("R60 startup timed out")
            require(proc.returncode is None,"R60 separate staging process ready")
            yield client,proc.pid
    finally:
        if proc.returncode is None:proc.terminate()
        try:await asyncio.wait_for(proc.wait(),10)
        except TimeoutError:
            proc.kill()
            await proc.wait()
            raise ValueError("R60 clean shutdown timed out")
        # Python/uvicorn may re-raise SIGTERM on a graceful shutdown.
        require(proc.returncode in (0,-15),"R60 staging process stopped")

async def run(root):
    values=json.loads((root/"credentials.json").read_text())
    ca=root/"cert.pem"
    ctx=ssl.create_default_context(cafile=str(ca))
    for name in ("vault","keys","anchor","secrets"):
        (root/name).mkdir(mode=0o700)
    def secret_file(name,value):
        path=root/"secrets"/name
        path.write_text(value)
        path.chmod(0o600)
        return path
    mcp=Settings(ISS,MCP_RESOURCE,JWKS,"oidc",INTRO,
                 MCP_RESOURCE,secret_file("mcp",values["mcp"]),ca)
    approve=ApprovalSettings(ISS,RESOURCE,JWKS,"oidc",INTRO,RESOURCE,
                             secret_file("approval",values["resource"]),ca)
    key=root/"keys"/"first.key"
    key.write_bytes(secrets.token_bytes(32))
    key.chmod(0o600)
    vault=AnchoredVault(root/"vault",Path(os.environ["CTXVYR_TEST_RUNTIME"]),root/"keys",root/"anchor","first")
    vault.initialize()
    app=build_approval(mcp,approve,vault,["r56-mcp-client"],[BROWSER],
        browser=BrowserConfig(BROWSER,AUTH,TOKEN,"resource"),self_service=True)
    # The application is exercised in process via ASGI; all provider exchanges are real TLS.
    route=next(r for r in app.app.routes if r.path=="/review/session")
    flow=route.endpoint.__self__
    # Diagnostic wrappers only in this disposable test: no production logging,
    # no credential values, and no change to the actual verification result.
    original_exchange=flow.exchange
    async def observed_exchange(*args):
        print("Callback exchange entered",flush=True)
        try:
            result=await original_exchange(*args)
        except Exception as exc:
            print("Callback exchange refused: "+type(exc).__name__,flush=True)
            raise
        print("Callback exchange succeeded",flush=True)
        return result
    flow.exchange=observed_exchange
    original_allowed=flow.allowed
    async def observed_allowed(account):
        result=await original_allowed(account)
        print("Account admission: "+str(result is True),flush=True)
        return result
    flow.allowed=observed_allowed
    async def login(browser,user):
        start=await browser.post("/review/login",headers={"Origin":ORIGIN})
        require(start.status_code==200,"application login")
        url=start.json()["authorization_url"]
        require(urlsplit(url).scheme=="https" and urlsplit(url).netloc=="issuer.example.invalid"
                and urlsplit(url).path==urlsplit(AUTH).path,"pinned authorization URL")
        async with httpx.AsyncClient(verify=ctx,trust_env=False,follow_redirects=False,timeout=10) as provider:
            response=await provider.get(url)
            require(response.status_code==200,"provider login form")
            form=LoginForm();form.feed(response.text)
            action=urljoin(str(response.url),form.action or "")
            require(urlsplit(action).scheme=="https" and urlsplit(action).netloc=="issuer.example.invalid"
                    and "/login-actions/authenticate" in urlsplit(action).path,"pinned login form action")
            response=await provider.post(action,data={"username":user,"password":values[user]})
            require(response.status_code in (302,303),"provider authenticated user")
            location=response.headers["location"]
            dest=urlsplit(location)
            require(dest.scheme+"://"+dest.netloc+dest.path==REDIRECT,"exact application callback")
        # Record only counts and presence of known fields, never query values.
        fields=parse_qs(urlsplit(location).query,keep_blank_values=True)
        known={"code","state","iss","session_state"}
        print("Callback structure: "+json.dumps({"known_fields":sorted(set(fields)&known),
            "unexpected_count":len(set(fields)-known),"duplicates":sum(len(v)!=1 for v in fields.values())}),flush=True)
        # Check the actual request cookie, not just cookie-jar contents.
        from types import SimpleNamespace
        req=browser.build_request("GET",location)
        cookie=get_cookie(SimpleNamespace(scope={"headers":req.headers.raw}),STATE)
        state=fields.get("state",[""])[0]
        aux=fields.get("session_state",[""])[0]
        code=fields.get("code",[""])[0]
        print("Callback boundary: "+json.dumps({
            "state_cookie_present":cookie is not None,
            "state_matches":cookie is not None and hmac.compare_digest(cookie,state),
            "state_pending":state in flow.pending,
            "issuer_exact":fields.get("iss")==[ISS],
            "aux_opaque_bounded":bool(re.fullmatch(r"[!-~]{16,256}",aux)),
            "aux_length":len(aux),
            "code_length":len(code),
            "code_printable_ascii":code.isascii() and all(33<=ord(ch)<=126 for ch in code)
        },sort_keys=True),flush=True)
        callback=await browser.get(location)
        require(callback.status_code==303,"application callback")
        print("Local session issued: "+str(browser.cookies.get(SESSION) is not None),flush=True)
        session=await browser.get("/review/session")
        require(session.status_code==200 and session.json().get("signed_in") is True,"application session admitted")
        return session.json()["csrf"]
    def headers(csrf):
        return {"Origin":ORIGIN,"X-CTXVYR-CSRF":csrf}
    async def project(browser,csrf,name):
        response=await browser.post("/review/projects",json={"project":name,"confirm":"CREATE "+name},headers=headers(csrf))
        require(response.status_code==200 and response.json().get("created") is True,"owner project created")
        return response.json()["project"]
    async with app.app.router.lifespan_context(app.app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=ORIGIN) as a, httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=ORIGIN) as b:
            caa=await login(a,"alice")
            cbb=await login(b,"bob")
            pa=await project(a,caa,"work")
            pb=await project(b,cbb,"work")
            require(pa["id"]!=pb["id"],"distinct owner projects")
            for browser,csrf,p in ((a,caa,pa),(b,cbb,pb)):
                r=await browser.post("/review/projects",json={},headers=headers(csrf))
                require(r.status_code==200 and r.json()["projects"]==[p],"owner-only project listing")
            def approval_body(project,checkpoint,expected_checkpoint=None,expected_cursor=0):
                manifest={"schema":"ctxvyr-ingest-v1","project_id":project["id"],
                    "expected_checkpoint":expected_checkpoint,"expected_cursor":expected_cursor,
                    "checkpoint":checkpoint,"events":[{"id":checkpoint,"key":"fixture-claim",
                    "kind":"hypothesis","version":1,"at":"2026-01-02T00:00:00.000000Z",
                    "source":"r57-synthetic-fixture","value":"reviewed context",
                    "supersedes":None,"expires":None,"evidence":[]}]}
                raw=json.dumps(manifest)
                digest=hashlib.sha256(raw.encode()).hexdigest()
                return {"project":"work","manifest_json":raw,"sha256":digest,"confirm":"APPROVE "+digest}
            body=approval_body(pa,"r57-first")
            before=vault.head()
            r=await a.post("/review/commit",json=body,headers=headers("invalid"))
            require(r.status_code==403 and vault.head()==before,"R57 CSRF refusal")
            r=await b.post("/review/commit",json=body,headers=headers(cbb))
            require(r.status_code==409 and vault.head()==before,"R57 cross-owner approval refused")
            r=await a.post("/review/commit",json=body,headers=headers(caa))
            require(r.status_code==200 and r.json().get("persisted") is True
                and r.json().get("project")==pa["id"] and r.json().get("cursor")==1
                and r.json().get("action_authorized") is False
                and vault.head()["generation"]==before["generation"]+1,"R57 reviewed journal persisted")
            before=vault.head()
            r=await a.post("/review/commit",json=body,headers=headers(caa))
            require(r.status_code==409 and vault.head()==before,"R57 approval replay refused")
            # Independent MCP user credentials from the same genuine provider.
            async def mcp_token(user,scope="ctxvyr:read"):
                verifier=secrets.token_urlsafe(48)
                state=secrets.token_urlsafe(32)
                async with httpx.AsyncClient(verify=ctx,trust_env=False,follow_redirects=False,timeout=10) as provider:
                    r=await provider.get(AUTH,params={"client_id":MCP_CLIENT,"redirect_uri":MCP_REDIRECT,
                        "response_type":"code","scope":scope,"state":state,"resource":MCP_RESOURCE,
                        "code_challenge":challenge(verifier),"code_challenge_method":"S256"})
                    require(r.status_code==200,"R58 MCP login form")
                    form=LoginForm();form.feed(r.text)
                    action=urljoin(str(r.url),form.action or "")
                    require(urlsplit(action).scheme=="https" and urlsplit(action).netloc=="issuer.example.invalid"
                            and "/login-actions/authenticate" in urlsplit(action).path,"R58 pinned login action")
                    r=await provider.post(action,data={"username":user,"password":values[user]})
                    require(r.status_code in (302,303),"R58 MCP authentication")
                    dest=urlsplit(r.headers["location"]);q=parse_qs(dest.query)
                    require(dest.scheme+"://"+dest.netloc+dest.path==MCP_REDIRECT and q.get("state")==[state]
                        and q.get("iss")==[ISS] and len(q.get("code",[]))==1,"R58 MCP callback")
                    r=await provider.post(TOKEN,data={"grant_type":"authorization_code","client_id":MCP_CLIENT,
                        "redirect_uri":MCP_REDIRECT,"code":q["code"][0],"code_verifier":verifier,"resource":MCP_RESOURCE})
                    require(r.status_code==200 and "refresh_token" not in r.json(),"R58 MCP token exchange")
                    return r.json()["access_token"]
            ta,tb=await mcp_token("alice"),await mcp_token("bob")
            mcp_app=build_app(Verifier(mcp),vault,[MCP_CLIENT],https_edge=True)
            async with mcp_https(mcp_app,root,ctx) as mc:
                async def rpc(access,method,params=None):
                    h={"Authorization":"Bearer "+access,"Accept":"application/json, text/event-stream",
                       "MCP-Protocol-Version":"2025-11-25"}
                    msg={"jsonrpc":"2.0","id":1,"method":method}
                    if params is not None:msg["params"]=params
                    return await mc.post("/mcp/",json=msg,headers=h)
                for access in (ta,tb):
                    r=await rpc(access,"tools/list")
                    require(r.status_code==200 and len(r.json()["result"]["tools"])==12,"R58 real MCP tool discovery")
                for access,owner in ((ta,pa),(tb,pb)):
                    r=await rpc(access,"tools/call",{"name":"build_context","arguments":{"project":"work","budget_bytes":4096}})
                    require(r.status_code==200 and r.json()["result"].get("isError") is False,"R58 real MCP context call")
                    report=r.json()["result"]["structuredContent"]
                    payload=json.loads(report["context_json"])
                    require(report["project"]==owner["id"] and payload["cursor"]==(1 if owner==pa else 0),"R58 approved context isolated")
                browser_token=flow.sessions[a.cookies.get(SESSION)]["token"]
                require((await rpc(browser_token,"tools/list")).status_code==401,"R58 approval token rejected by MCP")
                r=await a.post("/approval/",json=body,headers={"Authorization":"Bearer "+ta})
                require(r.status_code==401,"R58 MCP token rejected by approval")
                async with httpx.AsyncClient(verify=ctx,trust_env=False,follow_redirects=False,timeout=10) as provider:
                    r=await provider.post(REVOKE,data={"client_id":MCP_CLIENT,"token":ta,"token_type_hint":"access_token"})
                    require(r.status_code==200,"R58 MCP token revoked")
                require((await rpc(ta,"tools/list")).status_code==401,"R58 revoked MCP denied")
                require((await rpc(tb,"tools/list")).status_code==200,"R58 second MCP user remains active")
                require(vault.head()==before,"R58 read operations preserved vault")
            print("R58_MCP_GATE=PASS; R59 actual loopback HTTPS transport",flush=True)
            # Reload from disk, never initialize an existing vault during startup.
            config=root/"mcp-staging.json"
            config.write_text(json.dumps({"issuer":ISS,"resource":MCP_RESOURCE,
                "vault":str(root/"vault"),"runtime":os.environ["CTXVYR_TEST_RUNTIME"],
                "key_dir":str(root/"keys"),"anchor_dir":str(root/"anchor"),
                "initial_key_id":"first","approved_clients":[MCP_CLIENT],
                "oauth_provider":{"approved_jwks":JWKS,"discovery":"oidc","introspection":INTRO,
                    "introspection_client":MCP_RESOURCE,
                    "introspection_secret_file":str(root/"secrets"/"mcp"),"provider_ca_file":str(ca)}}))
            config.chmod(0o600)
            approval_config=root/"approval-staging.json"
            approval_config.write_text(json.dumps({"resource":RESOURCE,"approved_clients":[BROWSER],
                "introspection_client":RESOURCE,"introspection_secret_file":str(root/"secrets"/"approval")}))
            approval_config.chmod(0o600)
            browser_config=root/"browser-staging.json"
            browser_config.write_text(json.dumps({"client_id":BROWSER,"authorization_endpoint":AUTH,
                "token_endpoint":TOKEN,"resource_parameter":"resource"}))
            browser_config.chmod(0o600)
            # Exercise the actual command, with exact DNS SANs and the real provider.
            async def preflight(cert,key):
                proc=await asyncio.create_subprocess_exec(sys.executable,str(root/"staging.py"),str(config),
                    "preflight","--tls-cert",str(cert),"--tls-key",str(key),
                    "--approval-config",str(approval_config),"--browser-config",str(browser_config),
                    "--approval-cert",str(root/"approval-cert.pem"),"--approval-key",str(root/"approval-key.pem"),
                    stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
                try:out,_=await asyncio.wait_for(proc.communicate(),20)
                finally:
                    if proc.returncode is None:proc.kill();await proc.wait()
                return proc.returncode,out
            head_preflight=vault.head()
            rc,out=await preflight(root/"mcp-cert.pem",root/"mcp-key.pem")
            require(rc==0,"R61 actual CLI preflight succeeded")
            receipt=json.loads(out)
            require(receipt.get("status")=="PREFLIGHT_ONLY" and all(receipt.get(k) is True for k in
                ("vault_opened","tls_key_and_exact_san_checked","provider_metadata_verified","approval_configuration_checked"))
                and all(receipt.get(k) is False for k in ("service_started","public_deployment_authorized","stripe_verified")),
                "R61 preflight receipt boundaries")
            rc,_=await preflight(root/"approval-cert.pem",root/"approval-key.pem")
            require(rc==1,"R61 foreign certificate refused at preflight")
            rc,_=await preflight(root/"mcp-cert.pem",root/"approval-key.pem")
            require(rc==1,"R61 mismatched key refused at preflight")
            require(vault.head()==head_preflight,"R61 preflight read only")
            # The runtime must enforce the same certificate boundary even without preflight.
            with socket.socket() as reserved:
                reserved.bind(("127.0.0.1",0))
                bad_port=reserved.getsockname()[1]
            proc=await asyncio.create_subprocess_exec(sys.executable,str(root/"staging.py"),str(config),
                "serve","--port",str(bad_port),"--tls-cert",str(root/"approval-cert.pem"),
                "--tls-key",str(root/"approval-key.pem"),stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.DEVNULL)
            try:
                require(await asyncio.wait_for(proc.wait(),10)==1,"R61 wrong DNS SAN refused at startup")
            finally:
                if proc.returncode is None:proc.kill();await proc.wait()
            require(vault.head()==head_preflight,"R61 refused startup preserved anchor")
            print("R61_PREFLIGHT_GATE=PASS",flush=True)
            # A newly authenticated Alice gets access; the revoked credential must stay denied.
            fresh=await mcp_token("alice")
            anchor_before=vault.head()
            ciphertext_before=hashlib.sha256(vault.snapshot.read_bytes()).hexdigest()
            pids=[]
            for _ in range(2):
                async with staging_process(root,config) as (client,pid):
                    pids.append(pid)
                    async def read(access):
                        return await client.post("/mcp/",headers={"Authorization":"Bearer "+access,
                            "Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-11-25"},
                            json={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                                "name":"build_context","arguments":{"project":"work","budget_bytes":4096}}})
                    require((await read(ta)).status_code==401,"R60 revoked credential still denied")
                    for access,owner,cursor in ((fresh,pa,1),(tb,pb,0)):
                        r=await read(access)
                        require(r.status_code==200 and r.json()["result"].get("isError") is False,
                            "R60 authenticated context after process launch")
                        report=r.json()["result"]["structuredContent"]
                        payload=json.loads(report["context_json"])
                        require(report["project"]==owner["id"] and payload["cursor"]==cursor,
                            "R60 persisted owner context recovered")
                require(vault.head()==anchor_before and hashlib.sha256(vault.snapshot.read_bytes()).hexdigest()==ciphertext_before,
                    "R60 ciphertext and anchor unchanged")
                require(not vault.workspace_path.exists(),"R60 volatile plaintext workspace absent")
            require(len(set(pids))==2,"R60 distinct process restart")
            print("R60_PROCESS_RESTART_GATE=PASS; Linux staging process restart, not WSL2 reboot",flush=True)

            # Retrieve the actual token only inside this isolated test process.
            sid=a.cookies.get(SESSION)
            token=flow.sessions[sid]["token"]
            async with httpx.AsyncClient(verify=ctx,trust_env=False,follow_redirects=False,timeout=10) as provider:
                r=await provider.post(REVOKE,data={"client_id":BROWSER,"token":token,"token_type_hint":"access_token"})
                require(r.status_code==200,"actual session token revoked")
            r=await a.post("/review/projects",json={"project":"denied","confirm":"CREATE denied"},headers=headers(caa))
            require(r.status_code==403 and vault.head()==before,"revoked session cannot write")
            r=await a.post("/review/commit",json=approval_body(pa,"r57-second","r57-first",1),headers=headers(caa))
            require(r.status_code==403 and vault.head()==before,"R57 revoked approval refused")
            require((await a.get("/review/session")).json().get("signed_in") is False,"revoked session invalidated")
            r=await b.post("/review/projects",json={},headers=headers(cbb))
            require(r.status_code==200 and r.json()["projects"]==[pb],"other session unaffected")
            await project(b,cbb,"still-active")
    # Qualify the independent approval CLI over genuine network TLS, not ASGI transport.
    async def network_login(browser,user):
        r=await browser.post("/review/login",headers={"Origin":ORIGIN})
        require(r.status_code==200,"R62 approval login initiated")
        url=r.json()["authorization_url"]
        require(urlsplit(url).scheme=="https" and urlsplit(url).netloc=="issuer.example.invalid"
            and urlsplit(url).path==urlsplit(AUTH).path,"R62 pinned provider origin")
        async with httpx.AsyncClient(verify=ctx,trust_env=False,follow_redirects=False,timeout=10) as provider:
            r=await provider.get(url)
            require(r.status_code==200,"R62 provider login form")
            form=LoginForm();form.feed(r.text)
            action=urljoin(str(r.url),form.action or "")
            require(urlsplit(action).scheme=="https" and urlsplit(action).netloc=="issuer.example.invalid"
                and "/login-actions/authenticate" in urlsplit(action).path,"R62 pinned form action")
            r=await provider.post(action,data={"username":user,"password":values[user]})
            require(r.status_code in (302,303),"R62 provider login")
            dest=urlsplit(r.headers["location"])
            require(dest.scheme+"://"+dest.netloc+dest.path==REDIRECT,"R62 callback exact")
        # The fixture uses an ephemeral loopback port instead of production port 443.
        r=await browser.get(dest.path+"?"+dest.query)
        require(r.status_code==303,"R62 callback processed")
        r=await browser.get("/review/session")
        require(r.status_code==200 and r.json().get("signed_in") is True,"R62 real HTTPS session")
        return r.json()["csrf"]
    async with staging_process(root,config,approval_config=approval_config,browser_config=browser_config) as (review,pid1):
        csrf=await network_login(review,"bob")
        r=await review.post("/review/projects",json={},headers=headers(csrf))
        require(r.status_code==200 and pb in r.json()["projects"] and pa not in r.json()["projects"],
            "R62 owner isolation through HTTPS")
        approved=approval_body(pb,"r62-bob")
        old_head=vault.head()
        r=await review.post("/review/commit",json=approved,headers=headers(csrf))
        require(r.status_code==200 and r.json().get("persisted") is True
            and r.json().get("project")==pb["id"] and vault.head()["generation"]==old_head["generation"]+1,
            "R62 HTTPS reviewed context committed")
        previous_session=review.cookies.get(SESSION)
        require(previous_session is not None,"R62 session cookie issued")
        saved=vault.head()
    async with staging_process(root,config,approval_config=approval_config,browser_config=browser_config) as (review,pid2):
        require(pid1!=pid2,"R62 distinct approval restart")
        review.cookies.set(SESSION,previous_session,domain="approve.example.invalid",path="/")
        r=await review.get("/review/session")
        require(r.status_code==200 and r.json().get("signed_in") is False,"R62 old local session expired on restart")
        csrf=await network_login(review,"bob")
        r=await review.post("/review/commit",json=approved,headers=headers(csrf))
        require(r.status_code==409 and vault.head()==saved,"R62 replay refused after restart")
    fresh_bob=await mcp_token("bob")
    async with staging_process(root,config) as (client,_):
        r=await client.post("/mcp/",headers={"Authorization":"Bearer "+fresh_bob,
            "Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-11-25"},
            json={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                "name":"build_context","arguments":{"project":"work","budget_bytes":4096}}})
        require(r.status_code==200 and r.json()["result"].get("isError") is False,"R62 MCP recovered approved context")
        report=r.json()["result"]["structuredContent"];payload=json.loads(report["context_json"])
        require(report["project"]==pb["id"] and payload["cursor"]==1 and payload["checkpoint"]=="r62-bob",
            "R62 independent service recovered exact checkpoint")
    require(vault.head()==saved and not vault.workspace_path.exists(),"R62 read only and no residual plaintext")
    print("R62_APPROVAL_HTTPS_RESTART_GATE=PASS; separate Linux processes, not WSL2 or public deployment",flush=True)
    # Exercise the official pinned Python MCP client rather than hand-written JSON-RPC.
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    from tool_contract import DESCRIPTIONS
    from jsonschema import Draft202012Validator
    fresh_alice=await mcp_token("alice")
    fresh_bob=await mcp_token("bob")
    async with staging_process(root,config) as (client,_):
        url=str(client.base_url).rstrip("/")+"/mcp/"
        tls=ssl.create_default_context(cafile=str(root/"mcp-cert.pem"))
        for access,owner,checkpoint in ((fresh_alice,pa,"r57-first"),(fresh_bob,pb,"r62-bob")):
            async with asyncio.timeout(25):
                async with httpx.AsyncClient(verify=tls,trust_env=False,follow_redirects=False,
                        timeout=10,headers={"Host":"mcp.example.invalid","Authorization":"Bearer "+access}) as transport:
                    async with streamable_http_client(url,http_client=transport,terminate_on_close=False) as (reader,writer,session_id):
                        async with ClientSession(reader,writer) as session:
                            init=await session.initialize()
                            require(init.serverInfo.name=="CTXVYR" and init.capabilities.tools is not None,
                                "R66 SDK initialization and capability negotiation")
                            listing=await session.list_tools()
                            tools={tool.name:tool for tool in listing.tools}
                            require(len(listing.tools)==len(DESCRIPTIONS)==12 and set(tools)==set(DESCRIPTIONS),
                                "R66 SDK complete tool inventory")
                            require(all(t.outputSchema is not None for t in listing.tools),"R66 SDK output schemas advertised")
                            result=await session.call_tool("build_context",{"project":"work","budget_bytes":4096})
                            require(not result.isError and result.structuredContent is not None,
                                "R66 SDK structured context response")
                            report=result.structuredContent
                            Draft202012Validator(tools["build_context"].outputSchema).validate(report)
                            payload=json.loads(report["context_json"])
                            require(report["project"]==owner["id"] and payload["checkpoint"]==checkpoint
                                and payload["cursor"]==1 and report["action_authorized"] is False,
                                "R66 SDK exact isolated context")
                            # Qualify all eleven read/analysis tools using actual SDK calls.
                            async def checked(name,args):
                                response=await session.call_tool(name,args)
                                require(response.isError is False and response.structuredContent is not None,
                                    "R67 SDK "+name+" successful")
                                value=response.structuredContent
                                Draft202012Validator(tools[name].outputSchema).validate(value)
                                require(value.get("action_authorized") is False and
                                    (name=="list_projects" or value.get("project")==owner["id"]),
                                    "R67 SDK "+name+" owner and authority boundary")
                                return value
                            projects=await checked("list_projects",{})
                            require("work" in projects["projects"] and
                                ("still-active" in projects["projects"])==(owner==pb),
                                "R67 SDK exact owner project listing")
                            for name in ("describe","audit","inspect","project_progress","diagnose_loops"):
                                value=await checked(name,{"project":"work"})
                                if name in ("project_progress","diagnose_loops"):
                                    require(value["cursor"]==1 and value["checkpoint"]==checkpoint,
                                        "R67 SDK "+name+" exact checkpoint")
                            unified=await checked("resume_project",{"project":"work","budget_bytes":4096})
                            require(unified["cursor"]==1 and unified["checkpoint"]==checkpoint and
                                unified["progress"]["as_of"]==unified["loops"]["as_of"]==unified["as_of"] and
                                json.loads(unified["context"]["context_json"])["checkpoint"]==checkpoint,
                                "R67 SDK unified snapshot consistent")
                            keys=["fixture-claim","absent-r67"]
                            lookup=await checked("lookup",{"project":"work","keys":keys})
                            expected={row["key"]:row["status"] for row in lookup["statuses"]}
                            require(expected=={"fixture-claim":"available","absent-r67":"missing"} and
                                len(lookup["entries"])==1 and lookup["entries"][0]["value"]=="reviewed context",
                                "R67 SDK lookup exact value and missing key")
                            candidate={"action_authorized":False,"results":[
                                {"key":"fixture-claim","status":"available","value":"reviewed context"},
                                {"key":"absent-r67","status":"missing","value":None}]}
                            args={"project":"work","keys":keys,"candidate_json":json.dumps(candidate)}
                            correct=await checked("verify_answer",args)
                            require(correct["accepted"] is True,"R67 SDK correct answer accepted")
                            candidate["results"][0]["value"]="incorrect fixture value"
                            wrong=await checked("verify_answer",args|{"candidate_json":json.dumps(candidate)})
                            require(wrong["accepted"] is False,"R67 SDK incorrect answer rejected")
                            plan=await checked("plan_resources",{"project":"work","keys":["fixture-claim"],
                                "costs":[{"start":0,"stop":1,"prompt_tokens":100,"output_reserve":20}],
                                "budget":{"context":256,"total_tokens":256,"max_calls":1,"max_group":1,"margin":10}})
                            require(plan["feasible"] is True and plan["calls"]==1 and plan["reserved_tokens"]==130
                                and plan["execution_performed"] is False,"R67 SDK bounded advisory plan")
                            unauthorized=await session.call_tool("build_context",{"project":"nonexistent","budget_bytes":4096})
                            require(unauthorized.isError is True,"R67 SDK unavailable project refused")
                            denied=await session.call_tool("propose_ingest",{"project":"work",
                                "manifest_json":approval_body(owner,"r66-denied",checkpoint,1)["manifest_json"]})
                            require(denied.isError is True,"R66 SDK read-only token cannot propose")
                            require(session_id() is None,"R66 SDK stateless session")
    require(vault.head()==saved and not vault.workspace_path.exists(),"R66 SDK calls preserved vault")
    print("R67_READ_TOOL_MATRIX_GATE=PASS; eleven read and analysis tools plus proposal refusal",flush=True)
    print("R66_OFFICIAL_MCP_SDK_GATE=PASS; pinned Python SDK 1.30.0, supplied real OAuth tokens, not platform registration",flush=True)
    # Real provider grants a separate proposal scope; this is still not approval.
    proposing=await mcp_token("alice","ctxvyr:read ctxvyr:propose")
    identity=await Verifier(mcp).verify(proposing)
    require(identity.scopes=={"ctxvyr:read","ctxvyr:propose"},"R68 actual proposal scope")
    def proposal_for(owner,base,checkpoint):
        manifest=json.loads(approval_body(owner,checkpoint,base,1)["manifest_json"])
        manifest["events"][0]["key"]="r68-new-claim"
        manifest["events"][0]["value"]="independently reviewed proposal"
        return json.dumps(manifest,separators=(",",":"))
    raw=proposal_for(pa,"r57-first","r68-proposed")
    cross=proposal_for(pb,"r62-bob","r68-cross-owner")
    proposal_head=vault.head()
    proposal_cipher=hashlib.sha256(vault.snapshot.read_bytes()).hexdigest()
    async with staging_process(root,config) as (client,_):
        url=str(client.base_url).rstrip("/")+"/mcp/"
        tls=ssl.create_default_context(cafile=str(root/"mcp-cert.pem"))
        async with httpx.AsyncClient(verify=tls,trust_env=False,timeout=10,
                headers={"Host":"mcp.example.invalid","Authorization":"Bearer "+proposing}) as transport:
            async with streamable_http_client(url,http_client=transport,terminate_on_close=False) as (reader,writer,_):
                async with ClientSession(reader,writer) as session:
                    await session.initialize()
                    result=await session.call_tool("propose_ingest",{"project":"work","manifest_json":raw})
                    require(result.isError is False and result.structuredContent is not None,"R68 valid scoped proposal")
                    reviewed=result.structuredContent
                    require(reviewed["manifest_json"]==raw and reviewed["proposal_sha256"]==hashlib.sha256(raw.encode()).hexdigest()
                        and reviewed["project"]==pa["id"] and reviewed["proposed_cursor"]==2
                        and reviewed["review_required"] is True and reviewed["persisted"] is False
                        and reviewed["action_authorized"] is False,"R68 exact uncommitted review receipt")
                    denied=await session.call_tool("propose_ingest",{"project":"work","manifest_json":cross})
                    require(denied.isError is True,"R68 cross-owner proposal refused")
                    result=await session.call_tool("build_context",{"project":"work","budget_bytes":4096})
                    require(result.isError is False and json.loads(result.structuredContent["context_json"])["checkpoint"]=="r57-first",
                        "R68 proposed data not visible before approval")
    require(vault.head()==proposal_head and hashlib.sha256(vault.snapshot.read_bytes()).hexdigest()==proposal_cipher
        and not vault.workspace_path.exists(),"R68 proposal preserved ciphertext and anchor")
    digest=reviewed["proposal_sha256"]
    body={"project":"work","manifest_json":reviewed["manifest_json"],"sha256":digest,"confirm":"APPROVE "+digest}
    async with staging_process(root,config,approval_config=approval_config,browser_config=browser_config) as (review,_):
        r=await review.post("/approval/",json=body,headers={"Authorization":"Bearer "+proposing})
        require(r.status_code==401 and vault.head()==proposal_head,"R68 proposal token cannot approve")
        csrf=await network_login(review,"alice")
        r=await review.post("/review/commit",json=body,headers=headers(csrf))
        require(r.status_code==200 and r.json().get("persisted") is True and r.json().get("cursor")==2
            and vault.head()["generation"]==proposal_head["generation"]+1,"R68 independent approval committed exact proposal")
    committed=vault.head()
    async with staging_process(root,config) as (client,_):
        url=str(client.base_url).rstrip("/")+"/mcp/"
        async with httpx.AsyncClient(verify=tls,trust_env=False,timeout=10,
                headers={"Host":"mcp.example.invalid","Authorization":"Bearer "+proposing}) as transport:
            async with streamable_http_client(url,http_client=transport,terminate_on_close=False) as (reader,writer,_):
                async with ClientSession(reader,writer) as session:
                    await session.initialize()
                    result=await session.call_tool("lookup",{"project":"work","keys":["r68-new-claim"]})
                    require(result.isError is False and result.structuredContent["cursor"]==2
                        and result.structuredContent["entries"][0]["value"]=="independently reviewed proposal",
                        "R68 approved context visible")
                    replay=await session.call_tool("propose_ingest",{"project":"work","manifest_json":raw})
                    require(replay.isError is True,"R68 already committed proposal refused")
    require(vault.head()==committed and not vault.workspace_path.exists(),"R68 final read-only integrity")
    print("R68_REAL_PROPOSAL_REVIEW_GATE=PASS; separate OAuth scopes and exact human-review boundary",flush=True)
    # Both actual launchers run simultaneously against one persistent vault.
    simultaneous=await mcp_token("alice")
    next_body=approval_body(pa,"r69-concurrent","r68-proposed",2)
    manifest=json.loads(next_body["manifest_json"])
    manifest["events"][0]["key"]="r69-new-claim"
    next_body["manifest_json"]=json.dumps(manifest,separators=(",",":"))
    next_body["sha256"]=hashlib.sha256(next_body["manifest_json"].encode()).hexdigest()
    next_body["confirm"]="APPROVE "+next_body["sha256"]
    async with staging_process(root,config) as (client,pid_mcp):
        async with staging_process(root,config,approval_config=approval_config,browser_config=browser_config) as (review,pid_review):
            require(pid_mcp!=pid_review,"R69 independent concurrent service processes")
            csrf=await network_login(review,"alice")
            async def read_context():
                return await client.post("/mcp/",headers={"Authorization":"Bearer "+simultaneous,
                    "Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-11-25"},
                    json={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
                        "name":"build_context","arguments":{"project":"work","budget_bytes":4096}}})
            baseline=vault.head()
            original=hashlib.sha256(vault.snapshot.read_bytes()).hexdigest()
            # The parent deliberately holds the same real flock. Neither child may bypass it.
            with vault.lock():
                refused_read,refused_write=await asyncio.gather(read_context(),
                    review.post("/review/commit",json=next_body,headers=headers(csrf)))
                require(refused_read.status_code==503 and refused_read.headers.get("Retry-After")=="1",
                    "R69 MCP lock contention refused")
                require(refused_write.status_code in (403,503),"R69 approval lock contention refused")
                require(vault.head()==baseline and hashlib.sha256(vault.snapshot.read_bytes()).hexdigest()==original,
                    "R69 held lock preserved persistent state")
            session_check=await review.get("/review/session")
            require(session_check.status_code==200 and session_check.json().get("signed_in") is True,
                "R69 session recovered after transient lock")
            # The actual services remain running while the approved change is committed.
            r=await review.post("/review/commit",json=next_body,headers=headers(csrf))
            require(r.status_code==200 and r.json().get("cursor")==3 and r.json().get("persisted") is True,
                "R69 approval recovered after lock release")
            post_commit=vault.head()
            require(post_commit["generation"]==baseline["generation"]+1,
                "R69 exactly one durable generation")
            r=await read_context()
            require(r.status_code==200 and r.json()["result"].get("isError") is False,
                "R69 running MCP recovered without restart")
            report=r.json()["result"]["structuredContent"]
            payload=json.loads(report["context_json"])
            require(report["project"]==pa["id"] and payload["checkpoint"]=="r69-concurrent" and payload["cursor"]==3,
                "R69 running MCP observed committed checkpoint")
            r=await review.post("/review/commit",json=next_body,headers=headers(csrf))
            require(r.status_code==409 and vault.head()==post_commit,
                "R69 repeated approval did not republish")
    require(vault.head()==post_commit and not vault.workspace_path.exists(),
        "R69 concurrent lifetime ended with intact vault and no plaintext workspace")
    print("R69_CONCURRENT_SERVICES_GATE=PASS; simultaneous loopback HTTPS processes and deterministic cross-process lock",flush=True)



    print("R56_APPROVAL_GATE=PASS; actual ASGI service, real Keycloak TLS, no public deployment",flush=True)

if __name__=="__main__":
    os.umask(0o077)
    try:asyncio.run(run(Path(sys.argv[1])))
    except Exception as exc:
        # Diagnostic labels are static and never include credential values.
        if type(exc) is ValueError and len(exc.args)==1 and isinstance(exc.args[0],str) and (exc.args[0].startswith(("R58 ","R59 ","R60 ","R61 ","R62 ","R66 ","R67 ","R68 ","R69 ")) or exc.args[0] in (
            "application login","pinned authorization URL","provider login form","pinned login form action",
            "provider authenticated user","exact application callback","application callback","application session admitted",
            "owner project created","distinct owner projects","owner-only project listing","actual session token revoked",
            "revoked session cannot write","revoked session invalidated","other session unaffected",
            "R57 CSRF refusal","R57 cross-owner approval refused","R57 reviewed journal persisted",
            "R57 approval replay refused","R57 revoked approval refused")):
            print("Failed gate: "+exc.args[0],file=sys.stderr)
        sys.exit("R56 qualification refused: "+type(exc).__name__)
