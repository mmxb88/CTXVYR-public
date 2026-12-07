"""Read-only cross-service preflight for the R33 cloud candidate; no network or launch."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import ssl
import sys
from urllib.parse import urlsplit

def inspect(source,config,approval_config,browser_config,billing_config,tls_pairs,ports):
    # The operator must verify the pinned source before importing it.
    sys.path.insert(0,str(source))
    from staging import load
    from approval import load_approval
    from browser_oauth import load_browser
    from billing_service import load_service,bindings
    from billing import test_key
    from vault import read_private
    import re
    if sys.platform!="linux" or sys.version_info[:2]!=(3,12) or importlib.metadata.version("ctxvyr")!="0.1.0a6.post1" or importlib.metadata.version("mcp")!="1.30.0":raise ValueError("locked Linux CP312 runtime required")
    settings,vault,clients=load(config)
    a,ac=load_approval(approval_config,settings,clients)
    browser=load_browser(browser_config);browser.validate(a,ac)
    billing=load_service(billing_config)
    hosts=[urlsplit(x).hostname for x in (settings.resource,a.resource,billing.origin)]
    if len(set(hosts))!=3:raise ValueError("three distinct service hosts required")
    if len(ports)!=3 or len(set(ports))!=3 or any(type(p) is not int or not 1024<=p<=65535 for p in ports):raise ValueError("distinct unprivileged ports required")
    test_key(read_private(billing.key_file,8192).decode("ascii").strip())
    secret=read_private(billing.secret_file,8192).decode("ascii").strip()
    if not re.fullmatch(r"whsec_[A-Za-z0-9]{16,240}",secret):raise ValueError("sandbox signing secret required")
    if len(tls_pairs)!=3:raise ValueError("three TLS pairs required")
    from cryptography import x509
    from datetime import datetime,timezone
    now=datetime.now(timezone.utc)
    for host,(cert,key) in zip(hosts,tls_pairs):
        raw=read_private(cert,65536);read_private(key,65536)
        leaf=x509.load_pem_x509_certificate(raw)
        if not leaf.not_valid_before_utc<=now<leaf.not_valid_after_utc:raise ValueError("TLS certificate expired or not yet valid")
        names=leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
        if host not in names:raise ValueError("exact certificate DNS SAN required")
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(str(cert),str(key))
    with vault.session():pass
    count=len(bindings(vault,billing))
    # No secrets, account IDs, cert paths or provider responses in receipt.
    return {"schema":"ctxvyr-cloud-preflight-v1","local_configuration_verified":True,"vault_readable":True,"distinct_service_hosts":True,"sandbox_price_configured":billing.price,"access_gate_configuration_verified":False,"bound_sandbox_accounts":count,"ports":ports,"external_oauth_verified":False,"stripe_sandbox_verified":False,"public_https_verified":False,"production_ready":False}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("config",type=Path);p.add_argument("approval_config",type=Path);p.add_argument("browser_config",type=Path);p.add_argument("billing_config",type=Path)
    p.add_argument("--mcp-tls",nargs=2,type=Path,required=True);p.add_argument("--approval-tls",nargs=2,type=Path,required=True);p.add_argument("--billing-tls",nargs=2,type=Path,required=True)
    p.add_argument("--ports",nargs=3,type=int,default=[8765,8766,8767])
    a=p.parse_args()
    try:
        from prepare import manifest,verify
        source=a.source.resolve(strict=True)
        verify(source,manifest(Path(__file__).with_name("manifest.json")))
        print(json.dumps(inspect(source,a.config,a.approval_config,a.browser_config,a.billing_config,[a.mcp_tls,a.approval_tls,a.billing_tls],a.ports),sort_keys=True))
    except Exception:
        print("Preflight refused; inspect private configuration and runtime.",file=sys.stderr);raise SystemExit(1)
if __name__=="__main__":main()
