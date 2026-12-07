import asyncio
import json
import time
import unittest
import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from external_oauth import Settings,Verifier,Gate,metadata_response
from provider_probe import probe
from starlette.applications import Starlette
from starlette.routing import Route,Mount
from starlette.responses import JSONResponse
from edge import Edge

S=Settings("https://tenant.example.com/","https://ctxvyr.example.com/mcp/")
K=rsa.generate_private_key(public_exponent=65537,key_size=2048)
J=dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(K.public_key())),kid="one",alg="RS256",use="sig")
async def loader(_):return {"keys":[J]}
def token(scope="ctxvyr:read",aud=None):
    now=int(time.time())
    return jwt.encode(dict(iss=S.issuer,aud=aud or S.resource,sub="user",client_id="approved",jti="test",scope=scope,iat=now,exp=now+120),K,algorithm="RS256",headers={"kid":"one","typ":"at+jwt"})
def metadata():
    return dict(issuer=S.issuer,authorization_endpoint=S.issuer+"authorize",token_endpoint=S.issuer+"oauth/token",jwks_uri=S.jwks_uri,response_types_supported=["code"],code_challenge_methods_supported=["S256"],grant_types_supported=["authorization_code","refresh_token"],token_endpoint_auth_methods_supported=["none"])
class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_challenge_and_least_privilege(self):
        async def endpoint(request):return JSONResponse({"ok":True})
        async def meta(request):return metadata_response(S)
        app=Edge(Starlette(routes=[Route("/.well-known/oauth-protected-resource/mcp/",meta),Route("/.well-known/oauth-protected-resource",meta),Mount("/mcp",app=Gate(Starlette(routes=[Route("/",endpoint)]),Verifier(S,loader=loader)))]),"ctxvyr.example.com")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="https://ctxvyr.example.com") as c:
            r=await c.get("/mcp/")
            self.assertEqual(r.status_code,401)
            self.assertIn('scope="ctxvyr:read"',r.headers["www-authenticate"])
            self.assertIn(S.metadata,r.headers["www-authenticate"])
            for p in ("/.well-known/oauth-protected-resource/mcp/","/.well-known/oauth-protected-resource"):
                m=await c.get(p);self.assertEqual(m.status_code,200)
                self.assertEqual(m.json()["scopes_supported"],["ctxvyr:read"])
            for value,expected in ((token("other"),403),(token(aud="https://other.example/"),401),(token(),200)):
                r=await c.get("/mcp/",headers={"Authorization":"Bearer "+value})
                self.assertEqual(r.status_code,expected)
                if expected==403:self.assertIn('error="insufficient_scope"',r.headers["www-authenticate"])
    async def test_provider_metadata_only(self):
        seen=[]
        def handle(req):
            seen.append(str(req.url))
            self.assertNotIn("authorization",req.headers)
            return httpx.Response(200,json=metadata() if "oauth-authorization-server" in req.url.path else {"keys":[J]})
        r=await probe(S,transport=httpx.MockTransport(handle))
        self.assertEqual(r["status"],"metadata_only")
        self.assertFalse(r["live_login_verified"])
        self.assertTrue(r["pkce_s256_advertised"])
        self.assertEqual(r["usable_rs256_keys"],1)
        self.assertEqual(seen,[S.issuer+".well-known/oauth-authorization-server",S.jwks_uri])
    async def test_invalid_provider_profiles(self):
        for change in ({"issuer":"https://evil.example/"},{"jwks_uri":"https://evil.example/keys"},{"token_endpoint":"http://tenant.example.com/token"},{"code_challenge_methods_supported":["plain"]}):
            seen=[]
            def handle(req):
                seen.append(str(req.url));return httpx.Response(200,json=dict(metadata(),**change))
            with self.assertRaises(ValueError):await probe(S,transport=httpx.MockTransport(handle))
            self.assertEqual(len(seen),1)
    async def test_redirect_and_size_refused(self):
        for response in (httpx.Response(302,headers={"Location":"https://evil.example/"}),httpx.Response(200,content=b"x"*65537,headers={"Content-Type":"application/json"})):
            with self.assertRaises((ValueError,httpx.HTTPStatusError)):
                await probe(S,transport=httpx.MockTransport(lambda req:response))

if __name__=="__main__":unittest.main(verbosity=2)
