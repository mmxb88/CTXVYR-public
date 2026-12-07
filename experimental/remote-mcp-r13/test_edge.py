import asyncio
import datetime
import ipaddress
import json
import os
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import time
import unittest
import httpx
import jwt
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.x509.oid import NameOID
from aco.journal import Journal
from external_oauth import Settings,Verifier
from anchored_vault import AnchoredVault
from bridge import build_app
from edge import Window,Edge

S=Settings("https://tenant.example.com/","https://ctxvyr.example.com/mcp/")
K=rsa.generate_private_key(public_exponent=65537,key_size=2048)
J=dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(K.public_key())),kid="one",alg="RS256",use="sig")
async def loader(_):return {"keys":[J]}
def token(user="a",client="approved"):
    now=int(time.time())
    return jwt.encode(dict(iss=S.issuer,aud=S.resource,sub=user,client_id=client,jti="test",scope="ctxvyr:read",iat=now,exp=now+120),K,algorithm="RS256",headers={"kid":"one","typ":"at+jwt"})
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        dirs=[self.root/n for n in ("vault","key","anchor")]
        for d in dirs:d.mkdir(mode=0o700)
        self.v=AnchoredVault(dirs[0],Path(os.environ["CTXVYR_TEST_RUNTIME"]),dirs[1],dirs[2],"first")
        p=dirs[1]/"first.key";p.write_bytes(AESGCM.generate_key(bit_length=256));p.chmod(0o600)
        self.v.initialize()
        async def ids():
            v=Verifier(S,loader=loader)
            return [(await v.verify(token(u))).account for u in ("a","b")]
        self.a,self.b=asyncio.run(ids())
        with self.v.session(write=True) as cat:
            for account,value in ((self.a,"Quebec"),(self.b,"Tokyo")):
                cat.register(account);project=cat.create(account,"work")
                ident,path,_=cat.journal(project["id"])
                with Journal(path,ident) as j:
                    j.commit("test-1",[dict(id="c1",key="region",kind="constraint",version=1,at="2026-01-01T00:00:00.000000Z",source="synthetic-test",value=value,supersedes=None,expires=None,evidence=[])])
            cat.create(self.a,"private")
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"ctxvyr-test")])
        now=datetime.datetime.now(datetime.timezone.utc)
        cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1)).not_valid_after(now+datetime.timedelta(hours=1)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),critical=False).sign(key,hashes.SHA256()))
        self.cert=self.root/"cert.pem";self.cert.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        self.key=self.root/"tls.pem";self.key.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));self.key.chmod(0o600)
    def start(self,account_limit=30,global_limit=120):
        sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen(128)
        self.port=sock.getsockname()[1]
        app=build_app(Verifier(S,loader=loader),self.v,["approved"],https_edge=True,account_limit=account_limit,global_limit=global_limit)
        self.server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=self.port,ssl_certfile=str(self.cert),ssl_keyfile=str(self.key),proxy_headers=False,access_log=False,log_level="warning"))
        self.thread=threading.Thread(target=self.server.run,kwargs={"sockets":[sock]},daemon=True);self.thread.start()
        ctx=ssl.create_default_context(cafile=str(self.cert))
        self.http=httpx.Client(base_url=f"https://127.0.0.1:{self.port}",verify=ctx,trust_env=False,timeout=10,headers={"Host":"ctxvyr.example.com"})
        for _ in range(100):
            if self.server.started:return
            if not self.thread.is_alive():break
            time.sleep(.05)
        self.stop();raise RuntimeError("server not ready")
    def stop(self):
        self.http.close();self.server.should_exit=True;self.thread.join(10)
        self.assertFalse(self.thread.is_alive())
    def rpc(self,name,params=None,user="a",auth=True,extra=None):
        h={"Accept":"application/json, text/event-stream","MCP-Protocol-Version":"2025-11-25"}
        if auth:h["Authorization"]="Bearer "+token(user)
        h.update(extra or {})
        msg={"jsonrpc":"2.0","id":1,"method":name}
        if params is not None:msg["params"]=params
        return self.http.post("/mcp/",json=msg,headers=h)
    def test_tls_tools_and_revocation(self):
        before=self.v.snapshot.read_bytes();self.start()
        try:
            r=self.rpc("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"test","version":"1"}})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["result"]["protocolVersion"],"2025-11-25")
            self.assertEqual(r.headers["strict-transport-security"],"max-age=31536000")
            self.assertEqual(r.headers["cache-control"],"no-store")
            self.assertEqual(len(self.rpc("tools/list").json()["result"]["tools"]),5)
            for name in ("list_projects","describe","lookup","audit","inspect"):
                args={} if name=="list_projects" else {"project":"work"}
                if name=="lookup":args["keys"]=["region"]
                self.assertFalse(self.rpc("tools/call",{"name":name,"arguments":args}).json()["result"]["isError"])
            for user,value in (("a","Quebec"),("b","Tokyo")):
                r=self.rpc("tools/call",{"name":"lookup","arguments":{"project":"work","keys":["region"]}},user=user)
                self.assertEqual(r.json()["result"]["structuredContent"]["entries"][0]["value"],value)
            self.assertTrue(self.rpc("tools/call",{"name":"describe","arguments":{"project":"private"}},user="b").json()["result"]["isError"])
            self.assertEqual(before,self.v.snapshot.read_bytes())
            with self.v.session(write=True) as cat:cat.disable(self.a)
            self.assertEqual(self.rpc("tools/list").status_code,403)
            self.assertEqual(self.rpc("tools/list",user="b").status_code,200)
        finally:self.stop()
    def test_boundary_and_metadata(self):
        self.start()
        try:
            r=self.rpc("tools/list",auth=False)
            self.assertEqual(r.status_code,401);self.assertIn(S.metadata,r.headers["www-authenticate"])
            self.assertEqual(self.http.get("/.well-known/oauth-protected-resource/mcp/").json()["resource"],S.resource)
            self.assertEqual(self.rpc("tools/list",extra={"Host":"evil.example"}).status_code,421)
            self.assertEqual(self.rpc("tools/list",extra={"Origin":"https://evil.example"}).status_code,403)
            self.assertEqual(self.http.post("/mcp/?access_token=invalid").status_code,400)
            self.assertEqual(self.http.post("/mcp/",content=b"x"*16385).status_code,413)
            self.assertEqual(self.http.post("/mcp/",content=b"x",headers={"Content-Encoding":"gzip"}).status_code,415)
            self.assertEqual(self.http.get("/other").status_code,404)
            with self.assertRaises(httpx.ConnectError):
                with httpx.Client(trust_env=False,timeout=3) as untrusted:untrusted.get(f"https://127.0.0.1:{self.port}/mcp/")
        finally:self.stop()
    def test_rate_limits(self):
        self.start(account_limit=2,global_limit=5)
        try:
            self.assertEqual(self.rpc("tools/list").status_code,200)
            self.assertEqual(self.rpc("tools/list").status_code,200)
            self.assertEqual(self.rpc("tools/list").status_code,429)
            self.assertEqual(self.rpc("tools/list",user="b").status_code,200)
            self.assertEqual(self.rpc("tools/list",auth=False).status_code,401)
            self.assertEqual(self.rpc("tools/list",user="b").status_code,429)
        finally:self.stop()
    def test_window_bound_and_cleartext(self):
        now=[0.]
        w=Window(2,capacity=2,clock=lambda:now[0])
        self.assertTrue(w.allow("a"));self.assertTrue(w.allow("a"));self.assertFalse(w.allow("a"))
        self.assertTrue(w.allow("b"));self.assertFalse(w.allow("c"))
        now[0]=60.;self.assertTrue(w.allow("c"))
        async def run():
            async def forbidden(*_):raise AssertionError("reached app")
            out=[]
            async def send(msg):out.append(msg)
            await Edge(forbidden,"ctxvyr.example.com")({"type":"http","scheme":"http"},None,send)
            self.assertEqual(out[0]["status"],400)
            self.assertNotIn(b"strict-transport-security",dict(out[0]["headers"]))
        asyncio.run(run())
if __name__=="__main__":unittest.main(verbosity=2)
