"""Bounded, single-process authorization-code + PKCE browser session candidate."""
import asyncio
import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlencode,urlsplit,parse_qsl
import httpx
from starlette.responses import JSONResponse,RedirectResponse
from starlette.routing import Route
from external_oauth import https_url,Refused,provider_tls
from provider_probe import assess,document
from ingest import unique,fail_constant
from vault import read_private
from admission import Busy
import sqlite3
from cryptography.exceptions import InvalidTag
import jwt

STATE="__Host-ctxvyr-state"
SESSION="__Host-ctxvyr-session"
SCOPE="ctxvyr:approve"
PATHS=("/review/login","/review/callback","/review/session","/review/logout","/review/commit")
MAX_PENDING=128
MAX_SESSIONS=128
TTL=300

@dataclass(frozen=True)
class BrowserConfig:
    client_id:str
    authorization_endpoint:str
    token_endpoint:str
    resource_parameter:str
    def validate(self,settings,clients):
        if type(self.client_id) is not str or self.client_id not in clients:raise ValueError("approval client required")
        for endpoint in (self.authorization_endpoint,self.token_endpoint):
            p=https_url(endpoint)
            if p.netloc!=urlsplit(settings.issuer).netloc or p.path in ("","/"):raise ValueError("pinned issuer endpoint required")
        if self.authorization_endpoint==self.token_endpoint or self.resource_parameter not in ("resource","audience"):raise ValueError("invalid provider profile")

def load_browser(path):
    d=json.loads(read_private(path,8192),object_pairs_hook=unique,parse_constant=fail_constant)
    if type(d) is not dict or set(d)!={"client_id","authorization_endpoint","token_endpoint","resource_parameter"}:raise ValueError("browser config")
    return BrowserConfig(**d)

def b64(b):return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")
def random_id():return secrets.token_urlsafe(32)
def challenge(verifier):return b64(hashlib.sha256(verifier.encode("ascii")).digest())
def cookie(response,name,value,age=TTL):
    response.set_cookie(name,value,max_age=age,path="/",secure=True,httponly=True,samesite="lax")
def clear(response,name):cookie(response,name,"",0)
def get_cookie(request,name):
    # Reject ambiguous cookie values rather than accepting last-wins parsing.
    found=[]
    for k,v in request.scope.get("headers",[]):
        if k.lower()==b"cookie":
            for part in v.decode("latin-1").split(";"):
                key,sep,value=part.strip().partition("=")
                if sep and key==name:found.append(value)
    return found[0] if len(found)==1 and re.fullmatch(r"[A-Za-z0-9_-]{43}",found[0]) else None

