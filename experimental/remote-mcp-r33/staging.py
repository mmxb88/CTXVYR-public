"""Operator-controlled loopback staging launcher. No public binding or fixture login."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import resource
import ssl
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit
from cryptography import x509
import uvicorn
from external_oauth import Settings, Verifier, https_url, introspection_secret, provider_tls
from provider_probe import unique, invalid_constant
from vault import read_private
from anchored_vault import AnchoredVault
from bridge import build_app

def load(path):
    config=json.loads(read_private(path,8192),object_pairs_hook=unique,parse_constant=invalid_constant)
    fields={"issuer","resource","vault","runtime","key_dir","anchor_dir","initial_key_id","approved_clients"}
    if type(config) is not dict or set(config) not in (fields, fields|{"oauth_provider"}):
        raise ValueError("unexpected configuration")
    clients=config["approved_clients"]
    if type(clients) is not list or not 1<=len(clients)<=32 or any(type(x) is not str or not 1<=len(x)<=512 or not x.strip() for x in clients):
        raise ValueError("explicit client allowlist required")
    if len(set(clients))!=len(clients):
        raise ValueError("duplicate approved client")
    provider=config.get("oauth_provider")
    opts={}
    if "oauth_provider" in config:
        keys={"approved_jwks","discovery","introspection","introspection_client","introspection_secret_file"}
        if type(provider) is not dict or set(provider) not in (keys, keys|{"provider_ca_file"}) or any(type(v) is not str or not v for v in provider.values()):
            raise ValueError("all OAuth provider pins are required")
        opts=provider|{"introspection_secret_file":Path(provider["introspection_secret_file"])}
        if "provider_ca_file" in opts:
            opts["provider_ca_file"]=Path(opts["provider_ca_file"])
    if https_url(config["issuer"]).path != "/" and not opts:
        raise ValueError("path issuer requires explicit provider and introspection pins")
    settings=Settings(config["issuer"],config["resource"], **opts)
    if settings.introspection is not None:
        if settings.introspection_client in clients:
            raise ValueError("introspection client cannot issue admitted tokens")
        introspection_secret(settings)
    if settings.provider_ca_file is not None:
        provider_tls(settings)
    vault=AnchoredVault(Path(config["vault"]),Path(config["runtime"]),Path(config["key_dir"]),Path(config["anchor_dir"]),config["initial_key_id"])
    return settings,vault,clients

def verify_server_certificate(cert_path,key_path,origin):
    cert_data=read_private(cert_path,65536)
    read_private(key_path,65536)
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version=ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(str(cert_path),str(key_path),password=lambda: "")
    cert=x509.load_pem_x509_certificate(cert_data)
    now=datetime.now(timezone.utc)
    if not cert.not_valid_before_utc <= now < cert.not_valid_after_utc:
        raise ValueError("certificate not currently valid")
    names=cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    if urlsplit(origin).hostname not in names.get_values_for_type(x509.DNSName):
        raise ValueError("exact resource hostname missing from certificate SAN")

async def preflight(settings,vault,clients,cert_path,key_path,*,approval_path=None,browser_path=None,approval_cert=None,approval_key=None):
    from provider_probe import probe,assess,document
    import httpx
    if settings.introspection is None:
        raise ValueError("per-use introspection required for candidate preflight")
    verify_server_certificate(cert_path,key_path,settings.resource)
    approval_settings=None
    if any(x is not None for x in (approval_path,browser_path,approval_cert,approval_key)):
        if not all(x is not None for x in (approval_path,browser_path,approval_cert,approval_key)):
            raise ValueError("complete independent approval configuration required")
        from approval import load_approval
        from browser_oauth import load_browser
        approval_settings,approval_clients=load_approval(approval_path,settings,clients)
        verify_server_certificate(approval_cert,approval_key,approval_settings.resource)
        browser=load_browser(browser_path)
        browser.validate(approval_settings,approval_clients)
        async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=5,verify=provider_tls(settings)) as client:
            metadata=await document(client,settings.discovery_uri)
            assess(settings,metadata)
            if (metadata["authorization_endpoint"],metadata["token_endpoint"]) != (browser.authorization_endpoint,browser.token_endpoint):
                raise ValueError("browser endpoints differ from provider metadata")
    with vault.session():
        pass
    provider=await probe(settings)
    if provider.get("issuer_verified") is not True or provider.get("pkce_s256_advertised") is not True or provider.get("usable_rs256_keys",0)<1:
        raise ValueError("provider metadata not qualified")
    return {"status":"PREFLIGHT_ONLY","vault_opened":True,"tls_key_and_exact_san_checked":True,
            "provider_metadata_verified":True,"approval_configuration_checked":approval_settings is not None,
            "live_login_verified":False,"revocation_verified":False,"stripe_verified":False,
            "service_started":False,"public_deployment_authorized":False}

def admit(vault,identity,clients,project):
    if identity.client_id not in clients or "ctxvyr:read" not in identity.scopes:
        raise ValueError("identity not admitted")
    with vault.session(write=True) as catalog:
        catalog.register(identity.account)
        existing=[x["slug"] for x in catalog.list(identity.account)]
        if project not in existing: catalog.create(identity.account,project)
    return identity.account

def main():
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    p=argparse.ArgumentParser()
    p.add_argument("config",type=Path)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("init")
    sub.add_parser("probe-provider")
    pre=sub.add_parser("preflight")
    pre.add_argument("--tls-cert",type=Path,required=True)
    pre.add_argument("--tls-key",type=Path,required=True)
    pre.add_argument("--approval-config",type=Path)
    pre.add_argument("--browser-config",type=Path)
    pre.add_argument("--approval-cert",type=Path)
    pre.add_argument("--approval-key",type=Path)
    bill=sub.add_parser("probe-billing")
    bill.add_argument("billing_config",type=Path)
    bind=sub.add_parser("bind-sandbox-billing")
    bind.add_argument("billing_config",type=Path)
    checkout=sub.add_parser("create-sandbox-checkout")
    checkout.add_argument("billing_config",type=Path)
    checkout.add_argument("return_origin")
    checkout.add_argument("--confirm",required=True)
    reconcile=sub.add_parser("reconcile-sandbox-event")
    reconcile.add_argument("billing_config",type=Path)
    reconcile.add_argument("event_file",type=Path)
    reconcile.add_argument("signature_file",type=Path)
    reconcile.add_argument("secret_file",type=Path)
    refresh=sub.add_parser("refresh-sandbox-entitlement")
    refresh.add_argument("billing_config",type=Path)
    billing_service=sub.add_parser("serve-sandbox-billing")
    billing_service.add_argument("service_config",type=Path)
    billing_service.add_argument("--port",type=int,default=8767)
    billing_service.add_argument("--tls-cert",type=Path,required=True)
    billing_service.add_argument("--tls-key",type=Path,required=True)
    run=sub.add_parser("serve")
    run.add_argument("--sandbox-price")
    run.add_argument("--port",type=int,default=8765)
    run.add_argument("--tls-cert",type=Path)
    run.add_argument("--tls-key",type=Path)
    approval=sub.add_parser("serve-approval")
    approval.add_argument("approval_config",type=Path)
    approval.add_argument("--browser-config",type=Path)
    approval.add_argument("--sandbox-price")
    approval.add_argument("--enable-self-service",action="store_true")
    approval.add_argument("--port",type=int,default=8766)
    approval.add_argument("--tls-cert",type=Path,required=True)
    approval.add_argument("--tls-key",type=Path,required=True)
    add=sub.add_parser("admit")
    add.add_argument("token_file",type=Path)
    add.add_argument("project")
    imp=sub.add_parser("ingest")
    imp.add_argument("token_file",type=Path)
    imp.add_argument("project")
    imp.add_argument("manifest",type=Path)
    imp.add_argument("--sha256",required=True)
    imp.add_argument("--confirm-reviewed",action="store_true",required=True)
    rotation=sub.add_parser("rotate")
    rotation.add_argument("key_id")
    revoke=sub.add_parser("disable")
    revoke.add_argument("account")
    args=p.parse_args()
    settings,vault,clients=load(args.config)
    if args.command=="probe-provider":
        from provider_probe import probe
        print(json.dumps(asyncio.run(probe(settings)),sort_keys=True))
    elif args.command=="preflight":
        print(json.dumps(asyncio.run(preflight(settings,vault,clients,args.tls_cert,args.tls_key,approval_path=args.approval_config,browser_path=args.browser_config,approval_cert=args.approval_cert,approval_key=args.approval_key)),sort_keys=True))
    elif args.command=="probe-billing":
        from billing import load_config,probe
        print(json.dumps(asyncio.run(probe(vault,load_config(args.billing_config))),sort_keys=True))
    elif args.command in ("bind-sandbox-billing","create-sandbox-checkout","reconcile-sandbox-event"):
        from billing import load_config
        from billing_reconcile import bind,create_checkout,reconcile,from_config,MAX_EVENT
        c=load_config(args.billing_config)
        if args.command=="bind-sandbox-billing":result={"binding_created":bind(vault,c),"livemode":False}
        elif args.command=="create-sandbox-checkout":
            result=asyncio.run(create_checkout(vault,c,from_config(c),args.return_origin,confirm=args.confirm))
        else:
            result=asyncio.run(reconcile(vault,c,from_config(c),read_private(args.event_file,MAX_EVENT),read_private(args.signature_file,2048).decode("ascii").strip(),read_private(args.secret_file,8192).decode("ascii").strip()))
        print(json.dumps(result,sort_keys=True))
    elif args.command=="refresh-sandbox-entitlement":
        from billing import load_config
        from billing_reconcile import from_config
        from entitlement import refresh
        c=load_config(args.billing_config)
        print(json.dumps(asyncio.run(refresh(vault,c,from_config(c))),sort_keys=True))
    elif args.command=="serve-sandbox-billing":
        from billing_service import load_service,from_files
        from urllib.parse import urlsplit
        if not 1024<=args.port<=65535:raise ValueError("invalid port")
        config=load_service(args.service_config)
        if urlsplit(config.origin).hostname==urlsplit(settings.resource).hostname:raise ValueError("independent billing origin required")
        read_private(args.tls_key,65536);read_private(args.tls_cert,65536)
        with vault.session():pass
        app=from_files(vault,config)
        uvicorn.run(app,host="127.0.0.1",port=args.port,workers=1,proxy_headers=False,access_log=False,limit_concurrency=8,ssl_certfile=str(args.tls_cert),ssl_keyfile=str(args.tls_key),timeout_keep_alive=5,log_level="warning")
    elif args.command=="init":
        vault.initialize()
    elif args.command=="admit":
        token=read_private(args.token_file,8192).decode("ascii").strip()
        identity=asyncio.run(Verifier(settings).verify(token))
        print(admit(vault,identity,clients,args.project))
    elif args.command=="ingest":
        from ingest import import_file
        token=read_private(args.token_file,8192).decode("ascii").strip()
        identity=asyncio.run(Verifier(settings).verify(token))
        print(json.dumps(import_file(vault,identity,clients,args.project,args.manifest,args.sha256),sort_keys=True))
    elif args.command=="serve-approval":
        from approval import load_approval,build_approval
        if not 1024<=args.port<=65535:raise ValueError("invalid port")
        settings2,clients2=load_approval(args.approval_config,settings,clients)
        read_private(args.tls_key,65536);read_private(args.tls_cert,65536)
        with vault.session():pass
        from browser_oauth import load_browser
        browser=load_browser(args.browser_config) if args.browser_config else None
        app=build_approval(settings,settings2,vault,clients,clients2,browser=browser,self_service=args.enable_self_service,sandbox_price=args.sandbox_price)
        uvicorn.run(app,host="127.0.0.1",port=args.port,workers=1,proxy_headers=False,access_log=False,limit_concurrency=16,ssl_certfile=str(args.tls_cert),ssl_keyfile=str(args.tls_key),timeout_keep_alive=5,log_level="warning")
    elif args.command=="rotate":
        vault.rotate(args.key_id)
    elif args.command=="disable":
        with vault.session(write=True) as catalog: catalog.disable(args.account)
    else:
        if not 1024<=args.port<=65535: raise ValueError("invalid port")
        # Fail before opening a socket if ciphertext or runtime fails validation.
        with vault.session(): pass
        if bool(args.tls_cert)!=bool(args.tls_key): raise ValueError("both TLS files required")
        tls=bool(args.tls_cert)
        if tls:
            read_private(args.tls_key,65536)
            read_private(args.tls_cert,65536)
        app=build_app(Verifier(settings),vault,clients,loopback=not tls,https_edge=tls,sandbox_price=args.sandbox_price)
        uvicorn.run(app,host="127.0.0.1",port=args.port,workers=1,
                    proxy_headers=False,access_log=False,limit_concurrency=16,
                    ssl_certfile=str(args.tls_cert) if tls else None,
                    ssl_keyfile=str(args.tls_key) if tls else None,
                    timeout_keep_alive=5,log_level="warning")

if __name__=="__main__":
    try: main()
    except Exception:
        print("CTXVYR staging operation refused; inspect private configuration and runtime.",file=sys.stderr)
        raise SystemExit(1)
