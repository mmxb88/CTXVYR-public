"""Fetch exact qualified R33 candidate into a new private directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import tempfile
import urllib.request

ROOT="https://raw.githubusercontent.com/mmxb88/CTXVYR-public/"
SOURCE="57e9d2f839d04a3782343436e7eb85f456425182"
LOCK="dcd06732ac3cee4173ca60fbacc80e2cbe028e27"
CAP=2*1024*1024

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("redirect refused")

def fetch(url):
    if not url.startswith(ROOT):raise ValueError("source refused")
    ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ctx))
    with opener.open(urllib.request.Request(url,headers={"Accept-Encoding":"identity"}),timeout=15) as r:
        if r.status!=200 or r.geturl()!=url or r.headers.get("Content-Encoding","identity")!="identity":raise ValueError("unexpected source response")
        data=r.read(CAP+1)
    if not 1<=len(data)<=CAP:raise ValueError("source size")
    return data

def manifest(path):
    m=json.loads(path.read_text(encoding="utf-8"))
    if m.get("schema")!="ctxvyr-cloud-candidate-v1" or m.get("repository")!="mmxb88/CTXVYR-public" or m.get("source_commit")!=SOURCE or m.get("lock_commit")!=LOCK or m.get("source_prefix")!="experimental/remote-mcp-r33/" or m.get("lock_path")!="experimental/remote-mcp-r3/requirements-linux-cp312.lock" or m.get("production_ready") is not False:raise ValueError("candidate manifest mismatch")
    files=m.get("sha256")
    if type(files) is not dict or len(files)!=49 or not {"staging.py","bridge.py","billing_service.py","approval.py","requirements.lock","review.html"}<=set(files):raise ValueError("manifest inventory")
    for name,digest in files.items():
        if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,79}",name) or not re.fullmatch(r"[a-f0-9]{64}",digest):raise ValueError("manifest entry")
    return m

def verify(directory,m):
    for name,digest in m["sha256"].items():
        p=directory/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size>CAP or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError("source integrity mismatch: "+name)
    return len(m["sha256"])

def prepare(destination,m,*,retrieve=fetch):
    if not destination.is_absolute() or destination.parent.resolve()!=destination.parent or os.path.lexists(destination):raise ValueError("new canonical destination required")
    if not destination.parent.is_dir():raise ValueError("parent missing")
    stage=Path(tempfile.mkdtemp(prefix=".ctxvyr-r34-",dir=destination.parent))
    try:
        for name,digest in sorted(m["sha256"].items()):
            url=ROOT+(LOCK+"/"+m["lock_path"] if name=="requirements.lock" else SOURCE+"/"+m["source_prefix"]+name)
            data=retrieve(url)
            if type(data) is not bytes or not 1<=len(data)<=CAP or hashlib.sha256(data).hexdigest()!=digest:raise ValueError("source hash mismatch: "+name)
            p=stage/name
            with p.open("xb") as out:
                os.fchmod(out.fileno(),0o600);out.write(data)
        verify(stage,m)
        if os.path.lexists(destination):raise ValueError("destination exists")
        stage.rename(destination)
    finally:
        if stage.exists():shutil.rmtree(stage)
    return len(m["sha256"])

def main():
    p=argparse.ArgumentParser();p.add_argument("destination",type=Path);p.add_argument("--verify-only",action="store_true")
    args=p.parse_args();m=manifest(Path(__file__).with_name("manifest.json"))
    n=verify(args.destination,m) if args.verify_only else prepare(args.destination,m)
    print(json.dumps({"source_commit":SOURCE,"files_verified":n,"production_ready":False},sort_keys=True))
if __name__=="__main__":main()
