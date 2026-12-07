import asyncio
import time
import unittest
import copy
import json
import hashlib
import hmac
import httpx
from test_entitlement import EntitlementTests as Fixture
from test_billing import P,CUSTOMER,rows,sub
from billing import StripeSandbox,API_VERSION
from billing_reconcile import bind,reconcile
from entitlement import refresh
from catalog import Refused
from test_billing_reconcile import SECRET

def chain():
    now=int(time.time())
    s=sub("active")
    s["items"]["data"][0].update(current_period_start=now-60,current_period_end=now+300)
    s["latest_invoice"].update(id="in_sample",amount_paid=99,amount_remaining=0,parent={"type":"subscription_details","subscription_details":{"subscription":s["id"]}})
    return {"/v1/prices/price_sandbox":P,"/v1/customers/cus_sandbox":CUSTOMER,"/v1/subscriptions":rows(s),
        "/v1/invoice_payments":{"object":"list","has_more":False,"data":[{"object":"invoice_payment","id":"inpay_sample","livemode":False,"invoice":"in_sample","currency":"cad","status":"paid","amount_paid":99,"payment":{"type":"payment_intent","payment_intent":"pi_sample"}}]},
        "/v1/payment_intents/pi_sample":{"object":"payment_intent","id":"pi_sample","livemode":False,"customer":"cus_sandbox","currency":"cad","status":"succeeded","amount_received":99,"latest_charge":"ch_sample"},
        "/v1/charges/ch_sample":{"object":"charge","id":"ch_sample","livemode":False,"customer":"cus_sandbox","payment_intent":"pi_sample","currency":"cad","status":"succeeded","paid":True,"captured":True,"amount_captured":99,"amount_refunded":0,"refunded":False,"disputed":False},
        "/v1/refunds":{"object":"list","has_more":False,"data":[]},"/v1/disputes":{"object":"list","has_more":False,"data":[]}}

def client(data):
    def mock(req):
        assert req.method=="GET"
        d=data[req.url.path]
        if isinstance(d,int):return httpx.Response(d)
        if req.url.path=="/v1/invoice_payments":assert req.url.params["invoice"]=="in_sample"
        if req.url.path in ("/v1/refunds","/v1/disputes"):assert req.url.params["charge"]=="ch_sample"
        return httpx.Response(200,json=d)
    return StripeSandbox("sk_test_syntheticOnly",transport=httpx.MockTransport(mock))

class IntegrityTests(unittest.TestCase):
    setUp=Fixture.setUp
    config=Fixture.config
    check=Fixture.check
    def test_clean_payment_then_partial_refund_and_dispute(self):
        c=self.config();bind(self.v,c)
        data=chain()
        d=asyncio.run(refresh(self.v,c,client(data)))
        self.assertTrue(d["sandbox_eligible"]);self.assertEqual(self.check(self.a),"active_paid_invoice_reported")
        for path,patch,state in [
            ("/v1/charges/ch_sample",{"amount_refunded":1},"review_refunded_charge"),
            ("/v1/charges/ch_sample",{"disputed":True},"review_disputed_charge"),
            ("/v1/refunds",{"data":[{"status":"pending"}]},"review_refund_history"),
            ("/v1/disputes",{"data":[{"status":"won"}]},"review_dispute_history")]:
            data=chain();data[path]=data[path]|patch
            d=asyncio.run(refresh(self.v,c,client(data)))
            self.assertEqual(d["subscription_state"],state)
            self.assertFalse(d["sandbox_eligible"])
            with self.assertRaises(Refused):self.check(self.a)
    def test_missing_or_wrong_payment_link_fails_closed(self):
        c=self.config();bind(self.v,c)
        for path,patch,state in [
            ("/v1/invoice_payments",{"has_more":True},"review_payment_allocation"),
            ("/v1/payment_intents/pi_sample",{"customer":"cus_other"},"review_payment_intent"),
            ("/v1/charges/ch_sample",{"payment_intent":"pi_other"},"review_charge_binding"),
            ("/v1/charges/ch_sample",{"captured":False},"review_charge_status")]:
            data=chain();data[path]=data[path]|patch
            d=asyncio.run(refresh(self.v,c,client(data)))
            self.assertEqual(d["subscription_state"],state);self.assertFalse(d["sandbox_eligible"])
        data=chain();data["/v1/refunds"]=503
        d=asyncio.run(refresh(self.v,c,client(data)))
        self.assertEqual(d["subscription_state"],"review_payment_unverified")
        with self.assertRaises(Refused):self.check(self.a)
    def test_signed_refund_notification_rechecks_not_payload(self):
        c=self.config();bind(self.v,c);data=chain()
        asyncio.run(refresh(self.v,c,client(data)))
        self.assertEqual(self.check(self.a),"active_paid_invoice_reported")
        data["/v1/charges/ch_sample"]["amount_refunded"]=99
        now=int(time.time())
        raw=json.dumps({"object":"event","id":"evt_refund","livemode":False,"api_version":API_VERSION,"type":"charge.refunded","data":{"object":{"object":"charge","id":"ch_sample","customer":c.customer,"livemode":False,"amount_refunded":0}}}).encode()
        sig="t="+str(now)+",v1="+hmac.new(SECRET.encode(),str(now).encode()+b"."+raw,hashlib.sha256).hexdigest()
        r=asyncio.run(reconcile(self.v,c,client(data),raw,sig,SECRET))
        self.assertEqual(r["subscription_state"],"review_refunded_charge")
        with self.assertRaises(Refused):self.check(self.a)
        before=self.v.head()
        self.assertTrue(asyncio.run(reconcile(self.v,c,client(data),raw,sig,SECRET))["duplicate"])
        self.assertEqual(before,self.v.head())
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="IntegrityTests")
