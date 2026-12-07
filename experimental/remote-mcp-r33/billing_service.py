"""Independent, opt-in sandbox webhook and periodic reconciliation service."""
import asyncio
import json
import re
import sqlite3
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from cryptography.exceptions import InvalidTag
from anchored_vault import AnchoredVault
from billing import BillingConfig,StripeSandbox,ident,test_key
from billing_reconcile import verify_event,reconcile,MAX_EVENT
from catalog import Refused
from entitlement import refresh
from edge import Edge
from external_oauth import https_url
from ingest import unique,fail_constant
from vault import read_private

PATH="/stripe/sandbox/webhook"
MAX_BINDINGS=16
INTERVAL=15
MAX_PARALLEL=2
@dataclass(frozen=True)
class ServiceConfig:
    origin:str
    price:str
    key_file:Path
    secret_file:Path
    def __post_init__(self):
        u=https_url(self.origin)
        if u.path!="/" or u.query or u.fragment:raise ValueError("exact HTTPS billing origin required")
        ident(self.price,"price_")
        for p in (self.key_file,self.secret_file):
            if not isinstance(p,Path) or not p.is_absolute():raise ValueError("private absolute credential file required")
        if self.key_file==self.secret_file:raise ValueError("separate credentials required")
def load_service(path):
    d=json.loads(read_private(path,8192),object_pairs_hook=unique,parse_constant=fail_constant)
    if type(d) is not dict or set(d)!={"origin","price","key_file","secret_file"}:raise ValueError("billing service config")
    return ServiceConfig(d["origin"],d["price"],Path(d["key_file"]),Path(d["secret_file"]))

def bindings(vault,config):
    with vault.session() as cat:
        with cat.transaction() as db:
            exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='billing_sandbox'").fetchone()
            if not exists:return []
            rows=db.execute("SELECT b.owner,b.customer FROM billing_sandbox b JOIN accounts a ON a.id=b.owner WHERE a.enabled=1 AND b.price=? ORDER BY b.owner LIMIT ?",(config.price,MAX_BINDINGS+1)).fetchall()
            if len(rows)>MAX_BINDINGS:raise ValueError("sandbox service capacity exceeded")
            return [BillingConfig(config.price,r["customer"],r["owner"],config.key_file) for r in rows]

class Service:
    def __init__(self,vault,config,key,secret,*,transport=None,clock=time.time):
        if not isinstance(vault,AnchoredVault):raise ValueError("anchored vault required")
        test_key(key)
        if type(secret) is not str or not re.fullmatch(r"whsec_[A-Za-z0-9]{16,240}",secret):raise ValueError("webhook secret")
        self.vault,self.config,self.secret,self.clock=vault,config,secret,clock
        self.client=StripeSandbox(key,transport=transport)
        self.active=set()
        self.closing=False
        self.stop=asyncio.Event()
    async def run(self,operation,*args,**kwargs):
        if self.closing or len(self.active)>=MAX_PARALLEL:raise BlockingIOError("billing service busy")
        # Synchronous vault operations stay on one event loop. No unbounded
        # queue, and cancellation does not release an admitted slot.
        task=asyncio.create_task(operation(*args,**kwargs))
        self.active.add(task)
        def done(t):
            self.active.discard(t)
            if not t.cancelled():t.exception()
        task.add_done_callback(done)
        return await asyncio.shield(task)
    async def event(self,raw,signature):
        _,customer,_=verify_event(raw,signature,self.secret,int(self.clock()))
        cs=bindings(self.vault,self.config)
        c=next((x for x in cs if x.customer==customer),None)
        if c is None:
            # Do not acknowledge unbound customers as processed.
            raise LookupError("unbound customer")
        return await self.run(reconcile,self.vault,c,self.client,raw,signature,self.secret,clock=self.clock)
    async def cycle(self):
        cs=bindings(self.vault,self.config)
        success=failed=0
        # Bounded pilot: no overlapping cycles. Per-customer failure does
        # not stop the other accounts; expired leases fail closed.
        for start in range(0,len(cs),MAX_PARALLEL):
            if self.closing:break
            batch=cs[start:start+MAX_PARALLEL]
            results=await asyncio.gather(*(self.run(refresh,self.vault,c,self.client,clock=self.clock) for c in batch),return_exceptions=True)
            for r in results:
                if isinstance(r,BaseException):failed+=1
                else:success+=1
        return {"refreshed":success,"failed":failed}
    async def poll(self):
        while not self.stop.is_set():
            try:await self.cycle()
            except (ValueError,OSError,sqlite3.Error,InvalidTag,Refused):pass
            try:await asyncio.wait_for(self.stop.wait(),INTERVAL)
            except TimeoutError:pass
    async def close(self):
        self.closing=True
        self.stop.set()
        while self.active:
            await asyncio.gather(*(asyncio.shield(t) for t in tuple(self.active)),return_exceptions=True)

def build_service(vault,config,key,secret,*,transport=None,clock=time.time,polling=True):
    service=Service(vault,config,key,secret,transport=transport,clock=clock)
    @asynccontextmanager
    async def lifespan(app):
        task=asyncio.create_task(service.poll()) if polling else None
        try:yield
        finally:
            await service.close()
            if task is not None:await task
    async def event(request):
        if request.headers.get("content-type")!="application/json":return JSONResponse({"error":"json_required"},status_code=415)
        signatures=request.headers.getlist("stripe-signature")
        if len(signatures)!=1:return JSONResponse({"error":"invalid_event"},status_code=400)
        try:
            r=await service.event(await request.body(),signatures[0])
            return JSONResponse({"received":True,"duplicate":r["duplicate"],"livemode":False})
        except LookupError:
            return JSONResponse({"error":"customer_unbound"},status_code=409)
        except (BlockingIOError,httpx.HTTPError,TimeoutError,sqlite3.Error,OSError,InvalidTag,Refused):
            return JSONResponse({"error":"retry_reconciliation"},status_code=503,headers={"Retry-After":"15"})
        except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
            return JSONResponse({"error":"event_refused"},status_code=400)
    app=Starlette(routes=[Route(PATH,event,methods=["POST"])],lifespan=lifespan)
    return Edge(app,urlsplit(config.origin).hostname,global_limit=60,body_limit=MAX_EVENT,paths=(PATH,),methods=("POST",))

def from_files(vault,config):
    key=read_private(config.key_file,8192).decode("ascii").strip()
    secret=read_private(config.secret_file,8192).decode("ascii").strip()
    return build_service(vault,config,key,secret)
