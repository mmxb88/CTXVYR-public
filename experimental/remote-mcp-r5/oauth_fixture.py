"""Loopback-only OAuth protocol qualification, not a production identity provider."""
import contextvars
import hashlib
import hmac
import re
import secrets
import time
from urllib.parse import urlencode
from pydantic import AnyHttpUrl
from starlette.responses import JSONResponse,RedirectResponse
from starlette.routing import Route
from mcp.server.auth.provider import AuthorizationCode,AccessToken,RefreshToken,AuthorizeError,TokenError
from mcp.server.auth.routes import create_auth_routes,create_protected_resource_routes,build_resource_metadata_url
from mcp.server.auth.settings import ClientRegistrationOptions,RevocationOptions
from mcp.server.auth.handlers.token import TokenHandler
from mcp.server.auth.middleware.client_auth import ClientAuthenticator
from mcp.server.transport_security import RequestBodyLimitMiddleware
from mcp.shared.auth import OAuthClientInformationFull,OAuthToken

ISSUER='http://127.0.0.1:8765/'
RESOURCE=ISSUER+'mcp/'
CALLBACK='http://127.0.0.1:8766/callback'
CLIENT='ctxvyr-fixture-client'
SCOPE='ctxvyr:read'
METADATA=str(build_resource_metadata_url(AnyHttpUrl(RESOURCE)))
principal=contextvars.ContextVar('ctxvyr_principal',default=None)

def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def random_id():return secrets.token_urlsafe(32)

