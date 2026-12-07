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
from qualify import check
from prepare import materialize
import hashlib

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
    def test_actual_tls_two_account_qualification(self):
        before=self.v.snapshot.read_bytes()
        self.start()
        try:
            result=check(self.http,S,token("a"),token("b"))
            self.assertTrue(result["checks_passed"])
            self.assertEqual(result["tools_per_account"],5)
            self.assertFalse(result["oauth_login_verified"])
            self.assertEqual(self.v.snapshot.read_bytes(),before)
        finally:self.stop()
    def test_refuses_same_or_wrong_accounts(self):
        self.start()
        try:
            with self.assertRaises(ValueError):check(self.http,S,token("a"),token("a"))
            with self.assertRaises(ValueError):check(self.http,S,token("b"),token("a"))
        finally:self.stop()
    def test_source_materialization_refuses_wrong_hash(self):
        dest=self.root/"source"
        with self.assertRaises(ValueError):materialize(dest,fetch=lambda _:b"bad")
        self.assertFalse(dest.exists())
        self.assertFalse(any(self.root.glob(".ctxvyr-source-*")))
if __name__=="__main__":unittest.main(verbosity=2)