class BrowserFlow:
    def __init__(self,settings,clients,config,verifier,commit,*,transport=None,clock=time.monotonic,projects=None,account_status=None):
        config.validate(settings,clients)
        self.settings,self.clients,self.config,self.verifier,self.commit=settings,clients,config,verifier,commit
        self.origin="https://"+urlsplit(settings.resource).netloc
        self.redirect=self.origin+"/review/callback"
        self.transport,self.clock=transport,clock
        self.pending={};self.sessions={}
        self.projects=projects
        self.account_status=account_status
        if account_status is None:raise ValueError('live account admission required')
    def prune(self):
        now=self.clock()
        for store in (self.pending,self.sessions):
            for k in list(store):
                if store[k]["until"]<=now:del store[k]
    def revoke_account(self,account):
        for sid in list(self.sessions):
            if self.sessions[sid]["account"]==account:del self.sessions[sid]
        for state in list(self.pending):
            if self.pending[state].get("account")==account:del self.pending[state]
    async def allowed(self,account):
        status=await self.account_status(account)
        if status=="disabled":
            self.revoke_account(account)
            return False
        return status=="active" or (status=="unknown" and self.projects is not None)
    def same_origin(self,request):
        return request.headers.getlist("origin")==[self.origin]
    def fail(self,status=403):
        return JSONResponse({"error":"browser_request_refused"},status_code=status)
    async def verify_provider_endpoints(self,client):
        if self.settings.approved_jwks is None:
            return
        metadata=await document(client,self.settings.discovery_uri)
        assess(self.settings,metadata)
        if (metadata["authorization_endpoint"],metadata["token_endpoint"])!=(self.config.authorization_endpoint,self.config.token_endpoint):
            raise ValueError("browser endpoints differ from exact metadata")

    async def login(self,request):
        if not self.same_origin(request):return self.fail()
        if self.settings.approved_jwks is not None:
            try:
                async with httpx.AsyncClient(transport=self.transport,trust_env=False,follow_redirects=False,timeout=5,verify=provider_tls(self.settings)) as client:
                    await self.verify_provider_endpoints(client)
            except (ValueError,KeyError,httpx.HTTPError,TimeoutError,OSError):
                return self.fail(503)
        self.prune()
        old=get_cookie(request,STATE)
        if old:self.pending.pop(old,None)
        if len(self.pending)>=MAX_PENDING:return self.fail(503)
        # A renewal invalidates the old local session, and binds the next
        # authorization result to the same verified account. No refresh token.
        sid=get_cookie(request,SESSION);existing=self.sessions.get(sid)
        expected=None
        if existing:
            s,identity=await self.protected(request)
            if not s:return self.fail()
            expected=identity.account
            self.sessions.pop(sid,None)
        state=random_id();verifier=random_id()
        self.pending[state]={"verifier":verifier,"until":self.clock()+TTL,"account":expected}
        q={"response_type":"code","client_id":self.config.client_id,"redirect_uri":self.redirect,"scope":SCOPE,"state":state,"code_challenge":challenge(verifier),"code_challenge_method":"S256",self.config.resource_parameter:self.settings.resource}
        r=JSONResponse({"authorization_url":self.config.authorization_endpoint+"?"+urlencode(q)})
        cookie(r,STATE,state)
        clear(r,SESSION)
        return r
    async def exchange(self,code,verifier):
        form={"grant_type":"authorization_code","client_id":self.config.client_id,"code":code,"redirect_uri":self.redirect,"code_verifier":verifier}
        # RFC 8707 resource must be included when using that profile.
        if self.config.resource_parameter=="resource":form["resource"]=self.settings.resource
        async with httpx.AsyncClient(transport=self.transport,trust_env=False,follow_redirects=False,timeout=5,verify=provider_tls(self.settings)) as client:
            await self.verify_provider_endpoints(client)
            async with asyncio.timeout(8):
                async with client.stream("POST",self.config.token_endpoint,data=form,headers={"Accept":"application/json","Accept-Encoding":"identity"}) as r:
                    r.raise_for_status()
                    if r.headers.get("content-encoding","identity")!="identity" or r.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise ValueError("invalid token response")
                    data=bytearray()
                    async for chunk in r.aiter_bytes():
                        if len(data)+len(chunk)>32768:raise ValueError("token response cap")
                        data.extend(chunk)
        d=json.loads(data,object_pairs_hook=unique,parse_constant=fail_constant)
        if type(d) is not dict or type(d.get("token_type")) is not str or d["token_type"].lower()!="bearer" or type(d.get("access_token")) is not str or len(d["access_token"])>8192 or type(d.get("expires_in")) is not int or not 1<=d["expires_in"]<=900:raise ValueError("invalid token response")
        if "refresh_token" in d:raise ValueError("unexpected refresh credential")
        identity=await self.verifier.verify(d["access_token"])
        if identity.client_id!=self.config.client_id or identity.client_id not in self.clients or identity.scopes!={SCOPE}:raise ValueError("approval token refused")
        # Signature, issuer and audience have already been verified.
        exp=jwt.decode(d["access_token"],options={"verify_signature":False})["exp"]
        ttl=min(d["expires_in"],TTL,int(exp-time.time()))
        if ttl<1:raise ValueError("expired approval token")
        return d["access_token"],identity.account,ttl
    async def callback(self,request):
        self.prune()
        r=RedirectResponse("/review/",status_code=303)
        clear(r,STATE)
        state=get_cookie(request,STATE)
        try:
            query=parse_qsl(request.scope["query_string"].decode("ascii"),keep_blank_values=True,strict_parsing=True,max_num_fields=4)
            q=dict(query)
            fields=set(q)
            if len(q)!=len(query) or fields not in ({"code","state"},{"code","state","iss"},{"code","state","iss","session_state"}) or not state or not hmac.compare_digest(state,q["state"]) or q.get("iss",self.settings.issuer)!=self.settings.issuer:raise ValueError("callback mismatch")
            # Keycloak may include an auxiliary OIDC session identifier.
            # It is not an identity, authorization code or local session credential.
            # OIDC Session Management defines this value as opaque to the RP.
            # Accept a bounded printable non-whitespace value and discard it.
            if "session_state" in q and not re.fullmatch(r"[!-~]{16,256}",q["session_state"]):
                raise ValueError("invalid provider session identifier")
            record=self.pending.pop(state,None)
            if not record or not 1<=len(q["code"])<=2048 or not q["code"].isascii() or any(ord(c)<33 or ord(c)>126 for c in q["code"]):raise ValueError("invalid callback")
            if len(self.sessions)>=MAX_SESSIONS:raise ValueError("session cap")
            token,account,ttl=await self.exchange(q["code"],record["verifier"])
            if record["account"] is not None and account!=record["account"]:raise ValueError("renewal owner mismatch")
            if not await self.allowed(account):raise ValueError("account unavailable")
            self.prune()
            if len(self.sessions)>=MAX_SESSIONS:raise ValueError("session cap")
            old=get_cookie(request,SESSION)
            if old:self.sessions.pop(old,None)
            sid=random_id()
            self.sessions[sid]={"token":token,"account":account,"csrf":random_id(),"until":self.clock()+ttl}
            cookie(r,SESSION,sid,ttl)
            return r
        except (ValueError,TypeError,KeyError,UnicodeError,Refused,httpx.HTTPError,TimeoutError,Busy,OSError,sqlite3.Error,InvalidTag):
            if state:self.pending.pop(state,None)
            # No error, authorization code or token reflected into HTML or URLs.
            return r
    async def active(self,request):
        self.prune()
        sid=get_cookie(request,SESSION);s=self.sessions.get(sid)
        if not s:return None,None
        try:
            identity=await self.verifier.verify(s["token"])
            if identity.client_id!=self.config.client_id or identity.account!=s["account"] or identity.scopes!={SCOPE}:raise ValueError("session mismatch")
            if jwt.decode(s["token"],options={"verify_signature":False})["exp"]<=time.time():raise ValueError("expired token")
            if not await self.allowed(identity.account):return None,None
        except (Refused,ValueError):
            self.sessions.pop(sid,None);return None,None
        except (Busy,OSError,sqlite3.Error,InvalidTag):
            return None,None
        if self.sessions.get(sid) is not s or s["until"]<=self.clock():return None,None
        return s,identity
    async def session(self,request):
        s,_=await self.active(request)
        r=JSONResponse({"signed_in":bool(s),"csrf":s["csrf"] if s else None})
        if not s and get_cookie(request,SESSION) not in self.sessions:clear(r,SESSION)
        return r
    async def protected(self,request):
        if not self.same_origin(request):return None,None
        s,identity=await self.active(request)
        csrf=request.headers.getlist("x-ctxvyr-csrf")
        if not s or len(csrf)!=1 or not re.fullmatch(r"[A-Za-z0-9_-]{43}",csrf[0]) or not hmac.compare_digest(csrf[0],s["csrf"]):return None,None
        return s,identity
    async def logout(self,request):
        s,_=await self.protected(request)
        if not s:return self.fail()
        self.sessions.pop(get_cookie(request,SESSION),None)
        r=JSONResponse({"signed_in":False});clear(r,SESSION);return r
    async def submit(self,request):
        s,identity=await self.protected(request)
        if not s:return self.fail()
        return await self.commit(request,identity)
    async def manage_projects(self,request):
        if self.projects is None:return self.fail(404)
        s,identity=await self.protected(request)
        if not s:return self.fail()
        return await self.projects(request,identity)
    def routes(self):
        routes=[Route(PATHS[0],self.login,methods=["POST"]),Route(PATHS[1],self.callback,methods=["GET"]),Route(PATHS[2],self.session,methods=["GET"]),Route(PATHS[3],self.logout,methods=["POST"]),Route(PATHS[4],self.submit,methods=["POST"])]
        if self.projects is not None:routes.append(Route("/review/projects",self.manage_projects,methods=["POST"]))
        return routes
