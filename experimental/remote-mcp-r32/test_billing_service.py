import asyncio
import hashlib
import hmac
import json
from pathlib import Path
import socket
import ssl
import threading
import time
import unittest
import httpx
import uvicorn
from billing import BillingConfig,API_VERSION
from billing_reconcile import bind,current
from billing_service import ServiceConfig,Service,build_service,PATH
from test_billing_reconcile import BillingLifecycle as Fixture,SECRET
from test_billing import P,CUSTOMER,rows,sub
from entitlement import require
from catalog import Refused
KEY="sk_test_syntheticOnly"
class ServiceTests(unittest.TestCase):
    setUp=Fixture.setUp
    config=Fixture.config
    def setup_service(self):
        c=self.config();bind(self.v,c)
        self.sc=ServiceConfig("https://billing.example.com/",c.price,c.key_file,Path("/tmp/webhook-secret"))
        self.now=int(time.time());self.status="trialing";self.calls=[];self.failure=False
        def mock(req):
            self.calls.append(req.method)
            if self.failure:return httpx.Response(503)
            s=sub(self.status);s["trial_start"]=self.now-30;s["trial_end"]=self.now+120
            d=P if req.url.path.endswith("/price_sandbox") else CUSTOMER if req.url.path.endswith("/cus_sandbox") else rows(s)
            return httpx.Response(200,json=d)
        self.transport=httpx.MockTransport(mock)
        return c
    def event(self,customer="cus_sandbox",eid="evt_sample",live=False):
        raw=json.dumps({"object":"event","id":eid,"livemode":live,"api_version":API_VERSION,"type":"customer.subscription.updated","data":{"object":{"object":"subscription","id":"sub_sample","customer":customer,"livemode":False,"status":"active"}}}).encode()
        sig=hmac.new(SECRET.encode(),str(self.now).encode()+b"."+raw,hashlib.sha256).hexdigest()
        return raw,"t="+str(self.now)+",v1="+sig
    def check(self,owner,now=None):
        with self.v.session() as cat:return require(cat,owner,self.sc.price,now=now)
    def test_https_delivery_replay_and_refusal(self):
        c=self.setup_service()
        app=build_service(self.v,self.sc,KEY,SECRET,transport=self.transport,clock=lambda:self.now,polling=False)
        sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen(128);port=sock.getsockname()[1]
        server=uvicorn.Server(uvicorn.Config(app,ssl_certfile=str(self.cert),ssl_keyfile=str(self.key),proxy_headers=False,access_log=False,log_level="warning"))
        thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True);thread.start()
        try:
            for _ in range(100):
                if server.started:break
                time.sleep(.05)
            self.assertTrue(server.started)
            with httpx.Client(base_url=f"https://127.0.0.1:{port}",verify=ssl.create_default_context(cafile=str(self.cert)),trust_env=False,headers={"Host":"billing.example.com"}) as http:
                raw,sig=self.event()
                def post(raw,sig,**kw):return http.post(PATH,content=raw,headers={"Content-Type":"application/json","Stripe-Signature":sig}|kw)
                before=self.v.head()
                self.assertEqual(post(raw,sig+"0").status_code,400)
                self.assertEqual(post(*self.event(live=True)).status_code,400)
                self.assertEqual(post(*self.event(customer="cus_other")).status_code,409)
                self.assertEqual(post(raw,sig,Host="wrong.example.com").status_code,421)
                self.assertEqual(http.post("/mcp/",content=raw).status_code,404)
                self.assertEqual(post(b"x"*65537,sig).status_code,413)
                self.assertEqual(self.v.head(),before);self.assertEqual(self.calls,[])
                r=post(raw,sig);self.assertEqual(r.status_code,200,r.text)
                self.assertFalse(r.json()["duplicate"]);self.assertEqual(r.headers["cache-control"],"no-store")
                self.assertEqual(self.check(self.a),"trialing_reported")
                head=self.v.head()
                self.assertTrue(post(raw,sig).json()["duplicate"])
                self.assertEqual(self.v.head(),head);self.assertEqual(len(self.calls),3)
                self.failure=True
                self.assertEqual(post(*self.event(eid="evt_retry")).status_code,503)
                self.assertEqual(self.v.head(),head)
                self.failure=False;self.status="canceled"
                self.assertEqual(post(*self.event(eid="evt_retry")).status_code,200)
                with self.assertRaises(Refused):self.check(self.a)
        finally:
            server.should_exit=True;thread.join(10);self.assertFalse(thread.is_alive())
    def test_periodic_cycle_and_fail_closed(self):
        c=self.setup_service()
        async def run():
            service=Service(self.v,self.sc,KEY,SECRET,transport=self.transport,clock=lambda:self.now)
            self.assertEqual(await service.cycle(),{"refreshed":1,"failed":0})
            self.assertEqual(self.check(self.a),"trialing_reported")
            before=self.v.head();self.failure=True
            self.assertEqual(await service.cycle(),{"refreshed":0,"failed":1})
            self.assertEqual(before,self.v.head())
            with self.assertRaises(Refused):self.check(self.a,now=self.now+60)
            self.failure=False;self.status="canceled"
            self.assertEqual(await service.cycle(),{"refreshed":1,"failed":0})
            with self.assertRaises(Refused):self.check(self.a)
            await service.close()
        asyncio.run(run())
    def test_sandbox_and_shutdown_boundaries(self):
        self.setup_service()
        with self.assertRaises(ValueError):Service(self.v,self.sc,"sk_live_syntheticOnly",SECRET)
        async def run():
            service=Service(self.v,self.sc,KEY,SECRET,transport=self.transport)
            entered=asyncio.Event();release=asyncio.Event()
            async def work():
                entered.set();await release.wait();return 1
            a=asyncio.create_task(service.run(work));b=asyncio.create_task(service.run(work))
            await entered.wait();await asyncio.sleep(0)
            with self.assertRaises(BlockingIOError):await service.run(work)
            a.cancel()
            with self.assertRaises(asyncio.CancelledError):await a
            with self.assertRaises(BlockingIOError):await service.run(work)
            release.set();await b;await service.close()
            with self.assertRaises(BlockingIOError):await service.run(work)
        asyncio.run(run())
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="ServiceTests")
