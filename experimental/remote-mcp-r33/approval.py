"""Independent HTTPS approval plane; no MCP write tool, no browser session."""
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime,timezone
from pathlib import Path
import hmac
import json
import sqlite3
from urllib.parse import urlsplit
from aco.journal import Journal,instant
from anchored_vault import AnchoredVault
from admission import Admission,Busy
from catalog import Refused,Conflict,slug
from cryptography.exceptions import InvalidTag
from edge import Edge,Window
from external_oauth import Settings,Verifier,Gate,https_url,metadata_response,fetch_jwks
from ingest import parse,apply_new,unique,fail_constant
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from vault import read_private
from review_assets import ASSETS,load_assets,serve

SCOPE="ctxvyr:approve"
MAX=8192
META="/.well-known/oauth-protected-resource/approval/"

@dataclass(frozen=True)
class ApprovalSettings(Settings):
    def __post_init__(self):
        self.validate_provider()
        if https_url(self.resource).path!="/approval/":raise ValueError("invalid approval resource")
    @property
    def metadata(self):
        return self.resource.removesuffix("/approval/")+META
    def document(self):
        return {"resource":self.resource,"authorization_servers":[self.issuer],"scopes_supported":[SCOPE],"bearer_methods_supported":["header"]}

def provider_pins(settings):
    return {k:v for k,v in settings.provider_options().items() if k not in ("introspection_client","introspection_secret_file")}

def approval_clients(mcp,settings,mcp_clients,clients):
    if type(mcp) is not Settings or type(settings) is not ApprovalSettings or mcp.issuer!=settings.issuer or provider_pins(mcp)!=provider_pins(settings) or urlsplit(mcp.resource).hostname==urlsplit(settings.resource).hostname:raise ValueError("separate approval host, same issuer required")
    if not isinstance(clients,(list,tuple,frozenset)) or not 1<=len(clients)<=32 or any(type(c) is not str or not 1<=len(c)<=512 or not c.strip() for c in clients):raise ValueError("approval client allowlist")
    if len(set(clients))!=len(clients) or set(mcp_clients)&set(clients):raise ValueError("disjoint client allowlists required")
    if settings.introspection is not None:
        if settings.introspection_client != settings.resource or settings.introspection_client == mcp.introspection_client:
            raise ValueError("approval introspection must bind its sole audience")
        if settings.introspection_secret_file == mcp.introspection_secret_file or settings.introspection_secret_file.resolve() == mcp.introspection_secret_file.resolve():
            raise ValueError("separate introspection secrets required")
        if {settings.introspection_client,mcp.introspection_client} & (set(mcp_clients)|set(clients)):
            raise ValueError("introspection and issuing clients must be disjoint")
    return frozenset(clients)

def approve(vault,identity,clients,body,sandbox_price=None):
    if identity.client_id not in clients or SCOPE not in identity.scopes or {"ctxvyr:propose","ctxvyr:ingest"}&identity.scopes:raise ValueError("approval identity refused")
    if type(body) is not dict or set(body)!={"project","manifest_json","sha256","confirm"}:raise ValueError("invalid approval")
    slug(body["project"])
    if type(body["manifest_json"]) is not str or type(body["sha256"]) is not str or body["confirm"]!="APPROVE "+body["sha256"]:raise ValueError("exact explicit confirmation required")
    raw=body["manifest_json"].encode("utf-8")
    if not 1<=len(raw)<=MAX:raise ValueError("manifest cap")
    m=parse(raw,body["sha256"])
    at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    if any(instant(e["at"])>instant(at) for e in m["events"]):raise ValueError("future event")
    # The owner, immutable project, checkpoint and cursor are checked under the same vault lock.
    # No replay can publish a second write; old approvals must be reviewed against the new base.
    with vault.session(write=True) as cat:
        if sandbox_price is not None:
            from entitlement import require
            require(cat,identity.account,sandbox_price)
        ident,path,_=cat.select(identity.account,body["project"])
        if ident!=m["project_id"]:raise ValueError("project mismatch")
        with Journal(path,ident) as j:
            current=j.recover(as_of=at)
            cursor=apply_new(j,m,at,current)
            result=dict(project=ident,checkpoint=m["checkpoint"],cursor=cursor,approved_sha256=body["sha256"],persisted=True,action_authorized=False)
        if sandbox_price is not None:require(cat,identity.account,sandbox_price)
    return result

