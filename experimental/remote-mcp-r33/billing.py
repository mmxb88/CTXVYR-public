"""Read-only Stripe sandbox qualification. No checkout creation or entitlement grant."""
import asyncio
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
import httpx
from catalog import account_id
from ingest import unique,fail_constant
from session_policy import account_status
from vault import read_private

API="https://api.stripe.com/v1/"
API_VERSION="2025-04-30.basil"
CENTS=99
CURRENCY="cad"
TRIAL_DAYS=30
MAX_RESPONSE=131072

def ident(value,prefix):
    if type(value) is not str or not re.fullmatch(re.escape(prefix)+r"[A-Za-z0-9_]{1,120}",value):raise ValueError("invalid Stripe identifier")
    return value

@dataclass(frozen=True)
class BillingConfig:
    price:str
    customer:str
    account:str
    key_file:Path
    def __post_init__(self):
        ident(self.price,"price_");ident(self.customer,"cus_");account_id(self.account)
        if not isinstance(self.key_file,Path) or not self.key_file.is_absolute():raise ValueError("private absolute key file required")

def load_config(path):
    d=json.loads(read_private(path,8192),object_pairs_hook=unique,parse_constant=fail_constant)
    if type(d) is not dict or set(d)!={"price","customer","account","key_file"}:raise ValueError("invalid billing configuration")
    return BillingConfig(d["price"],d["customer"],d["account"],Path(d["key_file"]))

def test_key(key):
    if type(key) is not str or not re.fullmatch(r"(?:sk|rk)_test_[A-Za-z0-9]{8,240}",key):raise ValueError("test-only Stripe key required")
    return key

def price_check(p,price):
    r=p.get("recurring")
    if (p.get("object")!="price" or p.get("id")!=price or p.get("livemode") is not False or p.get("active") is not True or p.get("type")!="recurring" or p.get("currency")!=CURRENCY or type(p.get("unit_amount")) is not int or p["unit_amount"]!=CENTS or p.get("billing_scheme")!="per_unit" or p.get("custom_unit_amount") is not None or p.get("transform_quantity") is not None or type(r) is not dict or r.get("interval")!="month" or type(r.get("interval_count")) is not int or r["interval_count"]!=1 or r.get("usage_type")!="licensed"):
        raise ValueError("price does not match CTXVYR sandbox offer")

def check_customer(c,customer):
    if c.get("object")!="customer" or c.get("id")!=customer or c.get("livemode") is not False or c.get("deleted",False) is not False:raise ValueError("sandbox customer mismatch")

def classify(subs,config,now):
    if subs.get("object")!="list" or type(subs.get("has_more")) is not bool or type(subs.get("data")) is not list or len(subs["data"])>2:raise ValueError("invalid subscription list")
    rows=subs["data"]
    for s in rows:
        if type(s) is not dict or s.get("object")!="subscription" or s.get("livemode") is not False or s.get("customer")!=config.customer:raise ValueError("subscription owner or mode mismatch")
        ident(s.get("id"),"sub_")
    # Existing or historical subscriptions prevent a new trial recommendation.
    if subs["has_more"] or len(rows)>1:return "review_multiple_subscriptions"
    if not rows:return "no_subscription"
    s=rows[0];items=s.get("items")
    if type(items) is not dict or items.get("has_more") is not False or type(items.get("data")) is not list or len(items["data"])!=1:return "review_subscription_items"
    item=items["data"][0]
    if type(item) is not dict or type(item.get("quantity")) is not int or item["quantity"]!=1:return "review_subscription_items"
    try:price_check(item["price"],config.price)
    except (KeyError,TypeError,AttributeError,ValueError):return "review_subscription_price"
    if s.get("pause_collection") is not None or s.get("collection_method")!="charge_automatically":return "review_collection"
    status=s.get("status")
    if status=="trialing":
        start,end=s.get("trial_start"),s.get("trial_end")
        if type(start) is int and type(end) is int and start<=now<end and end-start<=TRIAL_DAYS*86400:return "trialing_reported"
        return "review_trial"
    if status=="active":
        start,end=item.get("current_period_start"),item.get("current_period_end")
        invoice=s.get("latest_invoice")
        if type(start) is int and type(end) is int and start<=now<end and type(invoice) is dict and invoice.get("object")=="invoice" and invoice.get("customer")==config.customer and invoice.get("livemode") is False and invoice.get("status")=="paid" and invoice.get("currency")==CURRENCY:
            return "active_paid_invoice_reported"
        return "review_payment"
    if status in ("incomplete","incomplete_expired","past_due","unpaid","canceled","paused"):return "inactive_"+status
    return "review_unknown_status"

