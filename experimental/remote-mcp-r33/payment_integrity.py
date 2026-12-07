"""Narrow sandbox single-payment invoice integrity check; no settlement claim."""
import httpx
from billing import ident,CENTS,CURRENCY

def exact(d,kind,identifier):
    return type(d) is dict and d.get("object")==kind and d.get("id")==identifier and d.get("livemode") is False

async def inspect_payment(client,config,invoice):
    try:
        invoice_id=ident(invoice.get("id"),"in_")
        amount=invoice["amount_paid"]
        if type(amount) is not int or amount<CENTS or invoice.get("amount_remaining")!=0:return "review_invoice_balance"
        payments=await client.get("invoice_payments",{"invoice":invoice_id,"limit":"2"})
        if payments.get("object")!="list" or payments.get("has_more") is not False or type(payments.get("data")) is not list or len(payments["data"])!=1:return "review_payment_allocation"
        p=payments["data"][0]
        ident(p["id"],"inpay_")
        if p.get("object")!="invoice_payment" or p.get("livemode") is not False or p.get("invoice")!=invoice_id or p.get("currency")!=CURRENCY or p.get("status")!="paid" or type(p.get("amount_paid")) is not int or p["amount_paid"]!=amount:return "review_payment_allocation"
        method=p["payment"]
        if method.get("type")!="payment_intent":return "review_payment_method"
        pi=ident(method.get("payment_intent"),"pi_")
        intent=await client.get("payment_intents/"+pi)
        if not exact(intent,"payment_intent",pi) or intent.get("customer")!=config.customer or intent.get("currency")!=CURRENCY or intent.get("status")!="succeeded" or type(intent.get("amount_received")) is not int or intent["amount_received"]!=amount:return "review_payment_intent"
        ch=ident(intent.get("latest_charge"),"ch_")
        charge=await client.get("charges/"+ch)
        if not exact(charge,"charge",ch) or charge.get("customer")!=config.customer or charge.get("payment_intent")!=pi or charge.get("currency")!=CURRENCY:return "review_charge_binding"
        if charge.get("disputed") is True:return "review_disputed_charge"
        if charge.get("refunded") is True or (type(charge.get("amount_refunded")) is int and charge["amount_refunded"]>0):return "review_refunded_charge"
        if charge.get("disputed") is not False or charge.get("refunded") is not False or type(charge.get("amount_refunded")) is not int or charge["amount_refunded"]!=0 or charge.get("paid") is not True or charge.get("captured") is not True or charge.get("status")!="succeeded" or type(charge.get("amount_captured")) is not int or charge["amount_captured"]!=amount:return "review_charge_status"
        # Check for pending refunds, including ones not reflected in amount_refunded yet.
        refunds=await client.get("refunds",{"charge":ch,"limit":"1"})
        if refunds.get("object")!="list" or refunds.get("has_more") is not False or refunds.get("data")!=[]:return "review_refund_history"
        # Reject dispute history, including closed disputes, for manual review.
        disputes=await client.get("disputes",{"charge":ch,"limit":"1"})
        if disputes.get("object")!="list" or disputes.get("has_more") is not False or disputes.get("data")!=[]:return "review_dispute_history"
        return "verified_sandbox_charge"
    except (ValueError,KeyError,TypeError,AttributeError,OverflowError,RecursionError,httpx.HTTPError,TimeoutError):
        return "review_payment_unverified"
