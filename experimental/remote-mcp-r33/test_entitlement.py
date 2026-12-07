import asyncio
import time
import unittest
from pathlib import Path
import httpx
from test_billing_reconcile import BillingLifecycle as Fixture
from test_billing import P,CUSTOMER,rows,sub
from billing import BillingConfig,StripeSandbox
from billing_reconcile import bind
from entitlement import require,refresh
from catalog import Refused
from bridge import invoke
from approval import approve
from test_proposal_http import Tests as MCP
from external_oauth import Identity

class EntitlementTests(unittest.TestCase):
    setUp=Fixture.setUp
    config=Fixture.config
    def report_client(self,status="trialing",*,short=30,valid_invoice=True):
        now=int(time.time())
        s=sub(status)
        s["trial_start"]=now-60;s["trial_end"]=now+short
        s["items"]["data"][0].update(current_period_start=now-60,current_period_end=now+short)
        s["latest_invoice"].update(amount_paid=99,parent={"type":"subscription_details","subscription_details":{"subscription":s["id"] if valid_invoice else "sub_other"}})
        from test_payment_integrity import chain
        data=chain()
        s["latest_invoice"].update(id="in_sample",amount_remaining=0)
        data["/v1/subscriptions"]=rows(s)
        def mock(req):
            return httpx.Response(200,json=data[req.url.path])
        return StripeSandbox("sk_test_syntheticOnly",transport=httpx.MockTransport(mock))
    def check(self,owner,price="price_sandbox",now=None):
        with self.v.session() as cat:return require(cat,owner,price,now=now)
    def test_trial_expiry_and_isolation(self):
        c=self.config();bind(self.v,c)
        with self.assertRaises(Refused):self.check(self.a)
        d=asyncio.run(refresh(self.v,c,self.report_client(short=30)))
        self.assertTrue(d["sandbox_eligible"]);self.assertFalse(d["production_access_granted"])
        self.assertEqual(self.check(self.a),"trialing_reported")
        with self.assertRaises(Refused):self.check(self.a,now=d["valid_until"])
        with self.assertRaises(Refused):self.check(self.b)
        with self.assertRaises(Refused):self.check(self.a,"price_other")
        with self.assertRaises(Refused):self.check(self.a,now=d["valid_until"]-120)
        self.assertFalse(invoke("list_projects",{},self.v,self.a,c.price).isError)
        with self.assertRaises(Refused):invoke("list_projects",{},self.v,self.b,c.price)
        self.assertFalse(invoke("list_projects",{},self.v,self.b).isError)
    def test_paid_invoice_binding_and_revocation(self):
        c=self.config();bind(self.v,c)
        d=asyncio.run(refresh(self.v,c,self.report_client("active",valid_invoice=False)))
        self.assertFalse(d["sandbox_eligible"])
        with self.assertRaises(Refused):self.check(self.a)
        d=asyncio.run(refresh(self.v,c,self.report_client("active")))
        self.assertTrue(d["sandbox_eligible"])
        self.assertEqual(self.check(self.a),"active_paid_invoice_reported")
        d=asyncio.run(refresh(self.v,c,self.report_client("canceled")))
        self.assertFalse(d["sandbox_eligible"])
        before=self.v.head()
        with self.assertRaises(Refused):invoke("lookup",{"project":"work","keys":["region"]},self.v,self.a,c.price)
        self.assertEqual(before,self.v.head())
        self.assertFalse(invoke("lookup",{"project":"work","keys":["region"]},self.v,self.a).isError)
    def test_approval_gate_under_vault_and_disabled_account(self):
        import hashlib,json
        c=self.config();bind(self.v,c)
        m=MCP.manifest(self,[MCP.event(self,"h1","claim","hypothesis","sample")])
        raw=json.dumps(m);h=hashlib.sha256(raw.encode()).hexdigest()
        b={"project":"work","manifest_json":raw,"sha256":h,"confirm":"APPROVE "+h}
        identity=Identity(self.a,"review-ui",frozenset(["ctxvyr:approve"]))
        before=self.v.head()
        with self.assertRaises(Refused):approve(self.v,identity,["review-ui"],b,c.price)
        self.assertEqual(before,self.v.head())
        asyncio.run(refresh(self.v,c,self.report_client()))
        result=approve(self.v,identity,["review-ui"],b,c.price)
        self.assertTrue(result["persisted"])
        with self.v.session(write=True) as cat:cat.disable(self.a)
        before=self.v.head()
        with self.assertRaises(Refused):self.check(self.a)
        self.assertEqual(before,self.v.head())
if __name__=="__main__":unittest.main(verbosity=2,defaultTest="EntitlementTests")
