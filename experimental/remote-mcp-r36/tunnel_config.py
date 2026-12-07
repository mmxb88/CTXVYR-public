"""Generate a private, locally managed Cloudflare Tunnel configuration; never start it."""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import stat
import sys
import uuid

from supervisor import Supervisor,checked_path,probe,ROLES

def hostname(value):
    if type(value) is not str or len(value)>253 or "." not in value or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?",value):
        raise ValueError("exact DNS hostname required")
    if value.endswith((".local",".localhost",".invalid",".test",".example")):raise ValueError("non-public suffix")
    return value

def credentials(path,tunnel):
    path=checked_path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_nlink!=1 or not 1<=s.st_size<=8192:raise ValueError("private tunnel credential required")
        with os.fdopen(fd,"rb",closefd=False) as stream:data=stream.read(8193)
    finally:os.close(fd)
    if len(data)>8192:raise ValueError("credential cap")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate credential field")
            result[k]=v
        return result
    d=json.loads(data,object_pairs_hook=unique)
    if type(d) is not dict or d.get("TunnelID")!=tunnel or not isinstance(d.get("AccountTag"),str) or not re.fullmatch(r"[a-f0-9]{32}",d["AccountTag"]):raise ValueError("tunnel identity mismatch")
    if len(base64.b64decode(d["TunnelSecret"],validate=True))!=32:raise ValueError("invalid tunnel secret")
    return path

def build(tunnel,credential,hosts,ports,cas):
    if type(tunnel) is not str or str(uuid.UUID(tunnel))!=tunnel:raise ValueError("canonical tunnel UUID required")
    credential=credentials(credential,tunnel)
    if len(hosts)!=3 or len(set(hosts))!=3 or len(ports)!=3 or len(set(ports))!=3 or len(cas)!=3:raise ValueError("three distinct origins required")
    rules=[]
    for host,port,ca in zip(hosts,ports,cas):
        hostname(host)
        if type(port) is not int or not 1024<=port<=65535:raise ValueError("invalid local port")
        ca=checked_path(ca)
        if not ca.is_file():raise ValueError("CA file required")
        rules.append({"hostname":host,"service":"https://127.0.0.1:"+str(port),"originRequest":{"originServerName":host,"httpHostHeader":host,"caPool":str(ca),"noTLSVerify":False,"connectTimeout":"10s"}})
    rules.append({"service":"http_status:404"})
    return {"tunnel":tunnel,"credentials-file":str(credential),"ingress":rules}

def write_new(path,data):
    if not path.is_absolute() or path.parent.resolve(strict=True)!=path.parent:raise ValueError("canonical destination required")
    s=path.parent.stat()
    if s.st_uid!=os.getuid() or s.st_mode&0o077:raise ValueError("private destination directory required")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            # JSON is a subset of YAML; cloudflared validation on the host is mandatory.
            json.dump(data,out,indent=2);out.write("\n");out.flush();os.fsync(out.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise

def generate(supervisor,tunnel,credential,output):
    # Verify exact candidate, private configs, certificate names and keys,
    # then perform actual local TLS health checks. Never starts services.
    supervisor.setup()
    data=build(tunnel,credential,supervisor.hosts,supervisor.ports,supervisor.cas)
    for role,host,port,ca in zip(ROLES,supervisor.hosts,supervisor.ports,supervisor.cas):
        probe(host,port,ca,role)
    write_new(output,data)
    return {"schema":"ctxvyr-tunnel-plan-v1","local_https_verified":True,"routes_configured":3,"origin_tls_verification":True,"cloudflared_validated":False,"dns_created":False,"tunnel_started":False,"public_https_verified":False,"production_ready":False}

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    for n in ("source","config","approval","browser","billing"):p.add_argument(n,type=Path)
    for role in ROLES:p.add_argument("--"+role+"-tls",nargs=2,type=Path,required=True)
    p.add_argument("--ca",nargs=3,type=Path,required=True)
    p.add_argument("--ports",nargs=3,type=int,default=[8765,8766,8767])
    p.add_argument("--tunnel",required=True)
    p.add_argument("--credential",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        s=Supervisor(a.source,a.config,a.approval,a.browser,a.billing,[a.mcp_tls,a.approval_tls,a.billing_tls],a.ports,a.ca)
        print(json.dumps(generate(s,a.tunnel,a.credential,a.output),sort_keys=True))
    except Exception:
        print("Tunnel plan refused; inspect local configuration, credentials and origin health.",file=sys.stderr);raise SystemExit(1)
if __name__=="__main__":main()
