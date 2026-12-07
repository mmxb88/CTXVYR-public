import asyncio
import copy
import json
from pathlib import Path
import unittest
import httpx
from billing import BillingConfig,StripeSandbox,checkout_plan,API_VERSION,classify

C=BillingConfig("price_sandbox","cus_sandbox","a"*64,Path("/tmp/private-key"))
P={"object":"price","id":C.price,"livemode":False,"active":True,"type":"recurring","currency":"cad","unit_amount":99,"billing_scheme":"per_unit","custom_unit_amount":None,"transform_quantity":None,"recurring":{"interval":"month","interval_count":1,"usage_type":"licensed"}}
CUSTOMER={"object":"customer","id":C.customer,"livemode":False}
NOW=1800000000
def sub(status="trialing"):
    return {"object":"subscription","id":"sub_sandbox","livemode":False,"customer":C.customer,"status":status,"collection_method":"charge_automatically","pause_collection":None,"trial_start":NOW-60,"trial_end":NOW+30*86400-60,"items":{"has_more":False,"data":[{"quantity":1,"price":copy.deepcopy(P),"current_period_start":NOW-60,"current_period_end":NOW+86400}]},"latest_invoice":{"object":"invoice","customer":C.customer,"livemode":False,"status":"paid","currency":"cad"}}
def rows(*items,more=False):return {"object":"list","data":list(items),"has_more":more}
class BillingTests(unittest.TestCase):
    def inspect(self,p=P,c=CUSTOMER,s=None):
        calls=[]
        def transport(req):
            calls.append(req.url.path)
            self.assertEqual(req.method,"GET")
            self.assertEqual(req.url.host,"api.stripe.com")
            self.assertEqual(req.headers["stripe-version"],API_VERSION)
            if req.url.path.endswith("/"+C.price):d=p
            elif req.url.path.endswith("/"+C.customer):d=c
            else:
                self.assertEqual(req.url.params["customer"],C.customer)
                self.assertEqual(req.url.params["status"],"all")
                self.assertEqual(req.url.params["expand[]"],"data.latest_invoice")
                d=s if s is not None else rows()
            return httpx.Response(200,json=d)
        result=asyncio.run(StripeSandbox("sk_test_syntheticOnly",transport=httpx.MockTransport(transport)).inspect(C,now=NOW))
        self.assertEqual(len(calls),3)
        self.assertFalse(result["checkout_created"]);self.assertFalse(result["entitlement_granted"])
        return result
    def test_exact_price_and_checkout_plan(self):
        d=self.inspect()
        self.assertEqual(d["monthly_cents"],99);self.assertEqual(d["currency"],"CAD")
        self.assertEqual(d["trial_days"],30);self.assertTrue(d["checkout_eligible_for_review"])
        p=checkout_plan(C)
        self.assertEqual(p["subscription_data[trial_period_days]"],"30")
        self.assertEqual(p["line_items[0][price]"],C.price)
        self.assertEqual(p["subscription_data[trial_settings][end_behavior][missing_payment_method]"],"cancel")
    def test_wrong_mode_price_or_customer_refused(self):
        for key in ("sk_live_syntheticOnly","pk_test_syntheticOnly","rk_live_syntheticOnly"):
            with self.assertRaises(ValueError):StripeSandbox(key)
        for change in ({"currency":"usd"},{"unit_amount":100},{"livemode":True},{"active":False},{"recurring":{"interval":"year","interval_count":1,"usage_type":"licensed"}}):
            with self.assertRaises(ValueError):self.inspect(p=P|change)
        with self.assertRaises(ValueError):self.inspect(c=CUSTOMER|{"id":"cus_other"})
        with self.assertRaises(ValueError):self.inspect(s=rows(sub()|{"customer":"cus_other"}))
    def test_subscription_states_never_grant_access(self):
        for status in ("trialing","active","canceled","past_due","unpaid","paused"):
            d=self.inspect(s=rows(sub(status)))
            self.assertFalse(d["checkout_eligible_for_review"])
            self.assertEqual(d["subscription_state"],{"trialing":"trialing_reported","active":"active_paid_invoice_reported"}.get(status,"inactive_"+status))
        s=sub("active");s["latest_invoice"]["status"]="open"
        self.assertEqual(self.inspect(s=rows(s))["subscription_state"],"review_payment")
        self.assertEqual(self.inspect(s=rows(sub(),sub()))["subscription_state"],"review_multiple_subscriptions")
        self.assertFalse(self.inspect(s=rows(more=True))["checkout_eligible_for_review"])
    def test_transport_boundary(self):
        for response in (httpx.Response(302,headers={"Location":"https://other.example/"}),httpx.Response(200,content=b"x"*131073,headers={"Content-Type":"application/json"}),httpx.Response(200,content=b'{"id":"a","id":"b"}',headers={"Content-Type":"application/json"})):
            client=StripeSandbox("rk_test_syntheticOnly",transport=httpx.MockTransport(lambda req:response))
            with self.assertRaises((ValueError,httpx.HTTPError)):asyncio.run(client.get("prices/"+C.price))
        with self.assertRaises(ValueError):asyncio.run(client.get("../charges"))
if __name__=="__main__":unittest.main(verbosity=2)
