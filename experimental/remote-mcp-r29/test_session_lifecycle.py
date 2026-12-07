import unittest
import time
import asyncio
from test_browser_oauth import BrowserTests as Fixture,ORIGIN
from browser_oauth import SESSION,BrowserFlow,BrowserConfig
from test_approval_http import A,S,signed
from external_oauth import Verifier
from test_browser_oauth import CONFIG,loader
from starlette.requests import Request

class LifecycleTests(unittest.TestCase):
    setUp=Fixture.setUp
    start=Fixture.start
    stop=Fixture.stop
    login=Fixture.login
    callback=Fixture.callback
    session=Fixture.session
    submit=Fixture.submit
    event=Fixture.event
    manifest=Fixture.manifest
    body=Fixture.body
    def test_disable_revokes_browser_session(self):
        b=self.body(self.manifest([self.event("h1","claim","hypothesis","sample")]))
        self.start()
        try:
            self.callback(self.login())
            s=self.session();self.assertTrue(s["signed_in"])
            old=self.http.cookies.get(SESSION)
            with self.v.session(write=True) as cat:cat.disable(self.a)
            after=self.v.head()
            self.assertFalse(self.session()["signed_in"])
            self.http.cookies.set(SESSION,old,domain="approve.example.com",path="/")
            self.assertEqual(self.submit(b,s["csrf"]).status_code,403)
            self.http.cookies.clear()
            self.callback(self.login())
            self.assertFalse(self.session()["signed_in"])
            self.assertEqual(self.v.head(),after)
        finally:self.stop()
    def test_explicit_renewal_rotates_session(self):
        from urllib.parse import parse_qs,urlsplit
        self.start()
        try:
            self.callback(self.login());s=self.session();old=self.http.cookies.get(SESSION)
            self.assertTrue(s["signed_in"])
            self.assertEqual(self.http.post("/review/login",headers={"Origin":ORIGIN}).status_code,403)
            r=self.http.post("/review/login",headers={"Origin":ORIGIN,"X-CTXVYR-CSRF":s["csrf"]})
            self.assertEqual(r.status_code,200,r.text)
            q=parse_qs(urlsplit(r.json()["authorization_url"]).query);self.expected=q["code_challenge"][0]
            self.assertFalse(self.session()["signed_in"])
            self.callback(q["state"][0]);new=self.session()
            self.assertTrue(new["signed_in"]);self.assertNotEqual(s["csrf"],new["csrf"])
            self.assertNotEqual(old,self.http.cookies.get(SESSION))
            self.assertEqual(len(self.exchanges),2)
            self.http.cookies.clear()
            r=self.http.get("/review/session",headers={"Cookie":SESSION+"="+old})
            self.assertFalse(r.json()["signed_in"])
        finally:self.stop()
    def test_expiry_and_owner_binding(self):
        async def run():
            now=[0.]
            async def check(account):return "active"
            async def commit(*args):raise AssertionError("unexpected write")
            flow=BrowserFlow(A,["review-ui"],CONFIG,Verifier(A,loader=loader,required_scope="ctxvyr:approve",strict_audience=True),commit,clock=lambda:now[0],account_status=check)
            sid="a"*43
            identity=await flow.verifier.verify(signed())
            flow.sessions[sid]={"token":signed(),"account":identity.account,"csrf":"c"*43,"until":1}
            def req(path,headers=(),query=b""):
                return Request({"type":"http","method":"GET","path":path,"query_string":query,"headers":list(headers)})
            self.assertIsNotNone((await flow.active(req("/review/session",[(b"cookie",(SESSION+"="+sid).encode())])))[0])
            now[0]=2
            self.assertEqual(await flow.active(req("/review/session",[(b"cookie",(SESSION+"="+sid).encode())])),(None,None))
            self.assertNotIn(sid,flow.sessions)
            from browser_oauth import STATE
            from urllib.parse import urlencode
            state="s"*43
            flow.pending[state]={"verifier":"v"*43,"account":identity.account,"until":10}
            async def other(code,verifier):return signed(user="b"),"b"*64,60
            flow.exchange=other
            r=await flow.callback(req("/review/callback",[(b"cookie",(STATE+"="+state).encode())],urlencode({"code":"test","state":state}).encode()))
            self.assertEqual(r.status_code,303);self.assertFalse(flow.sessions)
            self.assertNotIn(state,flow.pending)
        asyncio.run(run())
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="LifecycleTests")
