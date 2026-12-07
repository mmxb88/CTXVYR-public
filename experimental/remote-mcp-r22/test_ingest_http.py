import asyncio
import hashlib
from ingest import import_file,ingest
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
from aco.journal import Journal,digest
from external_oauth import Settings,Verifier
from anchored_vault import AnchoredVault
from bridge import build_app
from edge import Window,Edge

S=Settings("https://tenant.example.com/","https://ctxvyr.example.com/mcp/")
K=rsa.generate_private_key(public_exponent=65537,key_size=2048)
J=dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(K.public_key())),kid="one",alg="RS256",use="sig")
async def loader(_):return {"keys":[J]}
def token(user="a",client="approved",scope="ctxvyr:read"):
    now=int(time.time())
    return jwt.encode(dict(iss=S.issuer,aud=S.resource,sub=user,client_id=client,jti="test",scope=scope,iat=now,exp=now+120),K,algorithm="RS256",headers={"kid":"one","typ":"at+jwt"})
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
    def extra(self,account,name,events):
        with self.v.session(write=True) as cat:
            ident,path,_=cat.select(account,name)
            with Journal(path,ident) as j:j.commit("extra",events)
    def event(self,id,key,kind,value,**extra):
        return dict(id=id,key=key,kind=kind,version=1,at="2026-01-02T00:00:00.000000Z",source="synthetic-test",value=value,supersedes=None,expires=None,evidence=[])|extra
    def context(self,budget,user="a",project="work"):
        response=self.rpc("tools/call",{"name":"build_context","arguments":{"project":project,"budget_bytes":budget}},user=user)
        self.assertEqual(response.status_code,200)
        return response.json()["result"]
    def identity(self,user="a",scope="ctxvyr:read ctxvyr:ingest",client="approved"):
        async def obtain():
            return await Verifier(S,loader=loader).verify(token(user,client,scope))
        return asyncio.run(obtain())
    def manifest(self,events,checkpoint="import-1",expected_checkpoint="test-1",expected_cursor=1):
        with self.v.session() as cat:
            ident,_,_=cat.select(self.a,"work")
        return dict(schema="ctxvyr-ingest-v1",project_id=ident,expected_checkpoint=expected_checkpoint,expected_cursor=expected_cursor,checkpoint=checkpoint,events=events)
    def send(self,m,identity=None,digest_override=None):
        raw=json.dumps(m).encode()
        return ingest(self.v,identity or self.identity(),["approved"],"work",raw,digest_override or hashlib.sha256(raw).hexdigest())
    def proof(self):
        return self.event("p1","proof","evidence",{"content":"sample","sha256":digest("sample")})
    def task(self):
        return self.event("t1","task:a","decision",{"objective":"o1","critical_ids":["c1","o1"],"status":"complete","depends_on":[],"pins":{}},evidence=["p1"])
    def test_reviewed_file_persisted_and_read_over_tls(self):
        m=self.manifest([self.event("o1","goal","objective","Goal"),self.proof(),self.task()])
        raw=json.dumps(m).encode()
        with tempfile.TemporaryDirectory(dir=self.v.runtime) as d:
            p=Path(d)/"batch.json";p.write_bytes(raw);p.chmod(0o600)
            r=import_file(self.v,self.identity(),["approved"],"work",p,hashlib.sha256(raw).hexdigest())
        self.assertFalse(r["replayed"]);self.assertEqual(r["cursor"],4)
        before=self.v.snapshot.read_bytes();head=self.v.head()
        self.assertTrue(self.send(m)["replayed"])
        self.assertEqual(before,self.v.snapshot.read_bytes());self.assertEqual(head,self.v.head())
        self.v=AnchoredVault(self.v.directory,self.v.runtime,self.v.keys,self.v.anchor_dir,"first")
        self.start()
        try:
            tools=self.rpc("tools/list").json()["result"]["tools"]
            self.assertEqual(len(tools),11)
            self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))
            for user,count in (("a",1),("b",0)):
                r=self.rpc("tools/call",{"name":"project_progress","arguments":{"project":"work"}},user=user).json()["result"]
                self.assertFalse(r["isError"],r)
                rows=r["structuredContent"]["tasks"]
                self.assertEqual(len(rows),count)
                if count:self.assertEqual(rows[0]["effective"],"complete")
            self.assertEqual(before,self.v.snapshot.read_bytes())
        finally:self.stop()
    def test_scope_project_digest_and_stale_refusal(self):
        m=self.manifest([self.event("h1","claim","hypothesis","sample")])
        before=self.v.snapshot.read_bytes();head=self.v.head()
        for ident in (self.identity(scope="ctxvyr:read"),self.identity(user="b"),self.identity(client="unapproved")):
            with self.assertRaises(ValueError):self.send(m,ident)
        with self.assertRaises(ValueError):self.send(m,digest_override="0"*64)
        with self.assertRaises(ValueError):self.send(dict(m,expected_cursor=0))
        with self.assertRaises(ValueError):self.send(dict(m,expected_checkpoint="old"))
        self.assertEqual(before,self.v.snapshot.read_bytes());self.assertEqual(head,self.v.head())
        self.send(m);before=self.v.snapshot.read_bytes()
        with self.assertRaises(ValueError):self.send(dict(m,events=[self.event("h1","claim","hypothesis","changed")]))
        with self.assertRaises(ValueError):self.send(dict(m,checkpoint="import-2"))
        self.assertEqual(before,self.v.snapshot.read_bytes())
    def test_invalid_batch_rolls_back_entire_vault(self):
        before=self.v.snapshot.read_bytes();head=self.v.head()
        for events in ([self.event("h1","claim","hypothesis","sample"),self.event("f1","fact","fact","unsupported",evidence=["absent"])],
                       [self.event("o1","goal","objective","Goal"),self.event("t1","task:a","decision",{"objective":"o1","critical_ids":["c1","o1"],"status":"complete","depends_on":[],"pins":{}})]):
            with self.assertRaises(ValueError):self.send(self.manifest(events))
            self.assertEqual(before,self.v.snapshot.read_bytes());self.assertEqual(head,self.v.head())
        self.start()
        try:
            r=self.rpc("tools/call",{"name":"lookup","arguments":{"project":"work","keys":["claim"]}}).json()["result"]
            self.assertEqual(r["structuredContent"]["statuses"],[{"key":"claim","status":"missing"}])
        finally:self.stop()
if __name__=="__main__":unittest.main(verbosity=2)