class FixtureProvider:
    def __init__(self,secret):
        if not re.fullmatch(r'[A-Za-z0-9_-]{43}',secret):raise ValueError('fixture secret required')
        self.secret=secret
        self.client=OAuthClientInformationFull(client_id=CLIENT,client_secret=secret,
            redirect_uris=[CALLBACK],scope=SCOPE,token_endpoint_auth_method='client_secret_post',
            grant_types=['authorization_code','refresh_token'],response_types=['code'])
        self.pending={};self.codes={};self.access={};self.refresh={};self.families={}
    def prune(self):
        now=time.time()
        for store,expiry in [(self.pending,lambda x:x[1]),(self.codes,lambda x:x.expires_at),
                            (self.access,lambda x:x.expires_at),(self.refresh,lambda x:x.expires_at)]:
            for k,v in list(store.items()):
                if expiry(v)<=now:store.pop(k,None);self.families.pop(k,None)
    async def get_client(self,client_id):return self.client if client_id==CLIENT else None
    async def register_client(self,client_info):raise NotImplementedError
    async def authorize(self,client,params):
        self.prune()
        if params.resource!=RESOURCE or params.scopes!=[SCOPE] or str(params.redirect_uri)!=CALLBACK:
            raise AuthorizeError('invalid_request','wrong fixture resource or scope')
        if not params.state or len(params.state)>256 or not re.fullmatch(r'[A-Za-z0-9_-]{43}',params.code_challenge):
            raise AuthorizeError('invalid_request','invalid state or PKCE challenge')
        if len(self.pending)>=32:raise AuthorizeError('temporarily_unavailable','fixture limit')
        ticket=random_id();self.pending[digest(ticket)]=(params,time.time()+60)
        return ISSUER+'fixture-consent?'+urlencode({'ticket':ticket})
    async def consent(self,request):
        # Test harness capability, NOT user authentication. Never expose publicly.
        if not hmac.compare_digest(request.headers.get('x-fixture-consent',''),self.secret):
            return JSONResponse({'error':'fixture authorization required'},status_code=403)
        form=await request.form()
        if set(form)!={'ticket','subject','decision'} or any(len(form.getlist(k))!=1 for k in form):
            return JSONResponse({'error':'invalid fixture request'},status_code=400)
        ticket,subject,decision=(form[k] for k in ('ticket','subject','decision'))
        if not all(isinstance(x,str) for x in (ticket,subject,decision)) or subject not in ('alice','bob') or decision not in ('allow','deny'):
            return JSONResponse({'error':'invalid fixture decision'},status_code=400)
        self.prune();entry=self.pending.pop(digest(ticket),None)
        if entry is None:return JSONResponse({'error':'invalid fixture ticket'},status_code=400)
        params,_=entry
        if decision=='deny':
            return RedirectResponse(CALLBACK+'?'+urlencode({'error':'access_denied','state':params.state}),status_code=302,headers={'Cache-Control':'no-store'})
        if len(self.codes)>=32:return JSONResponse({'error':'fixture limit'},status_code=503)
        code=random_id()
        self.codes[digest(code)]=AuthorizationCode(code=code,client_id=CLIENT,scopes=[SCOPE],
            expires_at=time.time()+60,code_challenge=params.code_challenge,redirect_uri=params.redirect_uri,
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,resource=RESOURCE,subject=subject)
        return RedirectResponse(CALLBACK+'?'+urlencode({'code':code,'state':params.state}),status_code=302,headers={'Cache-Control':'no-store'})
    async def load_authorization_code(self,client,authorization_code):
        self.prune();return self.codes.get(digest(authorization_code))
    def issue(self,subject,family):
        self.prune()
        if len(self.access)>=64 or len(self.refresh)>=64:raise TokenError('invalid_grant','fixture limit')
        a,r=random_id(),random_id();now=int(time.time())
        self.access[digest(a)]=AccessToken(token=a,client_id=CLIENT,scopes=[SCOPE],expires_at=now+120,
            resource=RESOURCE,subject=subject,claims={'iss':ISSUER})
        self.refresh[digest(r)]=RefreshToken(token=r,client_id=CLIENT,scopes=[SCOPE],expires_at=now+300,
            resource=RESOURCE,subject=subject)
        self.families[digest(a)]=family;self.families[digest(r)]=family
        return OAuthToken(access_token=a,refresh_token=r,token_type='Bearer',expires_in=120,scope=SCOPE)
    async def exchange_authorization_code(self,client,authorization_code):
        self.prune()
        code=self.codes.pop(digest(authorization_code.code),None)
        if code is None or code!=authorization_code or code.resource!=RESOURCE or code.client_id!=client.client_id:
            raise TokenError('invalid_grant','code no longer valid')
        return self.issue(code.subject,random_id())
    async def load_access_token(self,token):
        self.prune();return self.access.get(digest(token))
    async def load_refresh_token(self,client,refresh_token):
        self.prune();return self.refresh.get(digest(refresh_token))
    def drop_family(self,family):
        for k,v in list(self.families.items()):
            if v==family:
                self.access.pop(k,None);self.refresh.pop(k,None);self.families.pop(k,None)
    async def exchange_refresh_token(self,client,refresh_token,scopes):
        self.prune();k=digest(refresh_token.token)
        if self.refresh.get(k)!=refresh_token or refresh_token.client_id!=client.client_id or scopes!=[SCOPE]:
            raise TokenError('invalid_grant','refresh refused')
        family=self.families[k];self.drop_family(family)
        return self.issue(refresh_token.subject,family)
    async def revoke_token(self,token):
        family=self.families.get(digest(token.token))
        if family:self.drop_family(family)
    async def token(self,request):
        form=await request.form()
        if any(len(form.getlist(k))!=1 for k in form) or form.get('resource')!=RESOURCE:
            return JSONResponse({'error':'invalid_request'},status_code=400,headers={'Cache-Control':'no-store'})
        if form.get('grant_type')=='authorization_code':
            verifier=form.get('code_verifier')
            if not isinstance(verifier,str) or not re.fullmatch(r'[A-Za-z0-9._~-]{43,128}',verifier):
                return JSONResponse({'error':'invalid_grant'},status_code=400,headers={'Cache-Control':'no-store'})
        return await TokenHandler(self,ClientAuthenticator(self)).handle(request)

    def routes(self):
        routes=create_auth_routes(self,AnyHttpUrl(ISSUER),
            client_registration_options=ClientRegistrationOptions(enabled=False,valid_scopes=[SCOPE]),
            revocation_options=RevocationOptions(enabled=True))
        # Keep the SDK token handler, add exact resource and duplicate-field checks.
        routes=[r for r in routes if r.path!='/token']
        from starlette.routing import request_response
        routes.append(Route('/token',endpoint=RequestBodyLimitMiddleware(request_response(self.token),16384),methods=['POST']))
        routes.append(Route('/fixture-consent',endpoint=RequestBodyLimitMiddleware(request_response(self.consent),4096),methods=['POST']))
        return routes+create_protected_resource_routes(AnyHttpUrl(RESOURCE),[AnyHttpUrl(ISSUER)],[SCOPE])

class Gate:
    def __init__(self,app,provider):self.app,self.provider=app,provider
    async def __call__(self,scope,receive,send):
        headers=[v for k,v in scope['headers'] if k.lower()==b'authorization']
        token=None
        if len(headers)==1 and headers[0].startswith(b'Bearer ') and len(headers[0])<=128:
            try:token=await self.provider.load_access_token(headers[0][7:].decode('ascii'))
            except UnicodeError:pass
        if token is None or token.resource!=RESOURCE or token.subject not in ('alice','bob') or token.scopes!=[SCOPE]:
            return await JSONResponse({'error':'invalid_token'},status_code=401,
                headers={'WWW-Authenticate':'Bearer resource_metadata="'+METADATA+'", error="invalid_token"','Cache-Control':'no-store'})(scope,receive,send)
        context=principal.set(token.subject)
        try:await self.app(scope,receive,send)
        finally:principal.reset(context)
