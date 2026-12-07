import asyncio
import json
import time
import unittest
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from starlette.responses import JSONResponse
from external_oauth import Gate, Refused, Settings, Verifier, parse_keys

SETTINGS = Settings("https://tenant.example.com/", "https://ctxvyr.example.com/mcp/")
PRIVATE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER = rsa.generate_private_key(public_exponent=65537, key_size=2048)
JWK = dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(PRIVATE.public_key())), kid="k1", use="sig", alg="RS256")
async def loader(_):
    return {"keys": [JWK]}
def token(overrides=None, headers=None, key=PRIVATE):
    now = int(time.time())
    c = dict(iss=SETTINGS.issuer, aud=SETTINGS.resource, sub="auth0|user-a", client_id="assistant-client",
             jti="one", scope="ctxvyr:read", iat=now, exp=now+120)
    c.update(overrides or {})
    return jwt.encode(c, key, algorithm="RS256", headers=dict({"kid":"k1","typ":"at+jwt"}, **(headers or {})))

class Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.v = Verifier(SETTINGS, loader=loader)
    async def test_valid_and_stable_identity(self):
        a = await self.v.verify(token())
        b = await self.v.verify(token({"client_id":"other-assistant", "jti":"two"}))
        c = await self.v.verify(token({"sub":"auth0|user-b"}))
        self.assertEqual(a.account,b.account)
        self.assertNotEqual(a.account,c.account)
    async def test_wrong_issuer_audience_scope(self):
        for claims in ({"iss":"https://evil.example/"},{"aud":"https://other.example/mcp/"},{"scope":"ctxvyr:write"}):
            with self.subTest(claims=claims), self.assertRaises(Refused):
                await self.v.verify(token(claims))
    async def test_expired_future_long_lived(self):
        now = int(time.time())
        for claims in ({"iat":now-120,"exp":now-60},{"iat":now+60,"exp":now+120},{"exp":now+901}):
            with self.subTest(claims=claims), self.assertRaises(Refused):
                await self.v.verify(token(claims))
    async def test_signature_type_header(self):
        for t in (token(key=OTHER),token(headers={"typ":"JWT"}),token(headers={"jku":"https://evil.example/keys"}),token(headers={"kid":"unknown"})):
            with self.assertRaises(Refused):
                await self.v.verify(t)
    async def test_machine_tokens_refused(self):
        for c in ({"sub":"assistant-client"},{"sub":"abc@clients"},{"gty":"client-credentials"}):
            with self.assertRaises(Refused):
                await self.v.verify(token(c))
    async def test_duplicate_jwk(self):
        with self.assertRaises(ValueError):
            parse_keys({"keys":[JWK,JWK]})
    async def test_no_stale_keys_when_refresh_fails(self):
        await self.v.verify(token())
        self.v.until = self.v.next_fetch = 0
        async def broken(_):
            raise OSError("offline")
        self.v.loader = broken
        with self.assertRaises(Refused):
            await self.v.verify(token())
        self.assertEqual(self.v.keys,{})
    async def test_metadata_and_http_gate(self):
        async def app(scope,receive,send):
            await JSONResponse({"account":scope["state"]["ctxvyr_identity"].account})(scope,receive,send)
        async with AsyncClient(transport=ASGITransport(app=Gate(app,self.v)),base_url="https://ctxvyr.example.com") as client:
            response = await client.post("/mcp/")
            self.assertEqual(response.status_code,401)
            self.assertIn(SETTINGS.metadata,response.headers["www-authenticate"])
            response = await client.post("/mcp/",headers=[("authorization","Bearer "+token()),("authorization","Bearer "+token())])
            self.assertEqual(response.status_code,401)
            response = await client.post("/mcp/",headers={"Authorization":"Bearer "+token()})
            self.assertEqual(response.status_code,200)
            self.assertEqual(len(response.json()["account"]),64)
        self.assertEqual(SETTINGS.document()["resource"],SETTINGS.resource)
    async def test_configuration_refuses_unsafe_urls(self):
        for issuer in ("http://tenant.example.com/","https://user@tenant.example.com/","https://tenant.example.com/?x=1"):
            with self.assertRaises(ValueError):
                Settings(issuer, SETTINGS.resource)
if __name__ == "__main__":
    unittest.main(verbosity=2)
