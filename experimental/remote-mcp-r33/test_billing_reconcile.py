import asyncio
import hashlib
import hmac
import json
from pathlib import Path
import unittest
import httpx
from test_billing import P,CUSTOMER,rows,sub
from test_approval_http import ApprovalTests as Fixture
from billing import BillingConfig,API_VERSION
from billing_reconcile import bind,current,reconcile,create_checkout,CheckoutSandbox

NOW=1800000000
SECRET="whsec_syntheticSecret123456"
def signed_event(customer="cus_sandbox",event="evt_sample",mode=False):
    # Deliberately contradictory event status; only current Stripe state is used.
    raw=json.dumps({"object":"event","id":event,"livemode":mode,"api_version":API_VERSION,"type":"customer.subscription.updated","data":{"object":{"object":"subscription","id":"sub_sample","customer":customer,"livemode":False,"status":"active"}}}).encode()
    sig=hmac.new(SECRET.encode(),str(NOW).encode()+b"."+raw,hashlib.sha256).hexdigest()
    return raw,"t="+str(NOW)+",v1="+sig

class BillingLifecycle(unittest.TestCase):
    setUp=Fixture.setUp
    def config(self):
        return BillingConfig("price_sandbox","cus_sandbox",self.a,Path("/tmp/private-key"))
    def client(self,subscriptions=None,fail=False):
        self.calls=[]
        def mock(req):
            self.calls.append(req.method)
            if req.method=="POST":
                self.assertEqual(req.url.path,"/v1/checkout/sessions")
                self.assertTrue(req.headers["idempotency-key"])
                self.assertIn(b"trial_period_days",req.content)
                if fail:return httpx.Response(503)
                return httpx.Response(200,json={"object":"checkout.session","id":"cs_test_sample","livemode":False,"mode":"subscription","status":"open","customer":"cus_sandbox","url":"https://checkout.stripe.com/c/pay/cs_test_sample"})
            if req.url.path.endswith("/price_sandbox"):return httpx.Response(200,json=P)
            if req.url.path.endswith("/cus_sandbox"):return httpx.Response(200,json=CUSTOMER)
            return httpx.Response(200,json=rows() if subscriptions is None else subscriptions)
        return CheckoutSandbox("sk_test_syntheticOnly",transport=httpx.MockTransport(mock))
    def test_unique_binding_and_one_checkout(self):
        c=self.config();self.assertTrue(bind(self.v,c))
        head=self.v.head()
        self.assertFalse(bind(self.v,c));self.assertEqual(self.v.head(),head)
        with self.assertRaises(ValueError):bind(self.v,BillingConfig(c.price,c.customer,self.b,c.key_file))
        client=self.client()
        with self.assertRaises(ValueError):asyncio.run(create_checkout(self.v,c,client,"https://approve.example.com/",confirm="wrong"))
        self.assertEqual(self.calls,[])
        d=asyncio.run(create_checkout(self.v,c,client,"https://approve.example.com/",confirm="CREATE SANDBOX CHECKOUT"))
        self.assertTrue(d["checkout_created"]);self.assertFalse(d["access_granted"]);self.assertEqual(self.calls,["GET","GET","GET","POST"])
        self.assertEqual(current(self.v,c)["trial_reserved"],1)
        with self.assertRaises(ValueError):asyncio.run(create_checkout(self.v,c,client,"https://approve.example.com/",confirm="CREATE SANDBOX CHECKOUT"))
        self.assertEqual(self.calls.count("POST"),1)
    def test_failed_checkout_reservation_persists(self):
        c=self.config();bind(self.v,c);client=self.client(fail=True)
        with self.assertRaises(httpx.HTTPError):asyncio.run(create_checkout(self.v,c,client,"https://approve.example.com/",confirm="CREATE SANDBOX CHECKOUT"))
        self.assertEqual(current(self.v,c)["trial_reserved"],1)
        with self.assertRaises(ValueError):asyncio.run(create_checkout(self.v,c,client,"https://approve.example.com/",confirm="CREATE SANDBOX CHECKOUT"))
        self.assertEqual(self.calls.count("POST"),1)
    def test_signed_reconciliation_replay_and_live_state(self):
        c=self.config();bind(self.v,c);client=self.client(rows(sub("canceled")))
        raw,sig=signed_event()
        result=asyncio.run(reconcile(self.v,c,client,raw,sig,SECRET,clock=lambda:NOW))
        self.assertEqual(result["subscription_state"],"inactive_canceled");self.assertFalse(result["access_granted"])
        head=self.v.head();self.assertEqual(current(self.v,c)["state"],"inactive_canceled")
        result=asyncio.run(reconcile(self.v,c,client,raw,sig,SECRET,clock=lambda:NOW))
        self.assertTrue(result["duplicate"]);self.assertEqual(self.v.head(),head);self.assertEqual(len(self.calls),3)
        for data,signature in [(raw,sig+"0"),(raw+b" ",sig),signed_event(customer="cus_other"),signed_event(mode=True)]:
            with self.assertRaises(ValueError):asyncio.run(reconcile(self.v,c,client,data,signature,SECRET,clock=lambda:NOW))
        with self.assertRaises(ValueError):asyncio.run(reconcile(self.v,c,client,raw,sig,SECRET,clock=lambda:NOW+301))
        self.assertEqual(self.v.head(),head);self.assertEqual(len(self.calls),3)
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="BillingLifecycle")