def sandbox_period_end(subs,config,now,state):
    # R29 reporting stays advisory. R31 requires a stricter, bounded lease.
    if state not in ("trialing_reported","active_paid_invoice_reported"):return None
    s=subs["data"][0]
    if s.get("cancel_at") is not None and (type(s["cancel_at"]) is not int or s["cancel_at"]<=now):return None
    if state=="trialing_reported":
        deadline=s["trial_end"]
    else:
        item=s["items"]["data"][0]
        invoice=s["latest_invoice"]
        # Basil invoice parent identifies the subscription. Refuse ambiguous
        # and zero-value invoices; this remains sandbox eligibility, not settlement.
        parent=invoice.get("parent")
        if type(parent) is not dict or parent.get("type")!="subscription_details":return None
        details=parent.get("subscription_details")
        if type(details) is not dict or details.get("subscription")!=s["id"]:return None
        if type(invoice.get("amount_paid")) is not int or invoice["amount_paid"]<CENTS:return None
        deadline=item["current_period_end"]
    if s.get("cancel_at") is not None:deadline=min(deadline,s["cancel_at"])
    return deadline if deadline>now else None

def checkout_plan(config):
    # A proposal only, not transmitted by this read-only module.
    return {"mode":"subscription","customer":config.customer,"line_items[0][price]":config.price,"line_items[0][quantity]":"1","subscription_data[trial_period_days]":str(TRIAL_DAYS),"subscription_data[trial_settings][end_behavior][missing_payment_method]":"cancel","payment_method_collection":"always"}

class StripeSandbox:
    def __init__(self,key,*,transport=None):
        self.key=test_key(key);self.transport=transport
    async def get(self,path,params=None):
        # Only fixed resource categories and validated object IDs can be read.
        if not (re.fullmatch(r"(?:prices/price_|customers/cus_|payment_intents/pi_|charges/ch_)[A-Za-z0-9_]{1,120}",path) or path in ("subscriptions","invoice_payments","refunds","disputes")):raise ValueError("read route refused")
        async with httpx.AsyncClient(transport=self.transport,trust_env=False,follow_redirects=False,timeout=5,auth=(self.key,"")) as client:
            async with asyncio.timeout(8):
                async with client.stream("GET",API+path,params=params,headers={"Stripe-Version":API_VERSION,"Accept":"application/json","Accept-Encoding":"identity"}) as r:
                    r.raise_for_status()
                    if r.headers.get("content-encoding","identity")!="identity" or r.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise ValueError("invalid Stripe response")
                    raw=bytearray()
                    async for part in r.aiter_bytes():
                        if len(raw)+len(part)>MAX_RESPONSE:raise ValueError("Stripe response cap")
                        raw.extend(part)
        d=json.loads(raw,object_pairs_hook=unique,parse_constant=fail_constant)
        if type(d) is not dict:raise ValueError("invalid Stripe object")
        return d
    async def inspect(self,config,*,now=None):
        p=await self.get("prices/"+config.price);price_check(p,config.price)
        c=await self.get("customers/"+config.customer);check_customer(c,config.customer)
        s=await self.get("subscriptions",{"customer":config.customer,"status":"all","limit":"2","expand[]":"data.latest_invoice"})
        at=int(time.time()) if now is None else now
        state=classify(s,config,at)
        deadline=sandbox_period_end(s,config,at,state)
        if state=="active_paid_invoice_reported" and deadline is not None:
            from payment_integrity import inspect_payment
            verdict=await inspect_payment(self,config,s["data"][0]["latest_invoice"])
            if verdict!="verified_sandbox_charge":
                state=verdict
                deadline=None
        return {"schema":"ctxvyr-billing-sandbox-v1","currency":"CAD","monthly_cents":CENTS,"trial_days":TRIAL_DAYS,"price_verified":True,"customer_verified":True,"subscription_state":state,"sandbox_period_end":deadline,"checkout_eligible_for_review":state=="no_subscription","checkout_created":False,"entitlement_granted":False,"livemode":False}

async def probe(vault,config):
    # Operator binding is explicit and private; no email, metadata or browser ID trusted.
    if account_status(vault,config.account)!="active":raise ValueError("active CTXVYR account required")
    key=read_private(config.key_file,8192).decode("ascii").strip()
    result=await StripeSandbox(key).inspect(config)
    if account_status(vault,config.account)!="active":raise ValueError("account changed")
    return result
