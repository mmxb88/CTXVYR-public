"""R30 test-only, operator-controlled billing reconciliation. Never enables MCP access."""
import asyncio
import hashlib
import hmac
import json
import re
import time
from urllib.parse import urlsplit
import httpx
from billing import BillingConfig,StripeSandbox,API,API_VERSION,MAX_RESPONSE,checkout_plan,ident
from catalog import Catalog,account_id,Refused
from ingest import unique,fail_constant
from vault import read_private

MAX_EVENT=65536
ALLOWED_EVENTS={"customer.subscription.created","customer.subscription.updated","customer.subscription.deleted","charge.refunded","invoice.payment_failed","invoice.paid"}
class Unchanged(Exception):
    def __init__(self,result):self.result=result

def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS billing_sandbox(
        owner TEXT PRIMARY KEY REFERENCES accounts(id),
        customer TEXT NOT NULL UNIQUE,
        price TEXT NOT NULL,
        trial_reserved INTEGER NOT NULL DEFAULT 0 CHECK(trial_reserved IN (0,1)),
        revision INTEGER NOT NULL DEFAULT 0,
        state TEXT NOT NULL DEFAULT 'unverified',
        checked_at INTEGER NOT NULL DEFAULT 0,
        valid_until INTEGER NOT NULL DEFAULT 0
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS billing_sandbox_events(
        id TEXT PRIMARY KEY,
        owner TEXT NOT NULL REFERENCES billing_sandbox(owner),
        digest TEXT NOT NULL
    )""")

def binding(db,c):
    Catalog.active(db,c.account)
    r=db.execute("SELECT * FROM billing_sandbox WHERE owner=?",(c.account,)).fetchone()
    if r is None or r["customer"]!=c.customer or r["price"]!=c.price:raise ValueError("billing binding mismatch")
    return dict(r)

def bind(vault,c):
    try:
        with vault.session(write=True) as cat:
            with cat.transaction() as db:
                Catalog.active(db,c.account);schema(db)
                r=db.execute("SELECT * FROM billing_sandbox WHERE owner=? OR customer=?",(c.account,c.customer)).fetchall()
                if r:
                    if len(r)!=1 or r[0]["owner"]!=c.account or r[0]["customer"]!=c.customer or r[0]["price"]!=c.price:raise ValueError("unique immutable binding required")
                    raise Unchanged(False)
                db.execute("INSERT INTO billing_sandbox(owner,customer,price) VALUES (?,?,?)",(c.account,c.customer,c.price))
        return True
    except Unchanged as e:return e.result

def current(vault,c):
    with vault.session() as cat:
        with cat.transaction() as db:return binding(db,c)

def verify_event(raw,signature,secret,now):
    if type(raw) is not bytes or not 1<=len(raw)<=MAX_EVENT:raise ValueError("event size")
    if type(secret) is not str or not re.fullmatch(r"whsec_[A-Za-z0-9]{16,240}",secret):raise ValueError("webhook secret")
    if type(signature) is not str or len(signature)>2048:raise ValueError("signature size")
    ts=[];sigs=[]
    for pair in signature.split(","):
        k,sep,v=pair.partition("=")
        if not sep:raise ValueError("invalid signature")
        if k=="t":ts.append(v)
        elif k=="v1":sigs.append(v)
    if len(ts)!=1 or not re.fullmatch(r"[0-9]{1,12}",ts[0]) or not 1<=len(sigs)<=8 or abs(now-int(ts[0]))>300:raise ValueError("signature timestamp")
    expected=hmac.new(secret.encode(),ts[0].encode()+b"."+raw,hashlib.sha256).hexdigest()
    if not any(re.fullmatch(r"[a-f0-9]{64}",s) and hmac.compare_digest(expected,s) for s in sigs):raise ValueError("signature mismatch")
    d=json.loads(raw,object_pairs_hook=unique,parse_constant=fail_constant)
    if type(d) is not dict or d.get("object")!="event" or d.get("livemode") is not False or d.get("api_version")!=API_VERSION or d.get("type") not in ALLOWED_EVENTS or d.get("account") is not None:raise ValueError("unsupported sandbox event")
    event=ident(d.get("id"),"evt_")
    s=d["data"]["object"]
    if type(s) is not dict or s.get("livemode") is not False:raise ValueError("sandbox event object required")
    kind,prefix=("charge","ch_") if d["type"]=="charge.refunded" else ("invoice","in_") if d["type"].startswith("invoice.") else ("subscription","sub_")
    if s.get("object")!=kind:raise ValueError("event type mismatch")
    ident(s.get("id"),prefix)
    return event,ident(s.get("customer"),"cus_"),hashlib.sha256(raw).hexdigest()

def seen(vault,c,event,digest):
    with vault.session() as cat:
        with cat.transaction() as db:
            r=binding(db,c)
            e=db.execute("SELECT owner,digest FROM billing_sandbox_events WHERE id=?",(event,)).fetchone()
            if e is None:return r
            if e["owner"]!=c.account or e["digest"]!=digest:raise ValueError("event identity conflict")
            return None

def save(vault,c,event,digest,expected,state,checked,until,report):
    try:
        with vault.session(write=True) as cat:
            with cat.transaction() as db:
                r=binding(db,c)
                e=db.execute("SELECT owner,digest FROM billing_sandbox_events WHERE id=?",(event,)).fetchone()
                if e:
                    if e["owner"]!=c.account or e["digest"]!=digest:raise ValueError("event conflict")
                    raise Unchanged(False)
                if r["revision"]!=expected:raise ValueError("concurrent billing change; reconcile again")
                if db.execute("SELECT count(*) FROM billing_sandbox_events").fetchone()[0]>=10000:raise ValueError("event ledger capacity")
                db.execute("INSERT INTO billing_sandbox_events VALUES (?,?,?)",(event,c.account,digest))
                db.execute("UPDATE billing_sandbox SET revision=revision+1,state=?,checked_at=?,valid_until=? WHERE owner=?",(state,checked,until,c.account))
                from entitlement import record
                record(db,c,expected+1,report,checked)
        return True
    except Unchanged as e:return e.result

async def reconcile(vault,c,client,raw,signature,secret,*,clock=time.time):
    now=int(clock())
    event,customer,digest=verify_event(raw,signature,secret,now)
    if customer!=c.customer:raise ValueError("customer mismatch")
    r=seen(vault,c,event,digest)
    if r is None:return {"duplicate":True,"access_granted":False}
    # Webhook status is never trusted. Read present state independently from Stripe.
    report=await client.inspect(c)
    checked=int(clock())
    if checked<now or checked-now>60:raise ValueError("stale reconciliation")
    state=report["subscription_state"]
    # Deliberately advisory: even paid/test state is not authorization.
    saved=save(vault,c,event,digest,r["revision"],state,checked,checked+60,report)
    return {"duplicate":not saved,"subscription_state":state,"access_granted":False,"livemode":False}

def reserve(vault,c,expected):
    with vault.session(write=True) as cat:
        with cat.transaction() as db:
            r=binding(db,c)
            if r["revision"]!=expected or r["trial_reserved"]:raise ValueError("trial already reserved or stale billing state")
            db.execute("UPDATE billing_sandbox SET trial_reserved=1,revision=revision+1 WHERE owner=?",(c.account,))
    return hashlib.sha256(("ctxvyr-r30-trial:"+c.account+":"+c.customer+":"+c.price).encode()).hexdigest()

async def create_checkout(vault,c,client,return_origin,*,confirm):
    from external_oauth import https_url
    url=https_url(return_origin)
    if url.path!="/" or url.query or url.fragment or confirm!="CREATE SANDBOX CHECKOUT":raise ValueError("explicit sandbox confirmation and HTTPS origin required")
    r=current(vault,c)
    if r["trial_reserved"]:raise ValueError("trial already reserved")
    report=await client.inspect(c)
    if report["checkout_eligible_for_review"] is not True:raise ValueError("existing subscription history")
    # Reserve before external write; ambiguous failures cannot automatically open a second trial.
    key=reserve(vault,c,r["revision"])
    form=checkout_plan(c)
    form.update(success_url=return_origin+"review/?checkout=completed",cancel_url=return_origin+"review/")
    # Existing approval edge refuses queries, so return to the review page without claiming payment.
    form["success_url"]=return_origin+"review/"
    return await client.checkout(c,form,key)

class CheckoutSandbox(StripeSandbox):
    async def checkout(self,c,form,key):
        async with httpx.AsyncClient(transport=self.transport,trust_env=False,follow_redirects=False,timeout=5,auth=(self.key,"")) as client:
            async with asyncio.timeout(8):
                async with client.stream("POST",API+"checkout/sessions",data=form,headers={"Stripe-Version":API_VERSION,"Idempotency-Key":key,"Accept":"application/json","Accept-Encoding":"identity"}) as r:
                    r.raise_for_status()
                    if r.headers.get("content-encoding","identity")!="identity" or r.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise ValueError("checkout response")
                    raw=bytearray()
                    async for chunk in r.aiter_bytes():
                        if len(raw)+len(chunk)>MAX_RESPONSE:raise ValueError("response cap")
                        raw.extend(chunk)
        d=json.loads(raw,object_pairs_hook=unique,parse_constant=fail_constant)
        if type(d) is not dict or d.get("object")!="checkout.session" or d.get("livemode") is not False or d.get("mode")!="subscription" or d.get("status")!="open" or d.get("customer")!=c.customer:raise ValueError("checkout mismatch")
        ident(d.get("id"),"cs_test_")
        u=d.get("url")
        if type(u) is not str or len(u)>4096:raise ValueError("checkout URL")
        p=urlsplit(u)
        if p.scheme!="https" or p.netloc!="checkout.stripe.com" or p.username or p.password or not p.path.startswith("/c/pay/"):raise ValueError("checkout host")
        return {"checkout_url":u,"checkout_created":True,"access_granted":False,"livemode":False}

def from_config(c):
    return CheckoutSandbox(read_private(c.key_file,8192).decode("ascii").strip())
