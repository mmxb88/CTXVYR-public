"""Strict candidate profile for an operator-configured external OAuth provider.
Read-only discovery. No registration, credentials, or token issuance.
"""
import asyncio
import json
import httpx
from external_oauth import Settings,https_url,parse_keys,SCOPE,provider_tls

MAX=65536
def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError("duplicate JSON member")
        obj[k]=v
    return obj

def invalid_constant(value):
    raise ValueError("nonfinite JSON number")

async def document(client,url):
    async with asyncio.timeout(8):
        async with client.stream("GET",url,headers={"Accept":"application/json","Accept-Encoding":"identity"}) as r:
            r.raise_for_status()
            if r.headers.get("content-encoding","identity")!="identity":raise ValueError("encoded response")
            if r.headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise ValueError("JSON required")
            data=bytearray()
            async for chunk in r.aiter_bytes():
                if len(data)+len(chunk)>MAX:raise ValueError("metadata too large")
                data.extend(chunk)
    result=json.loads(data,object_pairs_hook=unique,parse_constant=invalid_constant)
    if type(result) is not dict:raise ValueError("object required")
    return result

def assess(settings,doc):
    if doc.get("issuer")!=settings.issuer:raise ValueError("issuer mismatch")
    origin=https_url(settings.issuer).netloc
    for name in ("authorization_endpoint","token_endpoint","jwks_uri"):
        endpoint=https_url(doc.get(name))
        if endpoint.netloc!=origin or endpoint.path in ("","/"):
            raise ValueError("candidate requires same-origin provider endpoints")
    if doc["jwks_uri"]!=settings.jwks_uri:raise ValueError("JWKS path differs from locked verifier")
    if settings.introspection is not None and doc.get("introspection_endpoint") != settings.introspection:
        raise ValueError("introspection endpoint differs from locked verifier")
    for field,required in (("response_types_supported","code"),("code_challenge_methods_supported","S256")):
        if type(doc.get(field)) is not list or not all(type(v) is str for v in doc[field]) or required not in doc[field]:
            raise ValueError("required OAuth capability missing")
    def supports(field,value):
        return type(doc.get(field)) is list and value in doc[field]
    return {"issuer_verified":True,"pkce_s256_advertised":True,"authorization_code_advertised":supports("grant_types_supported","authorization_code"),"refresh_token_advertised":supports("grant_types_supported","refresh_token"),"public_client_advertised":supports("token_endpoint_auth_methods_supported","none"),"read_scope_advertised":supports("scopes_supported",SCOPE),"registration_endpoint_advertised":type(doc.get("registration_endpoint")) is str,"client_id_metadata_document_advertised":doc.get("client_id_metadata_document_supported") is True}

async def probe(settings,*,transport=None):
    # Transport injection solely for tests. No redirects, proxies or credentials.
    async with httpx.AsyncClient(transport=transport,trust_env=False,follow_redirects=False,timeout=5,verify=provider_tls(settings)) as client:
        metadata=await document(client,settings.discovery_uri)
        result=assess(settings,metadata)
        keys=parse_keys(await document(client,settings.jwks_uri))
        result["usable_rs256_keys"]=len(keys)
        result["live_login_verified"]=False
        result["status"]="metadata_only"
        return result
