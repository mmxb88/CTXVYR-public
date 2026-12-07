"""Opt-in SANDBOX access policy, checked inside the existing vault lock."""
import sqlite3
import time
from catalog import Catalog,Refused
from billing import ident
from billing_reconcile import binding

LEASE=60
GRANT={"trialing_reported","active_paid_invoice_reported"}

def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS billing_sandbox_leases(
        owner TEXT PRIMARY KEY REFERENCES billing_sandbox(owner),
        revision INTEGER NOT NULL,
        state TEXT NOT NULL,
        checked_at INTEGER NOT NULL,
        valid_until INTEGER NOT NULL
    )""")

def record(db,c,revision,report,checked):
    schema(db)
    state=report["subscription_state"]
    deadline=report.get("sandbox_period_end")
    until=0
    if state in GRANT and report.get("livemode") is False and report.get("price_verified") is True and report.get("customer_verified") is True and type(deadline) is int and deadline>checked:
        until=min(deadline,checked+LEASE)
    db.execute("""INSERT INTO billing_sandbox_leases VALUES (?,?,?,?,?)
       ON CONFLICT(owner) DO UPDATE SET revision=excluded.revision,state=excluded.state,
       checked_at=excluded.checked_at,valid_until=excluded.valid_until""",(c.account,revision,state,checked,until))
    return until

def require(cat,owner,price,*,now=None):
    ident(price,"price_")
    now=int(time.time()) if now is None else now
    if type(now) is not int:raise ValueError("clock")
    with cat.transaction() as db:
        Catalog.active(db,owner)
        try:
            r=db.execute("""SELECT b.price,b.revision,b.state,l.revision AS lease_revision,
                l.state AS lease_state,l.checked_at,l.valid_until
                FROM billing_sandbox b JOIN billing_sandbox_leases l ON l.owner=b.owner
                WHERE b.owner=?""",(owner,)).fetchone()
        except sqlite3.OperationalError as e:raise Refused("sandbox entitlement unavailable") from e
        if not r or r["price"]!=price or r["revision"]!=r["lease_revision"] or r["state"]!=r["lease_state"] or r["state"] not in GRANT or not r["checked_at"]<=now<r["valid_until"]<=r["checked_at"]+LEASE:
            raise Refused("sandbox entitlement unavailable")
        return r["state"]

async def refresh(vault,c,client,*,clock=time.time):
    # No new authorization from a browser claim or webhook payload.
    started=int(clock())
    with vault.session() as cat:
        with cat.transaction() as db:r=binding(db,c)
    report=await client.inspect(c)
    checked=int(clock())
    if checked<started or checked-started>60:raise ValueError("stale reconciliation")
    with vault.session(write=True) as cat:
        with cat.transaction() as db:
            current=binding(db,c)
            if current["revision"]!=r["revision"]:raise ValueError("concurrent billing change")
            revision=r["revision"]+1
            db.execute("UPDATE billing_sandbox SET revision=?,state=?,checked_at=?,valid_until=? WHERE owner=?",(revision,report["subscription_state"],checked,checked+LEASE,c.account))
            until=record(db,c,revision,report,checked)
    return {"subscription_state":report["subscription_state"],"sandbox_eligible":until>checked,"valid_until":until,"livemode":False,"production_access_granted":False}
