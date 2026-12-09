import time
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from external_oauth import Refused, Settings, Verifier
from provider_probe import assess

ISS = "https://issuer.example.invalid/realms/ctxvyr"
API = "https://mcp.example.invalid/mcp/"
JWKS = ISS + "/protocol/openid-connect/certs"
INTROSPECT = ISS + "/protocol/openid-connect/token/introspect"
S = Settings(ISS, API, JWKS, "oidc", INTROSPECT, "r50-verifier", Path("/var/lib/ctxvyr/secret"))
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC = jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key(), as_dict=True) | {"kid": "r50", "alg": "RS256", "use": "sig"}

class ProviderR50(IsolatedAsyncioTestCase):
    def good_doc(self):
        return {"issuer":ISS, "jwks_uri":JWKS, "introspection_endpoint":INTROSPECT,
                "authorization_endpoint":ISS+"/auth","token_endpoint":ISS+"/token",
                "response_types_supported":["code"],"code_challenge_methods_supported":["S256"]}

    def test_discovery_and_metadata(self):
        self.assertEqual(S.discovery_uri, ISS + "/.well-known/openid-configuration")
        self.assertEqual(Settings(ISS, API, JWKS).discovery_uri,
                         "https://issuer.example.invalid/.well-known/oauth-authorization-server/realms/ctxvyr")
        old = Settings("https://issuer.example.invalid/", API)
        self.assertEqual(old.jwks_uri,"https://issuer.example.invalid/.well-known/jwks.json")
        self.assertTrue(assess(S,self.good_doc())["issuer_verified"])
        for field, value in (("issuer",ISS+"/"),("jwks_uri",ISS+"/other"),("introspection_endpoint",ISS+"/other"),
                             ("token_endpoint","https://other.example.invalid/token"),("code_challenge_methods_supported",["plain"])):
            with self.subTest(field=field),self.assertRaises(ValueError):
                assess(S,self.good_doc()|{field:value})

    def test_endpoint_pin_is_mandatory_and_canonical(self):
        for params in [(ISS,API),(ISS,API,"https://other.example.invalid/jwks"),
                       (ISS,API,JWKS+"?x=1"),(ISS+"/../bad",API,JWKS),(ISS,API,JWKS,"oidc",INTROSPECT)]:
            with self.subTest(params=params),self.assertRaises(ValueError):
                Settings(*params)

    async def asyncSetUp(self):
        self.calls=0
        self.state=True
        async def check(settings,token,claims):
            self.calls+=1
            if self.state is None:
                raise OSError("unavailable")
            return self.state
        async def loader(settings):
            return {"keys":[PUBLIC]}
        self.verifier=Verifier(S,loader=loader,active_check=check)

    def token(self, *, typ="at+jwt", **extra):
        now=int(time.time())
        result={"iss":ISS, "aud":API,"sub":"alpha","client_id":"r50-mcp","iat":now,
                "exp":now+60,"scope":"ctxvyr:read","jti":"synthetic-only"} | extra
        if result["client_id"] is None:
            del result["client_id"]
        return jwt.encode(result,KEY,algorithm="RS256",headers={"typ":typ,"kid":"r50"})

    async def test_local_claims_gate_before_introspection(self):
        for args in [{"iss":ISS+"/"},{"aud":"https://other.example.invalid/mcp/"},{"typ":"JWT"},
                     {"scope":"unrelated"},{"client_id":None},{"exp":int(time.time())-30}]:
            with self.subTest(args=args),self.assertRaises(Refused):
                await self.verifier.verify(self.token(**args))
        self.assertEqual(self.calls,0)
        a=await self.verifier.verify(self.token())
        b=await self.verifier.verify(self.token(sub="beta"))
        self.assertNotEqual(a.account,b.account)
        self.assertEqual(a.client_id,"r50-mcp")

    async def test_activity_rechecked_and_unavailable_fails_closed(self):
        token=self.token()
        await self.verifier.verify(token)
        self.state=False
        with self.assertRaises(Refused):
            await self.verifier.verify(token)
        self.state=None
        with self.assertRaises(Refused):
            await self.verifier.verify(token)
        self.assertEqual(self.calls,3)
