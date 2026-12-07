import hashlib
import json
import socket
import ssl
import threading
import time
import unittest
import httpx
import jwt
import uvicorn
from test_proposal_http import Tests as Fixture,S,K,loader,token
from approval import ApprovalSettings,build_approval,SCOPE
A=ApprovalSettings(S.issuer,"https://approve.example.com/approval/")
def signed(user="a",client="review-ui",scope=SCOPE,aud=A.resource):
    now=int(time.time())
    return jwt.encode(dict(iss=S.issuer,aud=aud,sub=user,client_id=client,jti="approval-test",scope=scope,iat=now,exp=now+120),K,algorithm="RS256",headers={"kid":"one","typ":"at+jwt"})

# Reuse fixture helpers without rerunning inherited proposal tests in this class.
class ApprovalTests(unittest.TestCase):
    setUp=Fixture.setUp
    stop=Fixture.stop
    event=Fixture.event
    manifest=Fixture.manifest
    proof=Fixture.proof
    task=Fixture.task
    def start(self):
        sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen(128)
        self.port=sock.getsockname()[1]
        app=build_approval(S,A,self.v,["approved"],["review-ui"],loader=loader)
        self.server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=self.port,ssl_certfile=str(self.cert),ssl_keyfile=str(self.key),proxy_headers=False,access_log=False,log_level="warning"))
        self.thread=threading.Thread(target=self.server.run,kwargs={"sockets":[sock]},daemon=True);self.thread.start()
        self.http=httpx.Client(base_url=f"https://127.0.0.1:{self.port}",verify=ssl.create_default_context(cafile=str(self.cert)),trust_env=False,timeout=10,headers={"Host":"approve.example.com"})
        for _ in range(100):
            if self.server.started:return
            if not self.thread.is_alive():break
            time.sleep(.05)
        self.stop();raise RuntimeError("server not ready")
    def body(self,m):
        raw=json.dumps(m);h=hashlib.sha256(raw.encode()).hexdigest()
        return dict(project="work",manifest_json=raw,sha256=h,confirm="APPROVE "+h)
    def post(self,b,auth=None,headers=None):
        return self.http.post("/approval/",json=b,headers={"Authorization":"Bearer "+(auth or signed())}|(headers or {}))
    def test_approval_commit_and_replay(self):
        m=self.manifest([self.event("o1","goal","objective","Goal"),self.proof(),self.task()])
        b=self.body(m)
        before=self.v.head();self.start()
        try:
            r=self.post(b);self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json(),dict(project=m["project_id"],checkpoint="import-1",cursor=4,approved_sha256=b["sha256"],persisted=True,action_authorized=False))
            self.assertEqual(self.v.head()["generation"],before["generation"]+1)
            self.assertEqual(r.headers["cache-control"],"no-store")
            after=self.v.snapshot.read_bytes();head=self.v.head()
            self.assertEqual(self.post(b).status_code,409)
            self.assertEqual(self.v.snapshot.read_bytes(),after);self.assertEqual(self.v.head(),head)
        finally:self.stop()
        Fixture.start(self)
        try:
            for user,count in (("a",1),("b",0)):
                r=Fixture.rpc(self,"tools/call",{"name":"project_progress","arguments":{"project":"work"}},user=user).json()["result"]
                self.assertFalse(r["isError"],r)
                self.assertEqual(len(r["structuredContent"]["tasks"]),count)
            tools=Fixture.rpc(self,"tools/list").json()["result"]["tools"]
            self.assertEqual(len(tools),12);self.assertNotIn("approve",[t["name"] for t in tools])
        finally:self.stop()
    def test_credentials_and_boundary(self):
        b=self.body(self.manifest([self.event("h1","claim","hypothesis","sample")]))
        before=self.v.snapshot.read_bytes();head=self.v.head()
        self.start()
        try:
            for auth,status in [(token("a",scope="ctxvyr:read ctxvyr:propose"),401),(signed(aud=[A.resource,S.resource]),401),(signed(scope="ctxvyr:read"),403),(signed(client="approved"),403),(signed(scope=SCOPE+" ctxvyr:propose"),403),(signed(user="b"),409)]:
                self.assertEqual(self.post(b,auth).status_code,status)
            self.assertEqual(self.post(b,headers={"Origin":"https://attacker.example.com"}).status_code,403)
            self.assertEqual(self.http.post("/mcp/",json=b).status_code,404)
            self.assertEqual(self.http.get("/approval/").status_code,405)
            self.assertEqual(self.v.snapshot.read_bytes(),before);self.assertEqual(self.v.head(),head)
        finally:self.stop()
        with self.assertRaises(ValueError):build_approval(S,A,self.v,["approved"],["approved"],loader=loader)
        with self.assertRaises(ValueError):build_approval(S,ApprovalSettings(S.issuer,"https://ctxvyr.example.com/approval/"),self.v,["approved"],["review-ui"],loader=loader)
    def test_digest_confirmation_and_atomic_refusal(self):
        m=self.manifest([self.event("h1","claim","hypothesis","sample")])
        b=self.body(m)
        before=self.v.snapshot.read_bytes();head=self.v.head()
        self.start()
        try:
            for bad in [dict(b,confirm="APPROVE"),dict(b,manifest_json=b["manifest_json"]+" "),self.body(dict(m,expected_cursor=0)),self.body(dict(m,events=[self.event("h1","claim","hypothesis","sample"),self.event("f1","fact","fact","false",evidence=["absent"])]))]:
                self.assertEqual(self.post(bad).status_code,409)
                self.assertEqual(self.v.snapshot.read_bytes(),before);self.assertEqual(self.v.head(),head)
            self.assertEqual(self.post(b).status_code,200)
            self.assertEqual(self.post(self.body(dict(m,checkpoint="second"))).status_code,409)
        finally:self.stop()
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="ApprovalTests")
