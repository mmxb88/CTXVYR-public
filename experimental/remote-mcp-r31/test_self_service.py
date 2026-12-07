import unittest
import hashlib
from test_browser_oauth import BrowserTests as Fixture,ORIGIN
from test_proposal_http import Tests as MCP
from catalog import Refused
from self_service import create_owned
from external_oauth import Identity

class EnrollmentTests(unittest.TestCase):
    setUp=Fixture.setUp
    stop=Fixture.stop
    login=Fixture.login
    callback=Fixture.callback
    session=Fixture.session
    # Use the actual HTTPS fixture with an independently authenticated new owner.
    def start(self,enabled=True,user="new-user"):
        from test_browser_oauth import CONFIG,A,S,signed,loader,challenge
        import socket,ssl,threading,time,httpx,uvicorn
        from urllib.parse import parse_qs
        from approval import build_approval
        self.expected=None
        def exchange(req):
            form={k:v[0] for k,v in parse_qs(req.content.decode()).items()}
            assert challenge(form["code_verifier"])==self.expected
            return httpx.Response(200,json={"access_token":signed(user=user),"token_type":"Bearer","expires_in":120})
        sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen(128)
        self.port=sock.getsockname()[1]
        app=build_approval(S,A,self.v,["approved"],["review-ui"],loader=loader,browser=CONFIG,oauth_transport=httpx.MockTransport(exchange),self_service=enabled)
        self.server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=self.port,ssl_certfile=str(self.cert),ssl_keyfile=str(self.key),proxy_headers=False,access_log=False,log_level="warning"))
        self.thread=threading.Thread(target=self.server.run,kwargs={"sockets":[sock]},daemon=True);self.thread.start()
        self.http=httpx.Client(base_url=f"https://127.0.0.1:{self.port}",verify=ssl.create_default_context(cafile=str(self.cert)),trust_env=False,timeout=10,headers={"Host":"approve.example.com"},follow_redirects=False)
        for _ in range(100):
            if self.server.started:return
            if not self.thread.is_alive():break
            time.sleep(.05)
        self.stop();raise RuntimeError("server not ready")
    def request(self,body,csrf,origin=ORIGIN):
        return self.http.post("/review/projects",json=body,headers={"Origin":origin,"X-CTXVYR-CSRF":csrf})
    def test_enrollment_and_isolation(self):
        before=self.v.head();self.start()
        try:
            self.callback(self.login());csrf=self.session()["csrf"]
            r=self.request({},csrf);self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json(),{"registered":False,"projects":[]})
            self.assertEqual(self.v.head(),before)
            b={"project":"work","confirm":"CREATE work"}
            for body,key,origin in [(b,"bad",ORIGIN),(b,csrf,"https://evil.example.com"),({"project":"work","confirm":"wrong"},csrf,ORIGIN),({"project":"../x","confirm":"CREATE ../x"},csrf,ORIGIN)]:
                self.assertIn(self.request(body,key,origin).status_code,(403,409))
                self.assertEqual(self.v.head(),before)
            r=self.request(b,csrf);self.assertEqual(r.status_code,200,r.text);d=r.json()
            self.assertTrue(d["created"]);self.assertFalse(d["action_authorized"])
            self.assertEqual(self.v.head()["generation"],before["generation"]+1)
            after=self.v.head()
            r=self.request(b,csrf);self.assertEqual(r.status_code,200,r.text)
            self.assertFalse(r.json()["created"]);self.assertEqual(r.json()["project"],d["project"])
            self.assertEqual(self.v.head(),after)
            self.assertEqual(self.request({},csrf).json(),{"registered":True,"projects":[d["project"]]})
        finally:self.stop()
        MCP.start(self)
        try:
            for user in ("a","b","new-user"):
                r=MCP.rpc(self,"tools/call",{"name":"list_projects","arguments":{}},user=user).json()["result"]
                self.assertFalse(r["isError"],r)
                self.assertIn("work",r["structuredContent"]["projects"])
            r=MCP.rpc(self,"tools/call",{"name":"project_progress","arguments":{"project":"work"}},user="new-user").json()["result"]
            self.assertFalse(r["isError"],r)
            self.assertEqual(r["structuredContent"]["tasks"],[])
            self.assertEqual(r["structuredContent"]["project"],d["project"]["id"])
            self.assertEqual(self.http.post("/review/projects",json={}).status_code,404)
        finally:self.stop()
    def test_opt_in_and_disabled_account(self):
        before=self.v.head();self.start(enabled=False,user="a")
        try:
            self.callback(self.login());csrf=self.session()["csrf"]
            self.assertEqual(self.request({"project":"work","confirm":"CREATE work"},csrf).status_code,404)
            self.assertEqual(self.v.head(),before)
        finally:self.stop()
        with self.v.session(write=True) as cat:cat.disable(self.a)
        after=self.v.head();self.start(user="a")
        try:
            self.callback(self.login());self.assertFalse(self.session()["signed_in"])
            self.assertEqual(self.request({},"invalid").status_code,403)
            self.assertEqual(self.request({"project":"new","confirm":"CREATE new"},"invalid").status_code,403)
            self.assertEqual(self.v.head(),after)
        finally:self.stop()
    def test_quota_and_tombstone(self):
        # Exercise original catalog account limit without creating 1000 vault directories.
        with self.v.session(write=True) as cat:
            with cat.transaction() as db:
                db.executemany("INSERT INTO accounts VALUES (?,1)",[(hashlib.sha256(("quota-"+str(i)).encode()).hexdigest(),) for i in range(998)])
            cat.change(self.a,"private",1)
        before=self.v.head()
        with self.assertRaises(Exception):create_owned(self.v,Identity("f"*64,"review-ui",frozenset(["ctxvyr:approve"])), "new")
        self.assertEqual(self.v.head(),before)
        with self.assertRaises(Exception):create_owned(self.v,Identity(self.a,"review-ui",frozenset(["ctxvyr:approve"])), "private")
        self.assertEqual(self.v.head(),before)
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="EnrollmentTests")