def build_approval(mcp_settings,settings,vault,mcp_clients,clients,*,loader=fetch_jwks,browser=None,oauth_transport=None,self_service=False,sandbox_price=None):
    if not isinstance(vault,AnchoredVault):raise ValueError("anchored vault required")
    clients=approval_clients(mcp_settings,settings,mcp_clients,clients)
    if type(self_service) is not bool or (self_service and browser is None):raise ValueError("explicit browser enrollment required")
    if sandbox_price is not None:
        from billing import ident
        ident(sandbox_price,"price_")
    assets=load_assets()
    verifier=Verifier(settings,loader=loader,required_scope=SCOPE,strict_audience=True)
    admission=Admission(1)
    accounts=Window(12,capacity=1000)
    async def handle(request,identity=None):
        if identity is None:identity=request.scope["state"]["ctxvyr_identity"]
        if identity.client_id not in clients or {"ctxvyr:propose","ctxvyr:ingest"}&identity.scopes:
            return JSONResponse({"error":"approval_refused"},status_code=403)
        if not accounts.allow(identity.account):return JSONResponse({"error":"rate_limited"},status_code=429,headers={"Retry-After":"60"})
        if request.headers.get("content-type")!="application/json":return JSONResponse({"error":"json_required"},status_code=415)
        try:
            raw=await request.body()
            body=json.loads(raw,object_pairs_hook=unique,parse_constant=fail_constant)
            result=await admission.run(approve,vault,identity,clients,body,sandbox_price)
            return JSONResponse(result)
        except (Busy,BlockingIOError):return JSONResponse({"error":"busy"},status_code=503,headers={"Retry-After":"1"})
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError,Refused,Conflict,sqlite3.Error,OSError,InvalidTag):
            return JSONResponse({"error":"approval_refused"},status_code=409)
    async def projects(request,identity):
        from self_service import list_owned,create_owned,decode_create
        if not accounts.allow(identity.account):return JSONResponse({"error":"rate_limited"},status_code=429,headers={"Retry-After":"60"})
        if request.headers.get("content-type")!="application/json":return JSONResponse({"error":"json_required"},status_code=415)
        try:
            raw=await request.body()
            if raw==b"{}":
                result=await admission.run(list_owned,vault,identity)
            else:
                project=decode_create(raw)
                result=await admission.run(create_owned,vault,identity,project)
            return JSONResponse(result)
        except (Busy,BlockingIOError):return JSONResponse({"error":"busy"},status_code=503,headers={"Retry-After":"1"})
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError,Refused,Conflict,sqlite3.Error,OSError,InvalidTag):
            return JSONResponse({"error":"project_request_refused"},status_code=409)
    async def meta(request):return metadata_response(settings)
    @asynccontextmanager
    async def lifespan(app):
        try:yield
        finally:await admission.close()
    # ASGI endpoint avoids any cookie-authenticated or cross-origin approval path.
    async def endpoint(scope,receive,send):
        from starlette.requests import Request
        response=await handle(Request(scope,receive))
        await response(scope,receive,send)
    async def asset(request):return serve(assets,request.url.path)
    async def account_status(account):
        from session_policy import account_status as check
        return await admission.run(check,vault,account)
    browser_routes=[]
    if browser is not None:
        from browser_oauth import BrowserFlow
        flow=BrowserFlow(settings,clients,browser,verifier,handle,transport=oauth_transport,projects=projects if self_service else None,account_status=account_status)
        browser_routes=flow.routes()
    app=Starlette(routes=[Route("/approval/",Gate(endpoint,verifier),methods=["POST"]),Route(META,meta,methods=["GET"]),Route("/.well-known/oauth-protected-resource",meta,methods=["GET"])]+[Route(p,asset,methods=["GET"]) for p in ASSETS]+browser_routes,lifespan=lifespan)
    return Edge(app,urlsplit(settings.resource).hostname,global_limit=60,paths=("/approval/",META,"/.well-known/oauth-protected-resource",*ASSETS,*(r.path for r in browser_routes)),methods=("GET","POST"),query_paths=("/review/callback",) if browser_routes else ())

def load_approval(path,mcp_settings,mcp_clients):
    config=json.loads(read_private(path,8192),object_pairs_hook=unique,parse_constant=fail_constant)
    fields={"resource","approved_clients"}
    opts=mcp_settings.provider_options()
    if mcp_settings.introspection is not None:
        fields |= {"introspection_client","introspection_secret_file"}
    if type(config) is not dict or set(config)!=fields:raise ValueError("approval config")
    if mcp_settings.introspection is not None:
        if any(type(config[k]) is not str or not config[k] for k in ("introspection_client","introspection_secret_file")):
            raise ValueError("explicit approval introspection credentials required")
        opts.update(introspection_client=config["introspection_client"],introspection_secret_file=Path(config["introspection_secret_file"]))
    settings=ApprovalSettings(mcp_settings.issuer,config["resource"], **opts)
    clients=approval_clients(mcp_settings,settings,mcp_clients,config["approved_clients"])
    if settings.introspection is not None:
        from external_oauth import introspection_secret
        mcp_secret=introspection_secret(mcp_settings)
        approval_secret=introspection_secret(settings)
        if hmac.compare_digest(mcp_secret,approval_secret):
            raise ValueError("distinct introspection secret values required")
    return settings,clients
