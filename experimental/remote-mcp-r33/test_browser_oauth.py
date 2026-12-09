import hashlib
import json
import socket
import ssl
import threading
import time
import unittest
from urllib.parse import parse_qs,urlsplit
import httpx
import uvicorn
from test_approval_http import ApprovalTests as Fixture,A,S,signed,loader
from approval import build_approval
from browser_oauth import BrowserConfig,challenge,SESSION,STATE
CONFIG=BrowserConfig("review-ui",S.issuer+"authorize",S.issuer+"oauth/token","resource")
ORIGIN="https://approve.example.com"
class BrowserTests(unittest.TestCase):
    setUp=Fixture.setUp
    stop=Fixture.stop
    event=Fixture.event
    manifest=Fixture.manifest
    body=Fixture.body
    def start(self,*,bad_token=False):
        self.exchanges=[]
        self.expected=None
        def exchange(req):
            form={k:v[0] for k,v in parse_qs(req.content.decode()).items()}
            self.exchanges.append(form)
            assert req.url==httpx.URL(CONFIG.token_endpoint)
            assert form["grant_type"]=="authorization_code" and form["client_id"]=="review-ui"
            assert form["redirect_uri"]==ORIGIN+"/review/callback"
            assert form["resource"]==A.resource
            assert challenge(form["code_verifier"])==self.expected
            return httpx.Response(200,json={"access_token":signed(user="a",aud=S.resource if bad_token else A.resource),"token_type":"Bearer","expires_in":120})
        sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen(128)
        self.port=sock.getsockname()[1]
        app=build_approval(S,A,self.v,["approved"],["review-ui"],loader=loader,browser=CONFIG,oauth_transport=httpx.MockTransport(exchange))
        self.server=uvicorn.Server(uvicorn.Config(app,host="127.0.0.1",port=self.port,ssl_certfile=str(self.cert),ssl_keyfile=str(self.key),proxy_headers=False,access_log=False,log_level="warning"))
        self.thread=threading.Thread(target=self.server.run,kwargs={"sockets":[sock]},daemon=True);self.thread.start()
        self.http=httpx.Client(base_url=f"https://127.0.0.1:{self.port}",verify=ssl.create_default_context(cafile=str(self.cert)),trust_env=False,timeout=10,headers={"Host":"approve.example.com"},follow_redirects=False)
        for _ in range(100):
            if self.server.started:return
            if not self.thread.is_alive():break
            time.sleep(.05)
        self.stop();raise RuntimeError("server not ready")
    def login(self):
        r=self.http.post("/review/login",headers={"Origin":ORIGIN});self.assertEqual(r.status_code,200,r.text)
        q=parse_qs(urlsplit(r.json()["authorization_url"]).query)
        self.assertEqual(q["code_challenge_method"],["S256"])
        self.assertEqual(q["resource"],[A.resource])
        self.assertEqual(q["redirect_uri"],[ORIGIN+"/review/callback"])
        self.assertIn("HttpOnly",r.headers["set-cookie"]);self.assertIn("Secure",r.headers["set-cookie"])
        self.assertNotIn("code_verifier",q)
        self.expected=q["code_challenge"][0]
        return q["state"][0]
    def callback(self,state):
        return self.http.get("/review/callback",params={"code":"synthetic-code","state":state,"iss":S.issuer})
    def session(self):return self.http.get("/review/session").json()
    def submit(self,body,csrf,origin=ORIGIN):
        return self.http.post("/review/commit",json=body,headers={"Origin":origin,"X-CTXVYR-CSRF":csrf})
    def test_pkce_session_approval_logout(self):
        body=self.body(self.manifest([self.event("h1","claim","hypothesis","sample")]))
        before=self.v.head();self.start()
        try:
            state=self.login();r=self.callback(state)
            self.assertEqual(r.status_code,303);self.assertEqual(r.headers["location"],"/review/")
            self.assertEqual(len(self.exchanges),1)
            self.assertIn(SESSION,r.headers["set-cookie"]);self.assertIn("HttpOnly",r.headers["set-cookie"])
            session=self.session();self.assertTrue(session["signed_in"]);csrf=session["csrf"]
            self.assertEqual(set(session),{"signed_in","csrf"})
            self.assertEqual(self.submit(body,"wrong").status_code,403)
            self.assertEqual(self.submit(body,csrf,"https://evil.example.com").status_code,403)
            self.assertEqual(before,self.v.head())
            r=self.submit(body,csrf);self.assertEqual(r.status_code,200,r.text)
            self.assertTrue(r.json()["persisted"])
            self.assertEqual(self.v.head()["generation"],before["generation"]+1)
            self.assertEqual(self.submit(body,csrf).status_code,409)
            self.assertEqual(self.http.post("/review/logout",headers={"Origin":ORIGIN,"X-CTXVYR-CSRF":csrf}).status_code,200)
            self.assertFalse(self.session()["signed_in"])
            self.assertEqual(self.submit(body,csrf).status_code,403)
        finally:self.stop()
    def test_state_replay_and_scope_boundaries(self):
        self.start()
        try:
            self.assertEqual(self.http.post("/review/login").status_code,403)
            state=self.login()
            self.assertEqual(self.callback("wrong").status_code,303)
            self.assertEqual(len(self.exchanges),0);self.assertFalse(self.session()["signed_in"])
            state=self.login();self.callback(state)
            self.assertTrue(self.session()["signed_in"])
            self.callback(state);self.assertEqual(len(self.exchanges),1)
            self.assertEqual(self.http.get("/review/session?token=secret").status_code,400)
            self.assertEqual(self.http.post("/review/commit",json={},headers={"Origin":ORIGIN,"Authorization":"Bearer "+signed()}).status_code,403)
        finally:self.stop()
    def test_auxiliary_provider_session_identifier(self):
        self.start()
        try:
            base={"code":"synthetic-code","iss":S.issuer}
            for extra in ({"session_state":"bad"}, {"unknown":"value"}, {"session_state":""}, {"session_state":"x"*257}, {"session_state":"x"*24+"\n"}, {"session_state":"x"*24+" "}, {"session_state":"é"*24}):
                with self.subTest(extra=extra):
                    state=self.login()
                    r=self.http.get("/review/callback",params=base|{"state":state}|extra)
                    self.assertEqual(r.status_code,303)
                    self.assertFalse(self.session()["signed_in"])
                    self.assertEqual(len(self.exchanges),0)
            state=self.login()
            params=base|{"state":state,"session_state":"Abcdef0123456789_-abcdef"}
            self.assertEqual(self.http.get("/review/callback",params=params).status_code,303)
            self.assertTrue(self.session()["signed_in"])
            self.assertEqual(len(self.exchanges),1)
            self.assertEqual(self.http.get("/review/callback",params=params).status_code,303)
            self.assertEqual(len(self.exchanges),1)
        finally:self.stop()
    def test_wrong_audience_and_invalid_profile(self):
        self.start(bad_token=True)
        try:
            self.callback(self.login());self.assertEqual(len(self.exchanges),1);self.assertFalse(self.session()["signed_in"])
        finally:self.stop()
        for config in (BrowserConfig("approved",CONFIG.authorization_endpoint,CONFIG.token_endpoint,"resource"),BrowserConfig("review-ui","https://evil.example.com/authorize",CONFIG.token_endpoint,"resource")):
            with self.assertRaises(ValueError):config.validate(A,["review-ui"])
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="BrowserTests")
