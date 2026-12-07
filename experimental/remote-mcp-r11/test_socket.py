"""Actual TCP HTTP tests; signed synthetic JWTs, injected JWKS only in the test."""
import asyncio
import json
import os
from pathlib import Path
import socket
import tempfile
import threading
import time
import unittest
import httpx
import jwt
import uvicorn
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from aco.journal import Journal
from external_oauth import Settings, Verifier
from vault import Vault
from bridge import build_app
from staging import admit, load

S=Settings("https://tenant.example.com/","https://ctxvyr.example.com/mcp/")
K=rsa.generate_private_key(public_exponent=65537,key_size=2048)
J=dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(K.public_key())),kid="one",alg="RS256",use="sig")
async def loader(_): return {"keys":[J]}
def token(user="a",client="approved",aud=None):
    now=int(time.time())
    return jwt.encode(dict(iss=S.issuer,aud=aud or S.resource,sub=user,client_id=client,jti="test",scope="ctxvyr:read",iat=now,exp=now+120),K,algorithm="RS256",headers={"kid":"one","typ":"at+jwt"})

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.runtime=Path(os.environ["CTXVYR_TEST_RUNTIME"])
        self.vdir=self.root/"vault"; self.vdir.mkdir(mode=0o700)
        self.kdir=self.root/"keys"; self.kdir.mkdir(mode=0o700)
        self.key=self.kdir/"key"; self.key.write_bytes(AESGCM.generate_key(bit_length=256)); self.key.chmod(0o600)
        self.vault=Vault(self.vdir,self.runtime,self.key); self.vault.initialize()
        async def identities():
            v=Verifier(S,loader=loader)
            return await v.verify(token()),await v.verify(token("b"))
        a,b=asyncio.run(identities())
        self.a=a.account; self.b=b.account
        for identity,value in ((a,"Quebec"),(b,"Tokyo")):
            admit(self.vault,identity,["approved"],"work")
            with self.vault.session(write=True) as cat:
                ident,path,_=cat.select(identity.account,"work")
                with Journal(path,ident) as j:
                    j.commit("test-1",[dict(id="c1",key="region",kind="constraint",version=1,at="2026-01-01T00:00:00.000000Z",source="synthetic-test",value=value,supersedes=None,expires=None,evidence=[])])
        with self.vault.session(write=True) as cat:cat.create(self.a,"research")
    def start(self):
        sock=socket.socket(); sock.bind(("127.0.0.1",0)); sock.listen(128)
        port=sock.getsockname()[1]
        self.server=uvicorn.Server(uvicorn.Config(build_app(Verifier(S,loader=loader),self.vault,["approved"],loopback=True),host="127.0.0.1",port=port,access_log=False,log_level="warning",proxy_headers=False))
        self.thread=threading.Thread(target=self.server.run,kwargs={"sockets":[sock]},daemon=True)
        self.thread.start()
        self.http=httpx.Client(base_url=f"http://127.0.0.1:{port}",trust_env=False,timeout=15)
        for _ in range(100):
            if self.server.started:return
            if not self.thread.is_alive():break
            time.sleep(.05)
        self.stop()
        raise RuntimeError("server start failed")
    def stop(self):
        self.http.close()
        self.server.should_exit=True
        self.thread.join(10)
        self.assertFalse(self.thread.is_alive(),"server did not stop")
    def rpc(self,method,params=None,user="a",client="approved",auth=True,extra=None,aud=None):
        h={"Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-11-25"}
        if auth:h["Authorization"]="Bearer "+token(user,client,aud)
        h.update(extra or {})
        b={"jsonrpc":"2.0","id":1,"method":method}
        if params is not None:b["params"]=params
        return self.http.post("/mcp/",json=b,headers=h)
    def call(self,name,args,user="a"):
        r=self.rpc("tools/call",{"name":name,"arguments":args},user)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()["result"]
    def test_tcp_tools_and_restart(self):
        before=self.vault.snapshot.read_bytes()
        self.start()
        try:
            r=self.rpc("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"test","version":"1"}})
            self.assertEqual(r.json()["result"]["protocolVersion"],"2025-11-25")
            tools=self.rpc("tools/list").json()["result"]["tools"]
            self.assertEqual(len(tools),5)
            for name in ("list_projects","describe","lookup","audit","inspect"):
                args={} if name=="list_projects" else {"project":"work"}
                if name=="lookup":args["keys"]=["region"]
                self.assertFalse(self.call(name,args)["isError"])
            for user,value in (("a","Quebec"),("b","Tokyo")):
                self.assertEqual(self.call("lookup",{"project":"work","keys":["region"]},user)["structuredContent"]["entries"][0]["value"],value)
            self.assertTrue(self.call("lookup",{"project":"research","keys":["region"]},"b")["isError"])
        finally:self.stop()
        self.assertEqual(before,self.vault.snapshot.read_bytes())
        self.vault=Vault(self.vdir,self.runtime,self.key)
        self.start()
        try:self.assertEqual(self.call("lookup",{"project":"work","keys":["region"]})["structuredContent"]["entries"][0]["value"],"Quebec")
        finally:self.stop()
        self.assertEqual(list(self.runtime.iterdir()),[])
    def test_tcp_auth_and_revocation(self):
        self.start()
        try:
            r=self.rpc("tools/list",auth=False)
            self.assertEqual(r.status_code,401)
            self.assertIn(S.metadata,r.headers["www-authenticate"])
            self.assertEqual(self.rpc("tools/list",aud="https://wrong.example/").status_code,401)
            self.assertEqual(self.rpc("tools/list",client="unknown").status_code,403)
            self.assertEqual(self.rpc("tools/list",extra={"Origin":"https://evil.example"}).status_code,403)
            with self.vault.session(write=True) as cat:cat.disable(self.a)
            self.assertEqual(self.rpc("tools/list").status_code,403)
            self.assertEqual(self.rpc("tools/list",user="b").status_code,200)
        finally:self.stop()
    def test_operator_config(self):
        config=self.root/"config.json"
        data=dict(issuer=S.issuer,resource=S.resource,vault=str(self.vdir),runtime=str(self.runtime),key_file=str(self.key),approved_clients=["approved"])
        config.write_text(json.dumps(data));config.chmod(0o600)
        self.assertEqual(load(config)[0],S)
        config.chmod(0o644)
        with self.assertRaises(ValueError):load(config)
        config.chmod(0o600);data["approved_clients"]=[]
        config.write_text(json.dumps(data))
        with self.assertRaises(ValueError):load(config)

if __name__=="__main__":unittest.main(verbosity=2)
