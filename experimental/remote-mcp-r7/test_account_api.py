import asyncio
import json
from pathlib import Path
import tempfile
import time
import unittest
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import AsyncClient, ASGITransport
from external_oauth import Settings, Verifier
from catalog import Catalog, Refused
from account_api import build_app

S=Settings("https://tenant.example.com/","https://ctxvyr.example.com/mcp/")
K=rsa.generate_private_key(public_exponent=65537,key_size=2048)
J=dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(K.public_key())),kid="one",alg="RS256",use="sig")
async def loader(_): return {"keys":[J]}
def token(user="user-a",client="approved",scope="ctxvyr:read ctxvyr:manage"):
    now=int(time.time())
    return jwt.encode(dict(iss=S.issuer,aud=S.resource,sub=user,client_id=client,jti="test",scope=scope,iat=now,exp=now+120),K,algorithm="RS256",headers={"kid":"one","typ":"at+jwt"})

class Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/"private"
        self.cat=Catalog.initialize(self.root)
        self.v=Verifier(S,loader=loader)
        self.c=AsyncClient(transport=ASGITransport(app=build_app(self.v,self.cat,["approved","second"])),base_url="https://ctxvyr.example.com")
    async def asyncTearDown(self):
        await self.c.aclose()
        self.tmp.cleanup()
    async def req(self,method,path,data=None,user="user-a",client="approved",scope="ctxvyr:read ctxvyr:manage",auth=True):
        kw={"headers":{"Authorization":"Bearer "+token(user,client,scope)} if auth else {}}
        if data is not None: kw["json"]=data
        return await self.c.request(method,"/v1/"+path,**kw)
    async def register(self,user="user-a"):
        self.assertEqual((await self.req("POST","account",{},user=user)).status_code,201)
    async def create(self,name="work",user="user-a"):
        r=await self.req("POST","projects",{"slug":name},user=user)
        self.assertEqual(r.status_code,201)
        return r.json()
    async def test_registration_requires_verified_approved_manage_token(self):
        self.assertEqual((await self.req("POST","account",{},auth=False)).status_code,401)
        self.assertEqual((await self.req("POST","account",{},client="unknown")).status_code,403)
        self.assertEqual((await self.req("POST","account",{},scope="ctxvyr:read")).status_code,403)
        self.assertEqual((await self.req("GET","projects")).status_code,404)
        await self.register()
        await self.register()
    async def test_cross_user_isolation(self):
        await self.register(); await self.register("user-b")
        a=await self.create(); b=await self.create(user="user-b")
        self.assertNotEqual(a["id"],b["id"])
        await self.create("secret")
        self.assertEqual((await self.req("PATCH","projects/secret",{"slug":"stolen","version":1},user="user-b")).status_code,404)
        self.assertEqual((await self.req("DELETE","projects/secret",{"version":1},user="user-b")).status_code,404)
        self.assertEqual((await self.req("GET","projects",user="user-b")).json()["projects"],[b])
    async def test_shared_identity_across_approved_clients(self):
        await self.register(); a=await self.create()
        self.assertEqual((await self.req("GET","projects",client="second",scope="ctxvyr:read")).json()["projects"],[a])
        self.assertEqual((await self.req("POST","projects",{"slug":"new"},scope="ctxvyr:read")).status_code,403)
    async def test_revision_and_tombstone(self):
        await self.register(); a=await self.create()
        r=await self.req("PATCH","projects/work",{"slug":"research","version":1})
        self.assertEqual(r.json(),dict(id=a["id"],slug="research",version=2))
        self.assertEqual((await self.req("DELETE","projects/research",{"version":1})).status_code,409)
        self.assertEqual((await self.req("DELETE","projects/research",{"version":2})).status_code,200)
        self.assertEqual((await self.req("GET","projects")).json(),{"projects":[]})
        self.assertEqual((await self.req("POST","projects",{"slug":"research"})).status_code,409)
    async def test_revocation_with_existing_token_and_reopen(self):
        await self.register(); await self.create()
        identity=await self.v.verify(token())
        self.cat.disable(identity.account)
        self.assertEqual((await self.req("GET","projects")).status_code,404)
        self.assertEqual((await self.req("POST","account",{})).status_code,404)
        reopened=Catalog(self.root)
        with self.assertRaises(Refused):
            reopened.list(identity.account)
    async def test_persistence_reopen(self):
        await self.register(); a=await self.create()
        identity=await self.v.verify(token())
        self.assertEqual(Catalog(self.root).list(identity.account),[a])
    async def test_input_and_permission_rejection(self):
        await self.register()
        for bad in ("../x","A","a"*33,"a/b"):
            self.assertEqual((await self.req("POST","projects",{"slug":bad})).status_code,400)
        self.assertEqual((await self.req("POST","projects",{"slug":"ok","owner":"other"})).status_code,400)
        self.assertEqual((await self.c.post("/v1/projects",headers={"Authorization":"Bearer "+token(),"Content-Type":"application/json"},content='{"slug":"a","slug":"b"}')).status_code,400)
        self.root.chmod(0o755)
        self.assertEqual((await self.req("GET","projects")).status_code,400)
        self.root.chmod(0o700)
    async def test_reserved_slug_and_null_rename(self):
        await self.register(); a=await self.create("projects")
        self.assertEqual((await self.req("PATCH","projects/projects",{"slug":None,"version":1})).status_code,400)
        self.assertEqual((await self.req("GET","projects")).json()["projects"],[a])
        self.assertEqual((await self.req("PATCH","projects/projects",{"slug":"account","version":1})).status_code,200)
        self.assertEqual((await self.req("DELETE","projects/account",{"version":2})).status_code,200)
    async def test_conflicts(self):
        await self.register(); await self.create("a"); await self.create("b")
        self.assertEqual((await self.req("PATCH","projects/a",{"slug":"b","version":1})).status_code,409)
        self.assertEqual((await self.req("PATCH","projects/a",{"slug":"c","version":True})).status_code,400)
        responses=await asyncio.gather(*(self.req("POST","projects",{"slug":"race"}) for _ in range(2)))
        self.assertEqual(sorted(r.status_code for r in responses),[201,409])
if __name__=="__main__": unittest.main(verbosity=2)
