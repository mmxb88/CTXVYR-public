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
from aco.journal import Journal,digest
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
    def task(self,id,key,status="pending",deps=(),pins=None,evidence=(),**extra):
        return self.event(id,key,"decision",{"objective":"o1","critical_ids":["c1","o1"],"status":status,"depends_on":sorted(deps),"pins":pins or {}},evidence=sorted(evidence),**extra)
    def proof(self,id="p1",**extra):
        return self.event(id,"proof","evidence",{"content":"sample","sha256":digest("sample")},**extra)
    def goal(self):
        return self.event("o1","goal","objective","Goal")
    def progress(self,user="a",project="work"):
        r=self.rpc("tools/call",{"name":"project_progress","arguments":{"project":project}},user=user)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()["result"]
    def rows(self,r):
        self.assertFalse(r["isError"],r)
        d=r["structuredContent"]
        self.assertFalse(d["action_authorized"])
        self.assertEqual(json.loads(r["content"][0]["text"]),d)
        return {t["key"]:t for t in d["tasks"]}
    def test_progress_dependencies_and_isolation(self):
        self.extra(self.a,"work",[self.goal(),self.proof(),self.task("a1","task:a","complete",evidence=["p1"]),self.task("b1","task:b",deps=["task:a"]),self.task("c2","task:c",deps=["task:missing"])])
        self.extra(self.b,"work",[self.goal(),self.task("z1","task:z")])
        before=self.v.snapshot.read_bytes();self.start()
        try:
            tools=self.rpc("tools/list").json()["result"]["tools"]
            self.assertEqual(len(tools),9)
            self.assertTrue(next(t for t in tools if t["name"]=="project_progress")["annotations"]["readOnlyHint"])
            a=self.rows(self.progress())
            self.assertEqual(a["task:a"]["effective"],"complete")
            self.assertTrue(a["task:b"]["ready_for_review"])
            self.assertEqual(a["task:c"]["effective"],"blocked")
            self.assertEqual(a["task:c"]["reasons"],["dependency_missing:task:missing"])
            self.assertEqual(set(self.rows(self.progress("b"))),{"task:z"})
            self.assertTrue(self.progress("b","private")["isError"])
            self.assertEqual(before,self.v.snapshot.read_bytes())
        finally:self.stop()
    def test_evidence_revision_invalidates_completed_chain(self):
        self.extra(self.a,"work",[self.goal(),self.proof(),self.task("a1","task:a","complete",evidence=["p1"]),self.task("b1","task:b","complete",deps=["task:a"],pins={"task:a":"a1"},evidence=["p1"])])
        self.start()
        try:
            self.assertEqual({r["effective"] for r in self.rows(self.progress()).values()},{"complete"})
            with self.v.session(write=True) as cat:
                ident,path,_=cat.select(self.a,"work")
                with Journal(path,ident) as j:j.commit("revision",[self.proof("p2",version=2,supersedes="p1")])
            before=self.v.snapshot.read_bytes()
            rows=self.rows(self.progress())
            self.assertEqual({r["declared"] for r in rows.values()},{"complete"})
            self.assertEqual({r["effective"] for r in rows.values()},{"review_required"})
            self.assertIn("evidence_unavailable",rows["task:a"]["reasons"])
            self.assertIn("dependency_incomplete:task:a",rows["task:b"]["reasons"])
            self.assertEqual(before,self.v.snapshot.read_bytes())
        finally:self.stop()
    def test_cyclic_graph_and_unproven_completion_refused(self):
        self.extra(self.a,"work",[self.goal(),self.task("a1","task:a",deps=["task:b"]),self.task("b1","task:b",deps=["task:a"])])
        self.extra(self.b,"work",[self.goal(),self.task("a1","task:a","complete")])
        before=self.v.snapshot.read_bytes();self.start()
        try:
            for user in ("a","b"):
                r=self.progress(user)
                self.assertTrue(r["isError"])
                self.assertNotIn("structuredContent",r)
            self.assertEqual(before,self.v.snapshot.read_bytes())
        finally:self.stop()
if __name__=="__main__":unittest.main(verbosity=2)
