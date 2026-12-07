import asyncio
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from aco.journal import Journal
from external_oauth import Settings, Verifier
from journal_catalog import JournalCatalog
from bridge import build_app
from catalog import Refused
from tool_contract import definitions

S=Settings("https://tenant.example.com/","https://ctxvyr.example.com/mcp/")
K=rsa.generate_private_key(public_exponent=65537,key_size=2048)
J=dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(K.public_key())),kid="one",alg="RS256",use="sig")
async def loader(_): return {"keys":[J]}
def token(user="a",client="approved"):
    now=int(time.time())
    return jwt.encode(dict(iss=S.issuer,aud=S.resource,sub=user,client_id=client,jti="test",scope="ctxvyr:read",iat=now,exp=now+120),K,algorithm="RS256",headers={"kid":"one","typ":"at+jwt"})

class Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/"private"
        self.old_umask=os.umask(0o077)
        self.cat=JournalCatalog.initialize(self.root)
        self.v=Verifier(S,loader=loader)
        self.a=(await self.v.verify(token())).account
        self.b=(await self.v.verify(token("b"))).account
        self.cat.register(self.a); self.cat.register(self.b)
        for owner,name,region in ((self.a,"work","Quebec"),(self.b,"work","Tokyo"),(self.a,"research","Paris")):
            project=self.cat.create(owner,name)
            ident,path,_=self.cat.journal(project["id"])
            with Journal(path,ident) as j:
                j.commit("test-1",[dict(id="c1",key="region",kind="constraint",version=1,at="2026-01-01T00:00:00.000000Z",source="synthetic-test",value=region,supersedes=None,expires=None,evidence=[])])
        self.app=build_app(self.v,self.cat,["approved","second"])
        self.started=asyncio.Event(); self.stop=asyncio.Event()
        async def lifecycle():
            async with self.app.router.lifespan_context(self.app):
                self.started.set()
                await self.stop.wait()
        self.life=asyncio.create_task(lifecycle())
        await asyncio.wait_for(self.started.wait(),5)
        self.c=AsyncClient(transport=ASGITransport(app=self.app),base_url="https://ctxvyr.example.com")
    async def asyncTearDown(self):
        await self.c.aclose()
        self.stop.set()
        await asyncio.wait_for(self.life,5)
        os.umask(self.old_umask)
        self.tmp.cleanup()
    async def rpc(self,method,params=None,user="a",client="approved",auth=True,extra=None):
        h={"Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-11-25"}
        if auth:h["Authorization"]="Bearer "+token(user,client)
        h.update(extra or {})
        body={"jsonrpc":"2.0","id":1,"method":method}
        if params is not None:body["params"]=params
        return await self.c.post("/mcp/",json=body,headers=h)
    async def call(self,name,args,user="a",client="approved"):
        r=await self.rpc("tools/call",{"name":name,"arguments":args},user,client)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()["result"]
    async def test_initialize_and_contract(self):
        r=await self.rpc("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"test","version":"1"}})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()["result"]["protocolVersion"],"2025-11-25")
        r=await self.rpc("tools/list")
        tools=r.json()["result"]["tools"]
        self.assertEqual({t["name"] for t in tools},{"list_projects","lookup","describe","audit","inspect"})
        for t in tools:
            self.assertIn("Example arguments:",t["description"])
            self.assertTrue(t["annotations"]["readOnlyHint"])
            self.assertFalse(t["annotations"]["destructiveHint"])
            for p in t["inputSchema"]["properties"].values():self.assertTrue(p["description"])
    async def test_real_engine_and_isolation(self):
        for user,expected in (("a","Quebec"),("b","Tokyo")):
            result=await self.call("lookup",{"project":"work","keys":["region"]},user)
            self.assertFalse(result["isError"],result)
            self.assertEqual(json.loads(result["content"][0]["text"])["entries"][0]["value"],expected)
        for name in ("describe","audit","inspect"):
            self.assertFalse((await self.call(name,{"project":"work"}))["isError"])
        self.assertTrue((await self.call("lookup",{"project":"research","keys":["region"]},"b"))["isError"])
        self.assertTrue((await self.call("lookup",{"project":"../work","keys":["region"]}))["isError"])
    async def test_revocation_and_second_client(self):
        result=await self.call("list_projects",{},client="second")
        self.assertEqual(json.loads(result["content"][0]["text"])["projects"],["research","work"])
        self.cat.disable(self.a)
        self.assertEqual((await self.rpc("tools/list")).status_code,403)
        self.assertEqual((await self.rpc("tools/list",user="b")).status_code,200)
    async def test_metadata_and_auth(self):
        r=await self.rpc("tools/list",auth=False)
        self.assertEqual(r.status_code,401)
        self.assertIn(S.metadata,r.headers["www-authenticate"])
        m=await self.c.get("/.well-known/oauth-protected-resource/mcp/")
        self.assertEqual(m.json()["resource"],S.resource)
        self.assertEqual((await self.rpc("tools/list",client="unknown")).status_code,403)
        self.assertEqual((await self.rpc("tools/list",extra={"Origin":"https://evil.example"})).status_code,403)
    async def test_catalog_lifecycle(self):
        old=self.cat.create(self.a,"empty")
        self.cat.change(self.a,"empty",1,"renamed")
        self.assertEqual(self.cat.select(self.a,"renamed")[0],old["id"])
        reopened=JournalCatalog(self.root)
        self.assertEqual(reopened.select(self.a,"renamed")[0],old["id"])
        reopened.change(self.a,"renamed",2)
        with self.assertRaises(Refused):reopened.select(self.a,"renamed")

if __name__=="__main__":unittest.main(verbosity=2)
