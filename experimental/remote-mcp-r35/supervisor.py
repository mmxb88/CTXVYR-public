"""Private Linux/WSL2 pilot supervisor for the exact R34 candidate."""
import argparse
import contextlib
import fcntl
import http.client
import json
import os
from pathlib import Path
import signal
import socket
import ssl
import stat
import subprocess
import sys
import time
from urllib.parse import urlsplit
from prepare import manifest,verify
from preflight import inspect

ROLES=("mcp","approval","billing")
def checked_path(p):
    if not p.is_absolute() or p.resolve(strict=True)!=p:raise ValueError("canonical absolute path required")
    return p

@contextlib.contextmanager
def exclusive(directory):
    fd=os.open(directory/"supervisor.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_nlink!=1:raise ValueError("private supervisor lock required")
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:os.close(fd)

def available(ports):
    sockets=[]
    try:
        for port in ports:
            s=socket.socket();sockets.append(s);s.bind(("127.0.0.1",port))
    finally:
        for s in sockets:s.close()

def probe(host,port,ca,role):
    ctx=ssl.create_default_context(cafile=str(ca));ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    method,path,body={
        "mcp":("GET","/.well-known/oauth-protected-resource/mcp/",b""),
        "approval":("GET","/review/",b""),
        "billing":("POST","/stripe/sandbox/webhook",b"{}")}[role]
    with socket.create_connection(("127.0.0.1",port),timeout=3) as raw:
        with ctx.wrap_socket(raw,server_hostname=host) as tls:
            request=(f"{method} {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n").encode("ascii")+body
            tls.sendall(request)
            r=http.client.HTTPResponse(tls);r.begin()
            data=r.read(32769)
            if len(data)>32768 or r.getheader("cache-control")!="no-store" or r.getheader("strict-transport-security")!="max-age=31536000":raise ValueError("health response policy")
            if role=="mcp":
                if r.status!=200 or json.loads(data).get("resource")!="https://"+host+"/mcp/":raise ValueError("MCP metadata mismatch")
            elif role=="approval":
                if r.status!=200 or b"CTXVYR" not in data or r.getheader("x-frame-options")!="DENY":raise ValueError("approval page mismatch")
            elif r.status!=400 or json.loads(data).get("error")!="invalid_event":raise ValueError("unsigned webhook not refused")

class Supervisor:
    def __init__(self,source,config,approval,browser,billing,tls_pairs,ports,cas):
        self.source=checked_path(source)
        self.config,self.approval,self.browser,self.billing=map(checked_path,(config,approval,browser,billing))
        self.tls=[tuple(map(checked_path,p)) for p in tls_pairs]
        self.cas=list(map(checked_path,cas))
        if len(self.cas)!=3:raise ValueError("three local trust bundles required")
        self.ports=ports
        self.children=[]
        self.stop=False
    def setup(self):
        verify(self.source,manifest(Path(__file__).with_name("manifest.json")))
        report=inspect(self.source,self.config,self.approval,self.browser,self.billing,self.tls,self.ports)
        from staging import load
        from approval import load_approval
        from billing_service import load_service
        from vault import read_private
        m,v,clients=load(self.config)
        a,_=load_approval(self.approval,m,clients)
        b=load_service(self.billing)
        self.directory=v.directory
        self.price=b.price
        self.hosts=[urlsplit(x).hostname for x in (m.resource,a.resource,b.origin)]
        for ca in self.cas:
            read_private(ca,65536)
            ssl.create_default_context(cafile=str(ca))
        return report
    def command(self,index):
        cert,key=self.tls[index]
        common=[sys.executable,"-B",str(self.source/"staging.py"),str(self.config)]
        args=[["serve","--sandbox-price",self.price],["serve-approval",str(self.approval),"--browser-config",str(self.browser),"--enable-self-service","--sandbox-price",self.price],["serve-sandbox-billing",str(self.billing)]][index]
        return common+args+["--port",str(self.ports[index]),"--tls-cert",str(cert),"--tls-key",str(key)]
    def healthy(self,index):
        if self.children[index].poll() is not None:raise RuntimeError(ROLES[index]+" exited")
        probe(self.hosts[index],self.ports[index],self.cas[index],ROLES[index])
    def start(self):
        available(self.ports)
        # Start sequentially to avoid initial vault-lock contention.
        for i,role in enumerate(ROLES):
            if self.stop:raise RuntimeError("startup interrupted")
            env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","HOME":str(Path.home()),"PYTHONDONTWRITEBYTECODE":"1"}
            child=subprocess.Popen(self.command(i),cwd=self.source,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
            self.children.append(child)
            deadline=time.monotonic()+15
            while True:
                if self.stop or child.poll() is not None:raise RuntimeError(role+" startup refused")
                try:self.healthy(i);break
                except (OSError,ValueError,http.client.HTTPException):
                    if time.monotonic()>=deadline:raise RuntimeError(role+" health check failed")
                    time.sleep(.2)
    def shutdown(self):
        for c in reversed(self.children):
            if c.poll() is None:c.terminate()
        deadline=time.monotonic()+20
        for c in reversed(self.children):
            try:c.wait(timeout=max(.1,deadline-time.monotonic()))
            except subprocess.TimeoutExpired:c.kill();c.wait(timeout=5)
    @contextlib.contextmanager
    def running(self):
        self.setup()
        with exclusive(self.directory):
            try:
                self.start()
                yield self
            finally:self.shutdown()
    def monitor(self,interval=10):
        next_probe=time.monotonic()
        while not self.stop:
            if any(c.poll() is not None for c in self.children):raise RuntimeError("service exited")
            if time.monotonic()>=next_probe:
                for i in range(3):self.healthy(i)
                next_probe=time.monotonic()+interval
            time.sleep(.25)

def main():
    os.umask(0o077)
    import resource
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    p=argparse.ArgumentParser()
    for name in ("source","config","approval","browser","billing"):p.add_argument(name,type=Path)
    for role in ROLES:p.add_argument("--"+role+"-tls",nargs=2,type=Path,required=True)
    p.add_argument("--ca",nargs=3,type=Path,required=True)
    p.add_argument("--ports",nargs=3,type=int,default=[8765,8766,8767])
    a=p.parse_args()
    try:
        s=Supervisor(a.source,a.config,a.approval,a.browser,a.billing,[a.mcp_tls,a.approval_tls,a.billing_tls],a.ports,a.ca)
        def stop(*_):s.stop=True
        signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
        with s.running():
            print(json.dumps({"status":"local_services_ready","roles":list(ROLES),"ports":a.ports,"same_sandbox_price":True,"public_https_verified":False,"production_ready":False}),flush=True)
            s.monitor()
    except Exception:
        print("CTXVYR supervisor refused or stopped after service failure.",file=sys.stderr);raise SystemExit(1)
if __name__=="__main__":main()
